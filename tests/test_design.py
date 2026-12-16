from deepneo_mcp import design


def test_tile_counts():
    seq = "SIINFEKLMNPQ"  # length 12
    tiled = design.tile_peptides(seq, lengths=(8, 9))
    # 8mers: 12-8+1 = 5 ; 9mers: 12-9+1 = 4 ; all distinct here -> 9 peptides
    assert len(tiled) == 9
    assert "SIINFEKL" in tiled
    assert tiled["SIINFEKL"] == [1]


def test_tile_records_repeat_positions():
    tiled = design.tile_peptides("AAAAAAAA", lengths=(8,))
    assert tiled == {"AAAAAAAA": [1]}
    tiled2 = design.tile_peptides("AAAAAAAAA", lengths=(8,))  # 9 A's -> one 8mer, 2 starts
    assert tiled2["AAAAAAAA"] == [1, 2]


def test_clean_sequence_strips_whitespace():
    assert design.clean_sequence("SIIN\nFEKL ") == "SIINFEKL"


def test_validate_sequence():
    assert design.validate_sequence("SIINFEKL", (8, 9)) is None
    assert "non-standard" in design.validate_sequence("SIINFEKLZ", (8,))
    assert "shorter" in design.validate_sequence("SIIN", (8,))
    assert "empty" in design.validate_sequence("   ", (8,))


def test_normalise_lengths():
    assert design.normalise_lengths(None) == (8, 9, 10, 11)
    assert design.normalise_lengths([9, 9, 11, 99, 3]) == (9, 11)  # out-of-range dropped
    assert design.normalise_lengths([]) == (8, 9, 10, 11)
