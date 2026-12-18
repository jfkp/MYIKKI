
"""Orchestration of Silver source discovery for Gold builds."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol
from uuid import UUID

from scripts.gold.source.discovery_models import (
    SourceDiscoveryContext,
    SourceDiscoveryPolicy,
    SourceDiscoveryResult,
)
from scripts.gold.source.execution_validator import (
    ExecutionValidationError,
    ExecutionValidator,
)


class SourceRepository(Protocol):
    """Repository contract required by source discovery."""

    def get_execution(self, execution_id: UUID) -> dict[str, Any]:
        ...

    def get_scope_executions(
        self,
        anchor: Mapping[str, Any],
    ) -> list[dict[str, Any]]:
        ...


class SourceDiscoveryError(RuntimeError):
    """Raised when required Silver sources cannot be discovered."""


class SourceDiscovery:
    """Discover and select valid Silver executions for a Gold build."""

    def __init__(
        self,
        repository: SourceRepository,
        validator: ExecutionValidator | None = None,
    ) -> None:
        if repository is None:
            raise ValueError("repository is required.")

        self.repository = repository
        self.validator = validator or ExecutionValidator()

    def discover(
        self,
        anchor_execution_id: UUID,
        policy: SourceDiscoveryPolicy,
    ) -> SourceDiscoveryResult:
        """Discover the latest valid execution for each required layer."""

        if anchor_execution_id is None:
            raise ValueError("anchor_execution_id is required.")

        if not isinstance(policy, SourceDiscoveryPolicy):
            raise TypeError("policy must be a SourceDiscoveryPolicy.")

        anchor = self.repository.get_execution(anchor_execution_id)

        if not isinstance(anchor, Mapping) or not anchor:
            raise SourceDiscoveryError(
                "The anchor execution repository result is empty or invalid."
            )

        try:
            self.validator.validate(anchor, policy)
        except ExecutionValidationError as exc:
            raise SourceDiscoveryError(
                f"Anchor execution is not eligible: {exc}"
            ) from exc

        self._validate_anchor_identity(anchor, anchor_execution_id)

        candidates = self.repository.get_scope_executions(anchor)

        if not isinstance(candidates, list):
            raise SourceDiscoveryError(
                "Repository get_scope_executions() must return a list."
            )

        selected = self._select_required_executions(
            candidates=candidates,
            anchor=anchor,
            policy=policy,
        )

        missing_layers = [
            layer
            for layer in policy.required_layers
            if layer not in selected
        ]

        if missing_layers:
            details = self._missing_layer_details(
                missing_layers,
                candidates,
                policy,
            )
            raise SourceDiscoveryError(
                "No valid Silver execution found for required layer(s): "
                + ", ".join(missing_layers)
                + details
            )

        context = self._build_context(anchor, policy)

        return SourceDiscoveryResult(
            anchor_execution=dict(anchor),
            context=context,
            executions=selected,
        )

    @staticmethod
    def _validate_anchor_identity(
        anchor: Mapping[str, Any],
        anchor_execution_id: UUID,
    ) -> None:
        actual_id = anchor.get("execution_id")

        if actual_id != anchor_execution_id:
            raise SourceDiscoveryError(
                "Repository returned an anchor execution with a "
                "different execution_id."
            )

        if not anchor.get("acquisition_source_name"):
            raise SourceDiscoveryError(
                "Anchor execution has no acquisition_source_name."
            )

    def _select_required_executions(
        self,
        candidates: list[dict[str, Any]],
        anchor: Mapping[str, Any],
        policy: SourceDiscoveryPolicy,
    ) -> dict[str, dict[str, Any]]:
        """Select the first valid candidate for each required layer.

        The repository is responsible for returning candidates in
        descending recency order within each layer.
        """

        required_layers = set(policy.required_layers)
        selected: dict[str, dict[str, Any]] = {}

        for candidate in candidates:
            if not isinstance(candidate, Mapping):
                continue

            layer = candidate.get("layer_name")

            # Ignore configured Silver layers that are not required
            # by any enabled Gold object.
            if layer not in required_layers:
                continue

            # The first valid candidate wins because the repository
            # orders candidates from newest to oldest.
            if layer in selected:
                continue

            if not self._matches_anchor(candidate, anchor):
                continue

            try:
                self.validator.validate(candidate, policy)
            except ExecutionValidationError:
                # A more recent invalid execution must not prevent
                # selection of an older valid execution.
                continue

            selected[layer] = dict(candidate)

        return selected

    @staticmethod
    def _matches_anchor(
        candidate: Mapping[str, Any],
        anchor: Mapping[str, Any],
    ) -> bool:
        """Ensure all selected executions share the anchor identity."""

        identity_fields = (
            "country_code",
            "scope_type",
            "scope_code",
            "vintage",
            "source_name",
            "acquisition_source_name",
        )

        return all(
            candidate.get(field) == anchor.get(field)
            for field in identity_fields
        )

    @staticmethod
    def _build_context(
        anchor: Mapping[str, Any],
        policy: SourceDiscoveryPolicy,
    ) -> SourceDiscoveryContext:
        scope_type = anchor["scope_type"]
        scope_code = anchor["scope_code"]

        scope_key = (
            "national"
            if scope_type == "national"
            else f"{scope_type}:{scope_code}"
        )

        return SourceDiscoveryContext(
            source_name=policy.source_name,
            country_code=anchor["country_code"],
            scope_type=scope_type,
            scope_code=scope_code,
            scope_key=scope_key,
            vintage=anchor["vintage"],
            anchor_acquisition_id=anchor["acquisition_id"],
        )

    @staticmethod
    def _missing_layer_details(
        missing_layers: list[str],
        candidates: list[dict[str, Any]],
        policy: SourceDiscoveryPolicy,
    ) -> str:
        """Build diagnostic details without exposing SQL or DB internals."""

        details: list[str] = []

        for layer in missing_layers:
            layer_candidates = [
                candidate
                for candidate in candidates
                if isinstance(candidate, Mapping)
                and candidate.get("layer_name") == layer
            ]

            if not layer_candidates:
                details.append(f"{layer}: no candidate execution returned")
                continue

            details.append(
                f"{layer}: {len(layer_candidates)} candidate(s) rejected "
                "or outside the anchor identity"
            )

        return " Details: " + "; ".join(details) if details else ""
