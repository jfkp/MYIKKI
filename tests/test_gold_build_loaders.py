
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts.gold.build.loaders import (
    GoldLoaderError,
    InsertSelectLoader,
)
from scripts.gold.build.models import (
    GoldObjectLoadRequest,
    GoldObjectLoadResult,
)
from scripts.gold.models import GoldObjectConfig


@pytest.fixture
def object_config():
    return GoldObjectConfig(
        name="parcelle",
        loader_type="insert_select",
        target={
            "schema": "gold",
            "table": "parcelle",
        },
    )


@pytest.fixture
def load_request(object_config):
    import uuid

    return GoldObjectLoadRequest(
        object_config=object_config,
        source=SimpleNamespace(
            silver_schema="silver",
            silver_table="cad_parcelle",
            columns={},
        ),
        snapshot_id=uuid.uuid4(),
        execution_id=uuid.uuid4(),
        cursor=object()
    )


def test_loader_returns_normalized_result(
    monkeypatch,
    load_request,
):
    from scripts.gold.build import loaders

    plan = SimpleNamespace(
        object_name="parcelle",
        operation="INSERT",
        target_schema="gold",
        target_table="parcelle",
        columns=("id", "snapshot_id"),
        statement=Mock(),
        parameters=(),
    )

    execution = SimpleNamespace(
        affected_rows=125,
        execution_seconds=0.42,
    )

    monkeypatch.setattr(
        loaders,
        "build_insert_select",
        Mock(return_value=plan),
    )

    executor = Mock()
    executor.execute.return_value = execution

    monkeypatch.setattr(
        loaders,
        "DMLExecutor",
        Mock(return_value=executor),
    )

    provider = Mock()
    loader = InsertSelectLoader(provider)

    result = loader.load(load_request)

    assert isinstance(result, GoldObjectLoadResult)
    assert result.object_name == "parcelle"
    assert result.target_schema == "gold"
    assert result.target_table == "parcelle"
    assert result.records_written == 125
    assert result.records_rejected == 0
    assert result.records_repaired == 0
    assert result.execution_seconds == 0.42

    executor.execute.assert_called_once_with(
         plan,
         cursor=load_request.cursor,
    )


def test_loader_rejects_unknown_row_count(
    monkeypatch,
    load_request,
):
    from scripts.gold.build import loaders

    plan = SimpleNamespace(
        object_name="parcelle",
        operation="INSERT",
        target_schema="gold",
        target_table="parcelle",
        columns=("id",),
        statement=Mock(),
        parameters=(),
    )

    monkeypatch.setattr(
        loaders,
        "build_insert_select",
        Mock(return_value=plan),
    )

    executor = Mock()
    executor.execute.return_value = SimpleNamespace(
        affected_rows=None,
        execution_seconds=0.1,
    )

    monkeypatch.setattr(
        loaders,
        "DMLExecutor",
        Mock(return_value=executor),
    )

    loader = InsertSelectLoader(Mock())

    with pytest.raises(
        GoldLoaderError,
        match="Cannot determine",
    ):
        loader.load(load_request)


def test_loader_wraps_execution_error(
    monkeypatch,
    load_request,
):
    from scripts.gold.build import loaders

    plan = SimpleNamespace(
        object_name="parcelle",
        operation="INSERT",
        target_schema="gold",
        target_table="parcelle",
        columns=("id",),
        statement=Mock(),
        parameters=(),
    )

    monkeypatch.setattr(
        loaders,
        "build_insert_select",
        Mock(return_value=plan),
    )

    executor = Mock()
    executor.execute.side_effect = RuntimeError("SQL failure")

    monkeypatch.setattr(
        loaders,
        "DMLExecutor",
        Mock(return_value=executor),
    )

    loader = InsertSelectLoader(Mock())

    with pytest.raises(
        GoldLoaderError,
        match="Failed to load",
    ):
        loader.load(load_request)


def test_loader_requires_callable_provider():
    with pytest.raises(TypeError):
        InsertSelectLoader(None)


def test_loader_requires_valid_request():
    loader = InsertSelectLoader(Mock())

    with pytest.raises(TypeError):
        loader.load(None)
