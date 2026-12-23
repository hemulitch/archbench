from astropy import units as u


def test_repeated_physical_type_lookups_reuse_decomposition(monkeypatch):
    units_and_ids = [
        (u.def_unit("archbench_minute", 60 * u.s), (("s", 1),)),
        (u.def_unit("archbench_kilometer", 1000 * u.m), (("m", 1),)),
    ]
    unit_class = type(units_and_ids[0][0])
    original_decompose = unit_class.decompose
    calls = []

    def counted_decompose(unit, *args, **kwargs):
        calls.append(unit)
        return original_decompose(unit, *args, **kwargs)

    monkeypatch.setattr(unit_class, "decompose", counted_decompose)

    for unit, expected in units_and_ids:
        assert unit._get_physical_type_id() == expected
        assert unit._get_physical_type_id() == expected

    assert [id(unit) for unit in calls] == [id(unit) for unit, _ in units_and_ids]
