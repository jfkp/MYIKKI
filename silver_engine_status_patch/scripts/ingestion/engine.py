from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import logging
from typing import Any, Callable
import uuid


class UnitStatus(str, Enum):
    """Statut métier du traitement d'une unité scope x ressource."""

    LOADED = "LOADED"
    SKIPPED_ALREADY_LOADED = "SKIPPED_ALREADY_LOADED"
    SKIPPED_IN_PROGRESS = "SKIPPED_IN_PROGRESS"
    FAILED = "FAILED"
    VALIDATED = "VALIDATED"  # DRY-RUN : contrôles effectués, aucune écriture.


@dataclass(frozen=True)
class UnitLoadResult:
    """Résultat explicite retourné par le loader pour une unité."""

    status: UnitStatus
    records_read: int = 0
    records_loaded: int = 0
    detail: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.status, UnitStatus):
            raise TypeError("status doit être une valeur UnitStatus.")
        if self.records_read < 0 or self.records_loaded < 0:
            raise ValueError("Les compteurs de lignes ne peuvent pas être négatifs.")
        if self.records_loaded > self.records_read:
            raise ValueError("records_loaded ne peut pas dépasser records_read.")


@dataclass(frozen=True, init=False)
class IngestionRunResult:
    """Bilan détaillé, avec constructeur compatible avec l'ancien contrat."""

    total_units: int
    loaded_units: int
    skipped_already_loaded_units: int
    skipped_in_progress_units: int
    failed_units: int
    validated_units: int

    def __init__(
        self,
        total_units: int,
        succeeded_units: int | None = None,
        failed_units: int = 0,
        *,
        loaded_units: int | None = None,
        skipped_already_loaded_units: int = 0,
        skipped_in_progress_units: int = 0,
        validated_units: int = 0,
    ) -> None:
        # L'ancien constructeur (total_units, succeeded_units, failed_units)
        # reste accepté ; ses succès sont interprétés comme des chargements.
        if loaded_units is None:
            loaded_units = succeeded_units if succeeded_units is not None else 0
        elif succeeded_units is not None:
            raise TypeError("Ne pas combiner succeeded_units et les compteurs détaillés.")
        values = (total_units, loaded_units, skipped_already_loaded_units,
                  skipped_in_progress_units, failed_units, validated_units)
        if any(isinstance(value, bool) or not isinstance(value, int) or value < 0 for value in values):
            raise ValueError("Les compteurs du bilan doivent être des entiers positifs ou nuls.")
        if sum(values[1:]) != total_units:
            raise ValueError("La somme des statuts doit être égale à total_units.")
        object.__setattr__(self, "total_units", total_units)
        object.__setattr__(self, "loaded_units", loaded_units)
        object.__setattr__(self, "skipped_already_loaded_units", skipped_already_loaded_units)
        object.__setattr__(self, "skipped_in_progress_units", skipped_in_progress_units)
        object.__setattr__(self, "failed_units", failed_units)
        object.__setattr__(self, "validated_units", validated_units)

    @property
    def succeeded_units(self) -> int:
        """Compatibilité : unités chargées, ignorées ou validées."""
        return (
            self.loaded_units
            + self.skipped_already_loaded_units
            + self.skipped_in_progress_units
            + self.validated_units
        )

    @property
    def skipped_units(self) -> int:
        return self.skipped_already_loaded_units + self.skipped_in_progress_units

    @property
    def exit_code(self) -> int:
        return 1 if self.failed_units else 0


class SilverIngestionEngine:
    """Orchestrateur Silver indépendant des domaines et des formats.

    L'Engine pilote uniquement le plan scope x ressource. Le loader injecté
    reste responsable des contrôles Bronze, de la réservation, de la transaction
    Silver/SUCCESS et de la clôture FAILED.
    """

    def __init__(
        self,
        unit_loader: Callable[..., UnitLoadResult | int],
        logger: logging.Logger | None = None,
    ) -> None:
        if not callable(unit_loader):
            raise TypeError("unit_loader doit être appelable.")
        self._unit_loader = unit_loader
        self._logger = logger or logging.getLogger(__name__)

    @staticmethod
    def _normalize_result(result: UnitLoadResult | int) -> UnitLoadResult:
        # Compatibilité transitoire avec les loaders historiques retournant 0/1.
        if isinstance(result, UnitLoadResult):
            return result
        if isinstance(result, bool) or not isinstance(result, int):
            raise TypeError("Le loader doit retourner UnitLoadResult ou un entier 0/1.")
        if result == 0:
            return UnitLoadResult(UnitStatus.LOADED)
        return UnitLoadResult(UnitStatus.FAILED, detail=f"Code retour historique : {result}")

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
        counts = {status: 0 for status in UnitStatus}
        attempted = 0
        self._logger.info(
            "Démarrage Engine Silver : acquisition=%s, scopes=%s, ressources=%s",
            acquisition_id, scopes, resources,
        )

        for scope in scopes:
            for resource_name in resources:
                attempted += 1
                self._logger.info(
                    "Unité %s/%s : %s/%s/%s",
                    attempted, total, scope.get("scope_type"),
                    scope.get("scope_code"), resource_name,
                )
                try:
                    raw_result = self._unit_loader(
                        acquisition_id=acquisition_id,
                        scope=scope,
                        layer_name=resource_name,
                        dry_run=dry_run,
                        bundle=bundle,
                    )
                    result = self._normalize_result(raw_result)
                    counts[result.status] += 1
                    log = self._logger.error if result.status == UnitStatus.FAILED else self._logger.info
                    log(
                        "Résultat unité %s/%s/%s : %s%s",
                        scope.get("scope_type"), scope.get("scope_code"),
                        resource_name, result.status.value,
                        f" ({result.detail})" if result.detail else "",
                    )
                except Exception:
                    counts[UnitStatus.FAILED] += 1
                    self._logger.exception(
                        "Échec de l'unité %s/%s/%s ; poursuite des autres unités.",
                        scope.get("scope_type"), scope.get("scope_code"), resource_name,
                    )

        result = IngestionRunResult(
            total_units=total,
            loaded_units=counts[UnitStatus.LOADED],
            skipped_already_loaded_units=counts[UnitStatus.SKIPPED_ALREADY_LOADED],
            skipped_in_progress_units=counts[UnitStatus.SKIPPED_IN_PROGRESS],
            failed_units=counts[UnitStatus.FAILED],
            validated_units=counts[UnitStatus.VALIDATED],
        )
        self._logger.info(
            "Fin Engine Silver : total=%s, chargées=%s, déjà chargées=%s, "
            "en cours=%s, validées DRY-RUN=%s, échecs=%s",
            result.total_units, result.loaded_units,
            result.skipped_already_loaded_units,
            result.skipped_in_progress_units, result.validated_units,
            result.failed_units,
        )
        return result
