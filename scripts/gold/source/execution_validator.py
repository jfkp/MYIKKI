
"""Validation of normalized Silver execution provenance."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from scripts.gold.source.discovery_models import SourceDiscoveryPolicy


class ExecutionValidationError(ValueError):
    """Raised when a Silver execution is not eligible for Gold discovery."""


class ExecutionValidator:
    """Validate a normalized Silver execution against a discovery policy.

    This component is deliberately independent from:
    - PostgreSQL and SQL repositories;
    - YAML configuration loading;
    - domain-specific naming conventions.
    """

    REQUIRED_FIELDS = (
        "execution_id",
        "status",
        "layer_name",
        "scope_code",
        "country_code",
        "scope_type",
        "records_read",
        "records_loaded",
        "completed_at",
        "acquisition_id",
        "acquisition_source_name",
        "acquisition_vintage",
        "acquisition_scope_type",
        "acquisition_scope_codes",
        "global_acquisition_status",
        "resource_acquisition_status",
        "acquisition_sha256",
        "dataset_version_id",
        "source_name",
        "vintage",
        "content_hash",
    )

    def validate(
        self,
        execution: Mapping[str, Any],
        policy: SourceDiscoveryPolicy,
    ) -> None:
        """Validate one normalized execution.

        Returns None when the execution is eligible.
        Raises ExecutionValidationError otherwise.
        """

        if not isinstance(execution, Mapping):
            raise TypeError("execution must be a Mapping.")

        if not isinstance(policy, SourceDiscoveryPolicy):
            raise TypeError(
                "policy must be a SourceDiscoveryPolicy."
            )

        self._validate_policy(policy)
        self._validate_required_fields(execution)

        self._validate_identifiers(execution)
        self._validate_statuses(execution)
        self._validate_source(execution, policy)
        self._validate_vintage(execution)
        self._validate_scope(execution, policy)
        self._validate_completion(execution)
        self._validate_record_counts(execution)
        self._validate_dataset_version(execution)
        self._validate_hashes(execution)

    @staticmethod
    def _validate_policy(policy: SourceDiscoveryPolicy) -> None:
        if (
            not isinstance(policy.source_name, str)
            or not policy.source_name.strip()
        ):
            raise ExecutionValidationError(
                "Policy source_name must be a non-empty string."
            )

        if (
            not isinstance(policy.expected_scope_type, str)
            or not policy.expected_scope_type.strip()
        ):
            raise ExecutionValidationError(
                "Policy expected_scope_type must be a non-empty string."
            )

        if not policy.required_layers:
            raise ExecutionValidationError(
                "Policy must define at least one required source layer."
            )

        if any(
            not isinstance(layer, str) or not layer.strip()
            for layer in policy.required_layers
        ):
            raise ExecutionValidationError(
                "Policy required_layers contains an invalid value."
            )

        if any(
            not isinstance(code, str) or not code.strip()
            for code in policy.allowed_scope_codes
        ):
            raise ExecutionValidationError(
                "Policy allowed_scope_codes contains an invalid value."
            )

    @classmethod
    def _validate_required_fields(
        cls,
        execution: Mapping[str, Any],
    ) -> None:
        missing = [
            field
            for field in cls.REQUIRED_FIELDS
            if field not in execution
        ]

        if missing:
            raise ExecutionValidationError(
                "Execution is missing required fields: "
                + ", ".join(missing)
            )

    @staticmethod
    def _require_non_empty_string(
        execution: Mapping[str, Any],
        field: str,
    ) -> str:
        value = execution[field]

        if not isinstance(value, str) or not value.strip():
            raise ExecutionValidationError(
                f"Execution field {field!r} must be a non-empty string."
            )

        return value

    @classmethod
    def _validate_identifiers(
        cls,
        execution: Mapping[str, Any],
    ) -> None:
        for field in ("execution_id", "acquisition_id"):
            value = execution[field]

            if value is None:
                raise ExecutionValidationError(
                    f"Execution field {field!r} is required."
                )

        cls._require_non_empty_string(execution, "layer_name")

    @classmethod
    def _validate_statuses(
        cls,
        execution: Mapping[str, Any],
    ) -> None:
        status_fields = (
            "status",
            "global_acquisition_status",
            "resource_acquisition_status",
        )

        for field in status_fields:
            value = execution[field]

            if value != "SUCCESS":
                raise ExecutionValidationError(
                    f"Execution field {field!r} must be 'SUCCESS'; "
                    f"received {value!r}."
                )

    @classmethod
    def _validate_source(
        cls,
        execution: Mapping[str, Any],
        policy: SourceDiscoveryPolicy,
    ) -> None:
        source_name = cls._require_non_empty_string(
            execution,
            "source_name",
        )
        acquisition_source_name = cls._require_non_empty_string(
            execution,
            "acquisition_source_name",
        )

        if source_name != policy.source_name:
            raise ExecutionValidationError(
                "Execution source_name does not match the discovery policy."
            )

        if acquisition_source_name != policy.source_name:
            raise ExecutionValidationError(
                "Execution acquisition_source_name does not match "
                "the discovery policy."
            )

    @staticmethod
    def _validate_vintage(
        execution: Mapping[str, Any],
    ) -> None:
        vintage = execution["vintage"]
        acquisition_vintage = execution["acquisition_vintage"]

        if vintage is None:
            raise ExecutionValidationError(
                "Execution vintage is required."
            )

        if acquisition_vintage is None:
            raise ExecutionValidationError(
                "Execution acquisition_vintage is required."
            )

        if acquisition_vintage != vintage:
            raise ExecutionValidationError(
                "Execution acquisition_vintage does not match vintage."
            )

    @classmethod
    def _validate_scope(
        cls,
        execution: Mapping[str, Any],
        policy: SourceDiscoveryPolicy,
    ) -> None:
        scope_code = cls._require_non_empty_string(
            execution,
            "scope_code",
        )
        country_code = cls._require_non_empty_string(
            execution,
            "country_code",
        )
        scope_type = cls._require_non_empty_string(
            execution,
            "scope_type",
        )
        acquisition_scope_type = cls._require_non_empty_string(
            execution,
            "acquisition_scope_type",
        )

        if scope_type != policy.expected_scope_type:
            raise ExecutionValidationError(
                "Execution scope_type does not match "
                "the discovery policy."
            )

        if acquisition_scope_type != scope_type:
            raise ExecutionValidationError(
                "Execution acquisition_scope_type does not match scope_type."
            )

        acquisition_scope_codes = execution["acquisition_scope_codes"]

        if (
            not isinstance(acquisition_scope_codes, Sequence)
            or isinstance(acquisition_scope_codes, (str, bytes, bytearray))
        ):
            raise ExecutionValidationError(
                "Execution acquisition_scope_codes must be a sequence."
            )

        normalized_codes = {
            str(code)
            for code in acquisition_scope_codes
            if code is not None
        }

        if not normalized_codes:
            raise ExecutionValidationError(
                "Execution acquisition_scope_codes cannot be empty."
            )

        if scope_code not in normalized_codes:
            raise ExecutionValidationError(
                "Execution scope_code is not present in "
                "acquisition_scope_codes."
            )

        if (
            policy.allowed_scope_codes
            and scope_code not in policy.allowed_scope_codes
        ):
            raise ExecutionValidationError(
                "Execution scope_code is not allowed by the discovery policy."
            )

    @staticmethod
    def _validate_completion(
        execution: Mapping[str, Any],
    ) -> None:
        if execution["completed_at"] is None:
            raise ExecutionValidationError(
                "Execution completed_at is required."
            )

    @staticmethod
    def _validate_record_counts(
        execution: Mapping[str, Any],
    ) -> None:
        counters = ("records_read", "records_loaded")

        for field in counters:
            value = execution[field]

            if isinstance(value, bool) or not isinstance(value, int):
                raise ExecutionValidationError(
                    f"Execution field {field!r} must be an integer."
                )

            if value < 0:
                raise ExecutionValidationError(
                    f"Execution field {field!r} cannot be negative."
                )

        if execution["records_read"] != execution["records_loaded"]:
            raise ExecutionValidationError(
                "Execution records_read does not match records_loaded."
            )

    @staticmethod
    def _validate_dataset_version(
        execution: Mapping[str, Any],
    ) -> None:
        if execution["dataset_version_id"] is None:
            raise ExecutionValidationError(
                "Execution dataset_version_id is required."
            )

    @classmethod
    def _validate_hashes(
        cls,
        execution: Mapping[str, Any],
    ) -> None:
        content_hash = cls._require_non_empty_string(
            execution,
            "content_hash",
        )
        acquisition_sha256 = cls._require_non_empty_string(
            execution,
            "acquisition_sha256",
        )

        if content_hash != acquisition_sha256:
            raise ExecutionValidationError(
                "Execution content_hash does not match acquisition_sha256."
            )
