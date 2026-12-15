from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any, Callable
import uuid


@dataclass(frozen=True)
class IngestionRunResult:
    """Bilan stable d'une orchestration multi-scope / multi-ressource."""

    total_units: int
    succeeded_units: int
    failed_units: int

    @property
    def exit_code(self) -> int:
        return 1 if self.failed_units else 0


class SilverIngestionEngine:
    """Orchestrateur Silver indépendant des domaines et des formats.

    L'Engine pilote uniquement le plan d'exécution (scope x ressource) et
    l'isolation des unités. Le traitement d'une unité est injecté par
    ``unit_loader`` : il conserve la responsabilité des contrôles Bronze,
    de la réservation, de la transaction Silver/SUCCESS et du statut FAILED.

    Il ne connaît ni Cadastre, ni BAN, ni BD TOPO, ni PostgreSQL.
    """

    def __init__(
        self,
        unit_loader: Callable[..., int],
        logger: logging.Logger | None = None,
    ) -> None:
        if not callable(unit_loader):
            raise TypeError("unit_loader doit être appelable.")
        self._unit_loader = unit_loader
        self._logger = logger or logging.getLogger(__name__)

    def run(
        self,
        *,
        acquisition_id: uuid.UUID,
        scopes: list[dict[str, str]],
        resources: list[str],
        dry_run: bool = False,
        bundle: Any = None,
    ) -> IngestionRunResult:
        if not isinstance(acquisition_id, uuid.UUID):
            raise TypeError("acquisition_id doit être un UUID.")
        if not scopes:
            raise ValueError("Au moins un scope doit être fourni à l'Engine.")
        if not resources:
            raise ValueError("Au moins une ressource doit être fournie à l'Engine.")

        total = len(scopes) * len(resources)
        succeeded = 0
        failed = 0

        self._logger.info(
            "Démarrage Engine Silver : acquisition=%s, scopes=%s, ressources=%s",
            acquisition_id,
            scopes,
            resources,
        )

        for scope in scopes:
            for resource_name in resources:
                unit_number = succeeded + failed + 1
                self._logger.info(
                    "Unité %s/%s : %s/%s/%s",
                    unit_number,
                    total,
                    scope.get("scope_type"),
                    scope.get("scope_code"),
                    resource_name,
                )
                try:
                    result = self._unit_loader(
                        acquisition_id=acquisition_id,
                        scope=scope,
                        layer_name=resource_name,
                        dry_run=dry_run,
                        bundle=bundle,
                    )
                    if result == 0:
                        succeeded += 1
                    else:
                        failed += 1
                        self._logger.error(
                            "L'unité %s/%s a retourné le code %s.",
                            scope.get("scope_type"),
                            scope.get("scope_code"),
                            result,
                        )
                except Exception:
                    failed += 1
                    self._logger.exception(
                        "Échec de l'unité %s/%s/%s ; poursuite des autres unités.",
                        scope.get("scope_type"),
                        scope.get("scope_code"),
                        resource_name,
                    )

        result = IngestionRunResult(
            total_units=total,
            succeeded_units=succeeded,
            failed_units=failed,
        )
        self._logger.info(
            "Fin Engine Silver : unités=%s, réussies/ignorées=%s, échecs=%s",
            result.total_units,
            result.succeeded_units,
            result.failed_units,
        )
        return result
