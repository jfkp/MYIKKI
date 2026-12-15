from __future__ import annotations

import hashlib
import logging
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


logger = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 1024
DEFAULT_CONTENT_SUFFIX = ".json.gz"


def calculate_sha256(path: Path) -> str:
    """Calcule le SHA-256 d'un fichier par blocs de 1 Mio."""
    path = Path(path)
    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(chunk)

    return digest.hexdigest()


def validate_sha256(value: str) -> None:
    """Vérifie qu'une valeur est un SHA-256 hexadécimal minuscule valide."""
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(char not in "0123456789abcdef" for char in value)
    ):
        raise ValueError(f"SHA-256 invalide : {value!r}")


def _validate_suffix(suffix: str) -> str:
    """Valide le suffixe ajouté au nom d'objet, sans accepter de chemin."""
    if (
        not isinstance(suffix, str)
        or not suffix.startswith(".")
        or suffix in {".", ".."}
        or "/" in suffix
        or "\\" in suffix
        or "\x00" in suffix
    ):
        raise ValueError(
            "suffix doit être une extension de fichier, par exemple "
            "'.json.gz' ou '.csv.gz', sans séparateur de chemin."
        )
    return suffix


def _remove_temporary_file(path: Path) -> None:
    """Supprime le fichier temporaire ; un échec de nettoyage est non bloquant."""
    try:
        path.unlink(missing_ok=True)
    except OSError:
        # La publication de l'objet est déjà acquise. Ne pas la déclarer
        # échouée uniquement parce que le temporaire n'a pas pu être nettoyé.
        logger.warning(
            "Objet publié, mais impossible de supprimer le fichier temporaire : %s",
            path,
            exc_info=True,
        )


@contextmanager
def _sha256_lock(content_root: Path, sha256: str) -> Iterator[None]:
    """Verrou interprocessus par hash, compatible Windows et POSIX.

    Les fichiers de verrouillage sont conservés : supprimer un lock file après
    déverrouillage pourrait permettre à deux processus de verrouiller deux
    inodes/fichiers différents pour le même SHA-256.
    Le système d'exploitation libère le verrou si le processus se termine.
    """
    lock_dir = content_root / ".locks"
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_path = lock_dir / f"{sha256}.lock"

    with lock_path.open("a+b") as lock_stream:
        if os.name == "nt":
            import msvcrt

            # msvcrt verrouille une plage d'octets : garantir que l'octet 0 existe.
            lock_stream.seek(0, os.SEEK_END)
            if lock_stream.tell() == 0:
                lock_stream.write(b"\0")
                lock_stream.flush()
            lock_stream.seek(0)
            msvcrt.locking(lock_stream.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                lock_stream.seek(0)
                msvcrt.locking(lock_stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock_stream.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock_stream.fileno(), fcntl.LOCK_UN)


def publish_content(
    temporary_path: Path,
    content_root: Path,
    expected_sha256: str,
    *,
    suffix: str = DEFAULT_CONTENT_SUFFIX,
) -> tuple[Path, bool]:
    """Publie un fichier dans un stockage adressé par contenu (SHA-256).

    Arborescence par défaut :
        content_root/<2 premiers caractères SHA>/<SHA>.json.gz

    Le suffixe est configurable, par exemple '.csv.gz' pour la BAN.
    Retourne (chemin de l'objet, contenu déjà présent).

    La publication repose sur os.link() : la création de la destination est
    atomique et ne remplace jamais un objet existant. Le fichier temporaire
    et le stockage doivent donc être sur le même système de fichiers.

    Un verrou interprocessus par SHA-256 sérialise la vérification des suffixes
    et la publication. Un même contenu ne peut donc pas être publié sous deux
    chemins physiques concurrents, même si deux processus demandent des
    suffixes différents.
    """
    temporary_path = Path(temporary_path)
    content_root = Path(content_root)
    suffix = _validate_suffix(suffix)

    if not temporary_path.is_file():
        raise FileNotFoundError(f"Fichier temporaire introuvable : {temporary_path}")

    validate_sha256(expected_sha256)

    actual_sha256 = calculate_sha256(temporary_path)
    if actual_sha256 != expected_sha256:
        raise ValueError(
            "Le SHA-256 du fichier temporaire ne correspond pas "
            f"à celui attendu : {actual_sha256} != {expected_sha256}"
        )

    content_root.mkdir(parents=True, exist_ok=True)

    # La vérification des objets existants et la création du lien physique
    # doivent impérativement être dans la même section critique.
    with _sha256_lock(content_root, expected_sha256):
        object_dir = content_root / expected_sha256[:2]
        object_dir.mkdir(parents=True, exist_ok=True)
        object_path = object_dir / f"{expected_sha256}{suffix}"

        # Évite que le nettoyage du temporaire supprime l'objet canonique.
        if temporary_path.resolve() == object_path.resolve():
            raise ValueError(
                "Le fichier temporaire ne peut pas être le chemin canonique "
                f"de l'objet : {object_path}"
            )

        # Un SHA-256 désigne un seul objet physique, quel que soit le suffixe.
        for existing_path in object_dir.glob(f"{expected_sha256}.*"):
            if not existing_path.is_file():
                raise RuntimeError(
                    "Une entrée portant le SHA-256 attendu existe mais n'est "
                    f"pas un fichier : {existing_path}"
                )

            existing_sha256 = calculate_sha256(existing_path)
            if existing_sha256 != expected_sha256:
                raise RuntimeError(
                    "Objet Bronze existant corrompu : "
                    f"{existing_path}. Aucun écrasement automatique n'est effectué."
                )

            if existing_path != object_path:
                _remove_temporary_file(temporary_path)
                return existing_path, True

        try:
            # Création atomique sans écrasement de la destination.
            os.link(temporary_path, object_path)
        except FileExistsError:
            # Défense supplémentaire : la destination a pu être créée par
            # un acteur externe ne respectant pas le verrouillage applicatif.
            if not object_path.is_file():
                raise RuntimeError(
                    "La destination existe mais n'est pas un fichier : "
                    f"{object_path}"
                )

            existing_sha256 = calculate_sha256(object_path)
            if existing_sha256 != expected_sha256:
                raise RuntimeError(
                    "Objet Bronze existant corrompu : "
                    f"{object_path}. Aucun écrasement automatique n'est effectué."
                )

            _remove_temporary_file(temporary_path)
            return object_path, True
        except OSError as exc:
            raise RuntimeError(
                "Impossible de publier l'objet Bronze : "
                f"{object_path}. Vérifier notamment que le fichier temporaire "
                "et le stockage sont sur le même système de fichiers et que "
                f"les droits permettent la création d'un lien physique. Détail : {exc}"
            ) from exc

        _remove_temporary_file(temporary_path)
        return object_path, False
