import pytest

from deepneo_mcp import benchmarks
from deepneo_mcp.live import normalise_allele, validate_peptide


def test_load_multiway_mono():
    d = benchmarks.load_multiway("mono_el_v2")
    assert d["benchmark"] == "mono_el_v2_strictdisjoint"
    assert "deepneo_v42_EL" in d["models"]
    assert d["n_alleles"] == 13


def test_summary_contains_deepneo_and_paired():
    s = benchmarks.format_summary("mono_el_v2")
    assert "DeepNeo-CL v4.2" in s
    assert "DeLong p" in s
    assert "NetMHCpan-4.2c" in s


def test_per_allele_filter():
    s = benchmarks.format_per_allele("mono_el_v2", allele="A*02:01")
    assert "HLA-A*02:01" in s
    # A missing allele yields a clear message, not a crash.
    assert "No allele matching" in benchmarks.format_per_allele("mono_el_v2", "Z*99:99")


def test_unknown_benchmark_raises():
    with pytest.raises(KeyError):
        benchmarks.load_multiway("nope")


def test_model_card_present():
    assert "DeepNeo-CL v4.2" in benchmarks.model_card_text()


def test_allele_normalisation():
    assert normalise_allele("a0201") == "HLA-A*02:01"
    assert normalise_allele("A*02:01") == "HLA-A*02:01"
    assert normalise_allele("HLA-B*57:01") == "HLA-B*57:01"


def test_peptide_validation():
    assert validate_peptide("SIINFEKL") is None
    assert "8-14" in validate_peptide("SHORT")
    assert "non-standard" in validate_peptide("SIINFEKLZ")
