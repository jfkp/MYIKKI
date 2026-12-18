
"""PostgreSQL advisory lock for generic Gold BUILD execution."""

from __future__ import annotations

import hashlib
from contextlib import contextmanager
from typing import Any, Callable, ContextManager, Iterator

from scripts.common.database import get_connection
from scripts.gold.source.fingerprint import canonical_json


class GoldBuildLockError(RuntimeError):
    """Raised when the Gold BUILD lock cannot be managed safely."""


class PostgresAdvisoryBuildLock:
    """Serialize Gold builds sharing the same publication identity."""

    LOCK_PREFIX = "ban-geolocalisation:gold-publication:"

    def __init__(
        self,
        connection_factory: Callable[[], Any] | None = None,
    ) -> None:
        self._connection_factory = connection_factory

    def __call__(self, plan: Any) -> ContextManager[None]:
        """Return a context manager holding the publication lock."""
        return self._locked(plan)

    @contextmanager
    def _locked(self, plan: Any) -> Iterator[None]:
        """Acquire the publication lock for the duration of a BUILD."""
        lock_key = self.publication_lock_key(plan)

        connection_factory = (
            self._connection_factory
            if self._connection_factory is not None
            else get_connection
        )

        with connection_factory() as connection:
            # Session-level advisory locks survive transaction boundaries.
            # Autocommit avoids keeping a transaction open during the BUILD.
            connection.autocommit = True

            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT pg_advisory_lock(%s)",
                    (lock_key,),
                )

            try:
                yield
            finally:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT pg_advisory_unlock(%s)",
                        (lock_key,),
                    )
                    row = cursor.fetchone()

                if row is None or row[0] is not True:
                    raise GoldBuildLockError(
                        "The PostgreSQL advisory BUILD lock "
                        f"(key={lock_key}) was not held by the "
                        "BUILD connection at release time."
                    )

    @classmethod
    def publication_lock_key(cls, plan: Any) -> int:
        """Return the stable signed 64-bit key for a publication identity."""
        try:
            config = plan.config
            context = plan.context

            identity = (
                config.domain.name,
                config.domain.publication_name,
                config.domain.scope["scope_type"],
                context.scope_key,
            )
        except (AttributeError, KeyError, TypeError) as exc:
            raise ValueError(
                "Cannot build advisory lock identity from the Gold plan."
            ) from exc

        if any(
            not isinstance(value, str) or not value.strip()
            for value in identity
        ):
            raise ValueError(
                f"Incomplete Gold publication lock identity: {identity!r}."
            )

        payload = (
            cls.LOCK_PREFIX + canonical_json(identity)
        ).encode("utf-8")

        return int.from_bytes(
            hashlib.sha256(payload).digest()[:8],
            byteorder="big",
            signed=True,
        )
