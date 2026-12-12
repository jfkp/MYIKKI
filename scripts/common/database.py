
from __future__ import annotations

import logging
import os

from contextlib import contextmanager
from typing import Iterator, Any

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

from scripts.common.paths import ENV_FILE


logger = logging.getLogger(__name__)

# Chargement des variables d'environnement du projet
load_dotenv(ENV_FILE, override=False)


def get_connection_params() -> dict[str, Any]:
    """Retourne les paramètres de connexion PostgreSQL."""

    params = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "dbname": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "connect_timeout": int(
            os.getenv("DB_CONNECT_TIMEOUT", "10")
        ),
    }

    missing = [
        key
        for key in ("dbname", "user", "password")
        if not params[key]
    ]

    if missing:
        raise ValueError(
            "Paramètres PostgreSQL manquants dans .env : "
            + ", ".join(missing)
        )

    return params


@contextmanager
def get_connection() -> Iterator[psycopg.Connection]:
    """
    Ouvre une connexion PostgreSQL.

    La connexion est fermée automatiquement.
    La transaction est validée si aucune exception ne survient,
    sinon elle est annulée.

    Seules les erreurs rencontrées pendant l'ouverture de la
    connexion sont journalisées comme erreurs de connexion.
    Les exceptions applicatives et SQL sont propagées à l'appelant.
    """

    params = get_connection_params()

    # 1. Ouverture de la connexion
    try:
        connection = psycopg.connect(**params)

    except Exception:
        logger.exception(
            "Impossible d'établir la connexion PostgreSQL."
        )
        raise

    # 2. Gestion transactionnelle
    # Une exception dans le bloc appelant entraîne un rollback.
    # Elle n'est pas journalisée ici comme une erreur de connexion.
    with connection:
        yield connection


@contextmanager
def get_cursor(
    row_factory=dict_row,
) -> Iterator[psycopg.Cursor]:
    """Fournit un curseur PostgreSQL avec résultats dictionnaires."""

    with get_connection() as connection:
        with connection.cursor(
            row_factory=row_factory
        ) as cursor:
            yield cursor


def test_connection() -> dict[str, Any]:
    """Teste la connexion PostgreSQL."""

    with get_cursor() as cursor:
        cursor.execute(
            """
            SELECT
                current_database() AS database,
                current_user AS username,
                version() AS version,
                current_timestamp AS server_time
            """
        )

        return cursor.fetchone()
