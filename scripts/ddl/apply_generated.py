
from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT_DIR / ".env"

OUTPUT_DIR = ROOT_DIR / "generated" / "ddl_v2_external_db"

SQL_FILES = [
    "01_schemas.sql",
    "02_sequences.sql",
    "03_tables.sql",
    "04_constraints.sql",
    "05_foreign_keys_internal.sql",
    "06_foreign_keys_external_review.sql",
    "07_indexes.sql",
    "08_comments.sql",
    "09_security.sql",
]

EXPECTED_DATABASE = "myikki"
EXPECTED_OWNER = "ban_owner"
EXPECTED_ADMIN = "postgres"


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )


def load_configuration() -> dict:
    load_dotenv(ENV_FILE, override=False)

    config = {
        "dbname": os.getenv("DB_NAME"),
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "user": os.getenv("DDL_ADMIN_USER"),
        "password": os.getenv("DDL_ADMIN_PASSWORD"),
    }

    missing = [
        key for key, value in config.items()
        if value is None or value == ""
    ]

    if missing:
        raise ValueError(
            f"Configuration manquante : {', '.join(missing)}"
        )

    if config["dbname"] != EXPECTED_DATABASE:
        raise ValueError(
            f"Base inattendue : {config['dbname']!r}. "
            f"Base attendue : {EXPECTED_DATABASE!r}."
        )

    if config["user"] != EXPECTED_ADMIN:
        raise ValueError(
            f"Utilisateur administratif attendu : {EXPECTED_ADMIN}."
        )

    return config


def validate_files() -> list[tuple[str, str]]:
    scripts = []

    for filename in SQL_FILES:
        path = OUTPUT_DIR / filename

        if not path.is_file():
            raise FileNotFoundError(
                f"Script SQL absent : {path}"
            )

        sql = path.read_text(encoding="utf-8").strip()

        if not sql:
            logging.warning("Script vide : %s", filename)

        scripts.append((filename, sql))

    return scripts


def validate_connection(conn) -> None:
    row = conn.execute(
        """
        SELECT
            current_database(),
            current_user,
            session_user,
            pg_has_role(session_user, %s, 'MEMBER')
        """,
        (EXPECTED_OWNER,),
    ).fetchone()

    database, current_user, session_user, can_assume_owner = row

    logging.info("Base connectée : %s", database)
    logging.info("Session utilisateur : %s", session_user)

    if database != EXPECTED_DATABASE:
        raise RuntimeError(
            f"Mauvaise base connectée : {database}"
        )

    if session_user != EXPECTED_ADMIN:
        raise RuntimeError(
            f"Session administrative incorrecte : {session_user}"
        )

    if not can_assume_owner:
        raise RuntimeError(
            f"{session_user} ne peut pas prendre le rôle {EXPECTED_OWNER}"
        )

    conn.execute(f'SET ROLE "{EXPECTED_OWNER}"')

    current_user = conn.execute(
        "SELECT current_user"
    ).fetchone()[0]

    if current_user != EXPECTED_OWNER:
        raise RuntimeError(
            f"SET ROLE incorrect : {current_user}"
        )

    logging.info("Rôle courant validé : %s", current_user)


def execute_scripts(conn, scripts) -> None:
    for index, (filename, sql) in enumerate(scripts, start=1):
        logging.info(
            "[%s/%s] Exécution de %s",
            index,
            len(scripts),
            filename,
        )

        if not sql:
            logging.info("Aucune instruction à exécuter.")
            continue

        try:
            # prepare=False permet l'exécution de plusieurs
            # instructions SQL et de blocs DO dans un même fichier.
            conn.execute(sql, prepare=False)

            logging.info("SUCCÈS : %s", filename)

        except Exception:
            logging.exception(
                "ÉCHEC pendant l'exécution de %s",
                filename,
            )
            raise


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Exécution contrôlée du DDL PostgreSQL V2."
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Autorise réellement l'exécution des scripts SQL.",
    )

    args = parser.parse_args()

    configure_logging()

    try:
        config = load_configuration()
        scripts = validate_files()

        logging.info("Base cible : %s", config["dbname"])
        logging.info("Répertoire DDL : %s", OUTPUT_DIR)
        logging.info("Scripts détectés : %s", len(scripts))

        if not args.apply:
            logging.info(
                "MODE PRÉPARATION : aucun SQL exécuté. "
                "Utiliser --apply pour lancer le déploiement."
            )
            return 0

        # Autocommit respecte les transactions BEGIN/COMMIT
        # déjà présentes dans les fichiers SQL.
        with psycopg.connect(
            **config,
            autocommit=True,
        ) as conn:

            validate_connection(conn)
            execute_scripts(conn, scripts)

        logging.info(
            "DÉPLOIEMENT DDL V2 TERMINÉ AVEC SUCCÈS."
        )

        return 0

    except Exception:
        logging.exception("ÉCHEC DU DÉPLOIEMENT DDL V2.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
