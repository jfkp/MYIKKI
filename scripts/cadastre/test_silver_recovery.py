from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import logging
import uuid
from pathlib import Path

from scripts.common.database import get_connection
from scripts.cadastre.metadata import (
    claim_dataset_execution,
    detect_datasets_to_load,
    find_reusable_dataset,
    get_acquired_dataset,
    get_dataset_load_status,
    complete_acquisition,
    complete_execution,
    create_acquisition,
    fail_execution,
    register_acquisition_dataset,
    register_content_object,
    register_dataset_version,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


class IntentionalTestFailure(Exception):
    """Exception dédiée au scénario d'échec volontaire du test."""


def cleanup_test_artifacts(
    *,
    acquisition_id: uuid.UUID,
    dataset_version_id: int | None,
    sha256: str | None,
    bronze_file: Path,
) -> None:
    """Supprime uniquement les données créées par cette exécution de test.

    Les objets partagés sont conservés : une dataset_version n'est supprimée
    que si aucune association ne la référence, et un content_object seulement
    s'il n'est référencé ni par une version ni par une association.
    """
    content_object_still_referenced = True

    with get_connection() as connection:
        with connection.cursor() as cursor:
            # Les lignes Silver de test doivent disparaître avant les exécutions
            # référencées par leur execution_id.
            cursor.execute(
                """
                DELETE FROM silver.test_recovery tr
                WHERE tr.execution_id IN (
                    SELECT ie.execution_id
                    FROM meta.ingestion_execution ie
                    JOIN meta.acquisition_dataset ad
                      ON ad.acquisition_dataset_id = ie.acquisition_dataset_id
                    WHERE ad.acquisition_id = %s
                )
                """,
                (acquisition_id,),
            )
            deleted_silver_rows = cursor.rowcount

            cursor.execute(
                """
                DELETE FROM meta.ingestion_execution ie
                USING meta.acquisition_dataset ad
                WHERE ie.acquisition_dataset_id = ad.acquisition_dataset_id
                  AND ad.acquisition_id = %s
                """,
                (acquisition_id,),
            )
            deleted_executions = cursor.rowcount

            cursor.execute(
                "DELETE FROM meta.acquisition_dataset WHERE acquisition_id = %s",
                (acquisition_id,),
            )
            deleted_associations = cursor.rowcount

            cursor.execute(
                "DELETE FROM meta.acquisition WHERE acquisition_id = %s",
                (acquisition_id,),
            )
            deleted_acquisitions = cursor.rowcount

            if dataset_version_id is not None:
                # Ne supprimer que la version créée par ce test, et seulement
                # si aucune autre association ne la référence.
                cursor.execute(
                    """
                    DELETE FROM meta.dataset_version dv
                    WHERE dv.dataset_version_id = %s
                      AND NOT EXISTS (
                          SELECT 1
                          FROM meta.acquisition_dataset ad
                          WHERE ad.dataset_version_id = dv.dataset_version_id
                      )
                    """,
                    (dataset_version_id,),
                )
                deleted_versions = cursor.rowcount
            else:
                deleted_versions = 0

            if sha256:
                # Un contenu peut être partagé par plusieurs versions ou
                # associations : ne le supprimer que s'il n'est plus référencé.
                cursor.execute(
                    """
                    DELETE FROM meta.content_object co
                    WHERE co.sha256 = %s
                      AND NOT EXISTS (
                          SELECT 1 FROM meta.dataset_version dv
                          WHERE dv.content_hash = co.sha256
                      )
                      AND NOT EXISTS (
                          SELECT 1 FROM meta.acquisition_dataset ad
                          WHERE ad.sha256 = co.sha256
                      )
                    """,
                    (sha256,),
                )
                deleted_content_objects = cursor.rowcount
            else:
                deleted_content_objects = 0

            cursor.execute(
                "SELECT EXISTS (SELECT 1 FROM meta.content_object WHERE storage_path = %s)",
                (str(bronze_file.resolve()),),
            )
            content_object_still_referenced = cursor.fetchone()[0]

    # Le fichier n'est effacé qu'après validation de la transaction SQL et
    # seulement si aucun content_object ne référence encore son chemin.
    if not content_object_still_referenced:
        bronze_file.unlink(missing_ok=True)
        try:
            bronze_file.parent.rmdir()
        except OSError:
            pass

    logger.info(
        "Nettoyage terminé : silver=%s, executions=%s, associations=%s, "
        "acquisitions=%s, versions=%s, content_objects=%s, fichier_conservé=%s",
        deleted_silver_rows,
        deleted_executions,
        deleted_associations,
        deleted_acquisitions,
        deleted_versions,
        deleted_content_objects,
        content_object_still_referenced,
    )


def run_test(*, keep_artifacts: bool) -> None:
    run_id = uuid.uuid4().hex[:12]
    acquisition_id = uuid.uuid4()

    resource_name = f"test_recovery_{run_id}"
    source_name = "test_recovery_source"
    scope_type = "test"
    scope_code = run_id
    country_code = "FR"
    vintage = "test-recovery"

    bronze_dir = Path("data/bronze/test_recovery")
    bronze_dir.mkdir(parents=True, exist_ok=True)
    bronze_file = bronze_dir / f"{resource_name}.geojson.gz"

    sha256: str | None = None
    dataset_version_id: int | None = None

    try:
        # ---------------------------------------------------------
        # 1. Création d'un fichier Bronze propre à ce test
        # ---------------------------------------------------------
        payload = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"test_id": i, "run_id": run_id},
                    "geometry": None,
                }
                for i in range(1, 4)
            ],
        }
        compressed_content = gzip.compress(
            json.dumps(payload).encode("utf-8")
        )
        bronze_file.write_bytes(compressed_content)

        sha256 = hashlib.sha256(compressed_content).hexdigest()
        file_size_bytes = len(compressed_content)
        bronze_path = str(bronze_file.resolve())
        source_url = bronze_file.resolve().as_uri()

        logger.info("Fichier Bronze : %s", bronze_path)
        logger.info("SHA-256 : %s", sha256)

        # ---------------------------------------------------------
        # 2. Enregistrement des métadonnées Bronze
        # ---------------------------------------------------------
        create_acquisition(
            acquisition_id=acquisition_id,
            source_name=source_name,
            vintage=vintage,
            scope_type=scope_type,
            scope_codes=[scope_code],
        )

        register_content_object(
            sha256=sha256,
            storage_path=bronze_path,
            file_size_bytes=file_size_bytes,
            compression="gzip",
        )

        dataset_version_id = register_dataset_version(
            source_name=source_name,
            resource_name=resource_name,
            country_code=country_code,
            scope_type=scope_type,
            scope_code=scope_code,
            vintage=vintage,
            file_format="geojson",
            compression="gzip",
            sha256=sha256,
            file_size_bytes=file_size_bytes,
            bronze_path=bronze_path,
        )

        acquisition_dataset_id = register_acquisition_dataset(
            acquisition_id=acquisition_id,
            resource_name=resource_name,
            country_code=country_code,
            scope_type=scope_type,
            scope_code=scope_code,
            acquisition_status="SUCCESS",
            source_url=source_url,
            dataset_version_id=dataset_version_id,
            sha256=sha256,
            file_size_bytes=file_size_bytes,
            bronze_path=bronze_path,
            attempts=1,
        )

        complete_acquisition(
            acquisition_id=acquisition_id,
            acquisition_status="SUCCESS",
        )

        logger.info(
            "Dataset de test créé : version=%s, association=%s",
            dataset_version_id,
            acquisition_dataset_id,
        )

        dataset = {
            "dataset_version_id": dataset_version_id,
            "acquisition_dataset_id": acquisition_dataset_id,
            "source_url": source_url,
            "source_filename": bronze_file.name,
            "sha256": sha256,
            "file_size_bytes": file_size_bytes,
        }

        # ---------------------------------------------------------
        # 3. Contrôles de lecture et de détection Bronze/Silver
        # ---------------------------------------------------------
        reusable = find_reusable_dataset(
            source_name=source_name,
            vintage=vintage,
            file_format="geojson",
            resource_name=resource_name,
            country_code=country_code,
            scope_type=scope_type,
            scope_code=scope_code,
        )
        if reusable is None:
            raise AssertionError("find_reusable_dataset n'a pas retrouvé le dataset de test.")
        if reusable["sha256"] != sha256 or reusable["dataset_version_id"] != dataset_version_id:
            raise AssertionError("find_reusable_dataset a retourné un contenu ou une version inattendus.")
        logger.info("find_reusable_dataset : OK (version=%s)", reusable["dataset_version_id"])

        acquired = get_acquired_dataset(
            acquisition_id,
            resource_name=resource_name,
            country_code=country_code,
            scope_type=scope_type,
            scope_code=scope_code,
        )
        if acquired["dataset_version_id"] != dataset_version_id:
            raise AssertionError("get_acquired_dataset a retourné une version inattendue.")
        if acquired["sha256"] != sha256 or acquired["compression"] != "gzip":
            raise AssertionError("get_acquired_dataset a retourné des métadonnées Bronze incohérentes.")
        logger.info("get_acquired_dataset : OK (association=%s)", acquired["acquisition_dataset_id"])

        def detect_one(expected_status: str) -> dict[str, Any]:
            detected = detect_datasets_to_load(
                source_name,
                country_code=country_code,
                scope_type=scope_type,
                scope_code=scope_code,
                resource_name=resource_name,
            )
            if len(detected) != 1:
                raise AssertionError(
                    f"Un seul dataset devait être détecté ; résultat reçu : {len(detected)}"
                )
            result = detected[0]
            if result["dataset_version_id"] != dataset_version_id:
                raise AssertionError("detect_datasets_to_load a retourné une version inattendue.")
            if not result["integrity_ok"]:
                raise AssertionError(
                    f"Intégrité Bronze déclarée invalide : {result['integrity_errors']}"
                )
            if result["load_status"] != expected_status:
                raise AssertionError(
                    f"Statut de chargement attendu={expected_status}, reçu={result['load_status']}"
                )
            logger.info(
                "detect_datasets_to_load : OK (statut=%s, intégrité=%s)",
                result["load_status"],
                result["integrity_ok"],
            )
            return result

        detect_one("TO_LOAD")
        initial_load_status = get_dataset_load_status(dataset_version_id)
        if initial_load_status["status"] != "TO_LOAD":
            raise AssertionError(
                f"get_dataset_load_status attendu=TO_LOAD, reçu={initial_load_status['status']}"
            )
        logger.info("get_dataset_load_status : OK (statut=TO_LOAD)")

        # ---------------------------------------------------------
        # 4. Première réservation et contrôle de double réservation
        # ---------------------------------------------------------
        first_claim = claim_dataset_execution(dataset)
        if not first_claim["claimed"]:
            raise RuntimeError(f"Première réservation impossible : {first_claim}")

        first_execution_id = first_claim["execution_id"]
        logger.info("Première exécution réservée : %s", first_execution_id)

        running_claim = claim_dataset_execution(dataset)
        if running_claim["claimed"]:
            raise AssertionError(
                "Une deuxième réservation a été autorisée alors que la première est RUNNING."
            )
        if running_claim["status"] != "IN_PROGRESS":
            raise AssertionError(
                f"Statut inattendu pendant RUNNING : {running_claim}"
            )
        logger.info(
            "Double réservation refusée comme attendu : %s",
            running_claim["status"],
        )
        detect_one("IN_PROGRESS")
        running_load_status = get_dataset_load_status(dataset_version_id)
        if running_load_status["status"] != "IN_PROGRESS":
            raise AssertionError(
                "get_dataset_load_status devait retourner IN_PROGRESS après réservation."
            )

        # ---------------------------------------------------------
        # 5. Échec volontaire avec rollback de la transaction Silver
        # ---------------------------------------------------------
        try:
            with get_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO silver.test_recovery (execution_id, test_value)
                        VALUES (%s, %s)
                        """,
                        (first_execution_id, "tentative_1_ligne_1"),
                    )
                    cursor.execute(
                        """
                        INSERT INTO silver.test_recovery (execution_id, test_value)
                        VALUES (%s, %s)
                        """,
                        (first_execution_id, "tentative_1_ligne_2"),
                    )
                    logger.info("Deux insertions réalisées avant l'échec volontaire.")
                    raise IntentionalTestFailure("ECHEC_VOLONTAIRE_TEST_RECOVERY")
        except IntentionalTestFailure as exc:
            logger.info("Échec volontaire détecté : rollback de la transaction.")
            fail_execution(
                execution_id=first_execution_id,
                records_read=2,
                records_loaded=0,
                error_message=str(exc),
            )

        # ---------------------------------------------------------
        # 5. Vérification du rollback
        # ---------------------------------------------------------
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM silver.test_recovery
                    WHERE execution_id = %s
                    """,
                    (first_execution_id,),
                )
                first_count = cursor.fetchone()[0]

        if first_count != 0:
            raise AssertionError(
                f"Rollback incorrect : {first_count} ligne(s) conservée(s)."
            )
        logger.info("Rollback confirmé : aucune ligne conservée.")
        detect_one("TO_RETRY")
        failed_load_status = get_dataset_load_status(dataset_version_id)
        if failed_load_status["status"] != "TO_RETRY":
            raise AssertionError(
                "get_dataset_load_status devait retourner TO_RETRY après FAILED."
            )

        # ---------------------------------------------------------
        # 7. Reprise après FAILED
        # ---------------------------------------------------------
        second_claim = claim_dataset_execution(dataset)
        if not second_claim["claimed"]:
            raise RuntimeError(f"Deuxième réservation impossible : {second_claim}")

        second_execution_id = second_claim["execution_id"]
        if second_execution_id == first_execution_id:
            raise AssertionError("La deuxième tentative réutilise le même execution_id.")
        logger.info("Deuxième exécution réservée : %s", second_execution_id)

        # ---------------------------------------------------------
        # 7. Chargement réussi dans une transaction atomique
        # ---------------------------------------------------------
        with get_connection() as connection:
            with connection.cursor() as cursor:
                for value in (
                    "reprise_ligne_1",
                    "reprise_ligne_2",
                    "reprise_ligne_3",
                ):
                    cursor.execute(
                        """
                        INSERT INTO silver.test_recovery (execution_id, test_value)
                        VALUES (%s, %s)
                        """,
                        (second_execution_id, value),
                    )

                complete_execution(
                    execution_id=second_execution_id,
                    records_read=3,
                    records_loaded=3,
                    connection=connection,
                )
        logger.info("Deuxième exécution terminée en SUCCESS.")
        detect_one("ALREADY_LOADED")
        successful_load_status = get_dataset_load_status(dataset_version_id)
        if successful_load_status["status"] != "ALREADY_LOADED":
            raise AssertionError(
                "get_dataset_load_status devait retourner ALREADY_LOADED après SUCCESS."
            )

        # ---------------------------------------------------------
        # 9. Contrôles finaux
        # ---------------------------------------------------------
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT execution_id, status, records_read, records_loaded, error_message
                    FROM meta.ingestion_execution
                    WHERE acquisition_dataset_id = %s
                    ORDER BY started_at
                    """,
                    (acquisition_dataset_id,),
                )
                history = cursor.fetchall()

                cursor.execute(
                    """
                    SELECT COUNT(*) FROM silver.test_recovery
                    WHERE execution_id = %s
                    """,
                    (first_execution_id,),
                )
                first_count = cursor.fetchone()[0]

                cursor.execute(
                    """
                    SELECT COUNT(*) FROM silver.test_recovery
                    WHERE execution_id = %s
                    """,
                    (second_execution_id,),
                )
                second_count = cursor.fetchone()[0]

        print("\n" + "=" * 65)
        print("RÉSULTAT DU TEST DE REPRISE SILVER")
        print("=" * 65)
        for row in history:
            print(
                f"Execution : {row[0]}\n"
                f"Statut    : {row[1]}\n"
                f"Lues      : {row[2]}\n"
                f"Chargées  : {row[3]}\n"
                f"Erreur    : {row[4]}\n"
            )
        print(f"Lignes conservées après rollback : {first_count}")
        print(f"Lignes conservées après reprise  : {second_count}")

        assert len(history) == 2, "Deux exécutions étaient attendues."
        assert history[0][1] == "FAILED"
        assert history[0][2] == 2
        assert history[0][3] == 0
        assert history[1][1] == "SUCCESS"
        assert history[1][2] == 3
        assert history[1][3] == 3
        assert first_count == 0
        assert second_count == 3

        print("\nTEST VALIDÉ : lecture Bronze, détection Silver, double réservation, rollback et reprise SUCCESS.")
        print(f"Acquisition : {acquisition_id}")
        print(f"Version     : {dataset_version_id}")
        print(f"Ressource   : {resource_name}")

        if keep_artifacts:
            logger.warning(
                "--keep-artifacts activé : les métadonnées et le fichier de test sont conservés."
            )

    finally:
        if not keep_artifacts:
            cleanup_test_artifacts(
                acquisition_id=acquisition_id,
                dataset_version_id=dataset_version_id,
                sha256=sha256,
                bronze_file=bronze_file,
            )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Teste l'échec, le rollback, la réservation et la reprise d'un chargement Silver."
    )
    parser.add_argument(
        "--keep-artifacts",
        action="store_true",
        help="Conserve les métadonnées et le fichier Bronze de test pour diagnostic.",
    )
    args = parser.parse_args()
    run_test(keep_artifacts=args.keep_artifacts)


if __name__ == "__main__":
    main()
