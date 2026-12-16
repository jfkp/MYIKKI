from scripts.common.scope import (
    expand_scope_to_department_units,
    resolve_acquisition_scope,
    resolve_department_codes,
)


def test_single_department_scope():
    scope_type, codes = resolve_acquisition_scope(
        {"type": "department", "codes": ["34"]}
    )
    assert scope_type == "department"
    assert codes == ["34"]
    assert expand_scope_to_department_units(codes) == [
        {"country_code": "FR", "scope_type": "department", "scope_code": "34"}
    ]


def test_multi_department_scope():
    scope_type, codes = resolve_acquisition_scope(
        {"type": "department", "codes": ["34", "30", "11"]}
    )
    assert scope_type == "department"
    assert codes == ["34", "30", "11"]
    assert [unit["scope_code"] for unit in expand_scope_to_department_units(codes)] == [
        "34", "30", "11"
    ]


def test_national_is_explicit_department_coverage():
    scope_type, codes = resolve_acquisition_scope(
        {"type": "national", "codes": ["01", "2A", "34", "976"]}
    )
    assert scope_type == "national"
    assert codes == ["01", "2A", "34", "976"]
    units = expand_scope_to_department_units(codes)
    assert all(unit["scope_type"] == "department" for unit in units)
    assert [unit["scope_code"] for unit in units] == codes


def test_requested_codes_can_only_restrict_contract():
    assert resolve_department_codes(["34", "30", "11"], ["30", "34"]) == ["30", "34"]


def test_requested_code_cannot_expand_contract():
    try:
        resolve_department_codes(["34"], ["30"])
    except ValueError as exc:
        assert "absents du contrat" in str(exc)
    else:
        raise AssertionError("Une extension du périmètre aurait dû être refusée.")


def test_national_requires_explicit_list():
    try:
        resolve_acquisition_scope({"type": "national"})
    except ValueError as exc:
        assert "liste explicite" in str(exc)
    else:
        raise AssertionError("Le national sans liste aurait dû être refusé.")
