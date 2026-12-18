
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from scripts.gold.source.discovery_models import SourceDiscoveryPolicy
from scripts.gold.source.execution_validator import (
    ExecutionValidationError,
    ExecutionValidator,
)


@pytest.fixture
def policy():
    return SourceDiscoveryPolicy(
        source_name="cadastre_etalab",
        expected_scope_type="department",
        required_layers=("parcelles", "communes"),
        allowed_scope_codes=("34",),
    )


@pytest.fixture
def execution():
    return {
        "execution_id": uuid4(),
        "status": "SUCCESS",
        "layer_name": "parcelles",
        "scope_code": "34",
        "country_code": "FR",
        "scope_type": "department",
        "records_read": 100,
        "records_loaded": 100,
        "completed_at": datetime.now(timezone.utc),
        "acquisition_id": uuid4(),
        "acquisition_source_name": "cadastre_etalab",
        "acquisition_vintage": "2026-09-01",
        "acquisition_scope_type": "department",
        "acquisition_scope_codes": ["34"],
        "global_acquisition_status": "SUCCESS",
        "resource_acquisition_status": "SUCCESS",
        "acquisition_sha256": "abc123",
        "dataset_version_id": 1,
        "source_name": "cadastre_etalab",
        "vintage": "2026-09-01",
        "content_hash": "abc123",
    }


@pytest.fixture
def validator():
    return ExecutionValidator()


def test_valid_execution_is_accepted(
    validator,
    execution,
    policy,
):
    assert validator.validate(execution, policy) is None


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("status", "FAILED", "status"),
        ("global_acquisition_status", "FAILED", "global_acquisition_status"),
        ("resource_acquisition_status", "FAILED", "resource_acquisition_status"),
    ],
)
def test_rejects_unsuccessful_status(
    validator,
    execution,
    policy,
    field,
    value,
    message,
):
    execution[field] = value

    with pytest.raises(ExecutionValidationError, match=message):
        validator.validate(execution, policy)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("source_name", "another_source", "source_name"),
        (
            "acquisition_source_name",
            "another_source",
            "acquisition_source_name",
        ),
    ],
)
def test_rejects_source_mismatch(
    validator,
    execution,
    policy,
    field,
    value,
    message,
):
    execution[field] = value

    with pytest.raises(ExecutionValidationError, match=message):
        validator.validate(execution, policy)


def test_rejects_vintage_mismatch(
    validator,
    execution,
    policy,
):
    execution["acquisition_vintage"] = "2025-01-01"

    with pytest.raises(ExecutionValidationError, match="vintage"):
        validator.validate(execution, policy)


def test_rejects_missing_vintage(
    validator,
    execution,
    policy,
):
    execution["vintage"] = None

    with pytest.raises(ExecutionValidationError, match="vintage"):
        validator.validate(execution, policy)


def test_rejects_acquisition_scope_type_mismatch(
    validator,
    execution,
    policy,
):
    execution["acquisition_scope_type"] = "region"

    with pytest.raises(
        ExecutionValidationError,
        match="acquisition_scope_type",
    ):
        validator.validate(execution, policy)


def test_rejects_unexpected_scope_type(
    validator,
    execution,
    policy,
):
    execution["scope_type"] = "region"
    execution["acquisition_scope_type"] = "region"

    with pytest.raises(ExecutionValidationError, match="scope_type"):
        validator.validate(execution, policy)


def test_rejects_missing_completion_timestamp(
    validator,
    execution,
    policy,
):
    execution["completed_at"] = None

    with pytest.raises(ExecutionValidationError, match="completed_at"):
        validator.validate(execution, policy)


def test_rejects_record_count_mismatch(
    validator,
    execution,
    policy,
):
    execution["records_loaded"] = 99

    with pytest.raises(ExecutionValidationError, match="records_read"):
        validator.validate(execution, policy)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("records_read", -1),
        ("records_loaded", -1),
        ("records_read", True),
        ("records_loaded", False),
        ("records_read", "100"),
        ("records_loaded", 100.0),
    ],
)
def test_rejects_invalid_record_counts(
    validator,
    execution,
    policy,
    field,
    value,
):
    execution[field] = value

    with pytest.raises(ExecutionValidationError):
        validator.validate(execution, policy)


def test_rejects_missing_dataset_version(
    validator,
    execution,
    policy,
):
    execution["dataset_version_id"] = None

    with pytest.raises(
        ExecutionValidationError,
        match="dataset_version_id",
    ):
        validator.validate(execution, policy)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("content_hash", None),
        ("content_hash", ""),
        ("acquisition_sha256", None),
        ("acquisition_sha256", ""),
    ],
)
def test_rejects_missing_hash(
    validator,
    execution,
    policy,
    field,
    value,
):
    execution[field] = value

    with pytest.raises(ExecutionValidationError):
        validator.validate(execution, policy)


def test_rejects_hash_mismatch(
    validator,
    execution,
    policy,
):
    execution["acquisition_sha256"] = "different_hash"

    with pytest.raises(ExecutionValidationError, match="content_hash"):
        validator.validate(execution, policy)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("scope_code", None),
        ("scope_code", ""),
        ("country_code", None),
        ("country_code", ""),
    ],
)
def test_rejects_missing_scope_or_country(
    validator,
    execution,
    policy,
    field,
    value,
):
    execution[field] = value

    with pytest.raises(ExecutionValidationError):
        validator.validate(execution, policy)


def test_rejects_scope_code_missing_from_acquisition(
    validator,
    execution,
    policy,
):
    execution["acquisition_scope_codes"] = ["75", "13"]

    with pytest.raises(
        ExecutionValidationError,
        match="acquisition_scope_codes",
    ):
        validator.validate(execution, policy)


def test_rejects_scope_code_not_allowed_by_policy(
    validator,
    execution,
):
    execution["scope_code"] = "75"
    execution["acquisition_scope_codes"] = ["75"]

    policy = SourceDiscoveryPolicy(
        source_name="cadastre_etalab",
        expected_scope_type="department",
        required_layers=("parcelles",),
        allowed_scope_codes=("34",),
    )

    with pytest.raises(ExecutionValidationError, match="not allowed"):
        validator.validate(execution, policy)


@pytest.mark.parametrize(
    "field",
    [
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
    ],
)
def test_rejects_missing_required_field(
    validator,
    execution,
    policy,
    field,
):
    del execution[field]

    with pytest.raises(
        ExecutionValidationError,
        match="missing required fields",
    ):
        validator.validate(execution, policy)


def test_rejects_non_mapping_execution(
    validator,
    policy,
):
    with pytest.raises(TypeError, match="Mapping"):
        validator.validate([], policy)


def test_rejects_invalid_policy_type(
    validator,
    execution,
):
    with pytest.raises(TypeError, match="SourceDiscoveryPolicy"):
        validator.validate(execution, {})
