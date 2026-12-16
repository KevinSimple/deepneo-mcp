import pytest

from deepneo_mcp.affinity import BA_BINDER_THRESHOLD, affinity_class, ba_to_ic50_nm


def test_ic50_bounds():
    assert ba_to_ic50_nm(1.0) == pytest.approx(1.0)
    assert ba_to_ic50_nm(0.0) == pytest.approx(50000.0)


def test_binder_threshold_is_500nm():
    # The binder threshold BA score should map back to ~500 nM.
    assert abs(ba_to_ic50_nm(BA_BINDER_THRESHOLD) - 500.0) < 1.0


def test_affinity_classes():
    assert affinity_class(10) == "strong binder"
    assert affinity_class(300) == "weak/intermediate binder"
    assert affinity_class(5000) == "non-binder"


def test_monotonic():
    # Higher BA score => tighter (smaller) IC50.
    assert ba_to_ic50_nm(0.8) < ba_to_ic50_nm(0.4)
