import pytest
from ..contracts import MAX_INPUT, StartInput, parse_input


@pytest.mark.parametrize("a,b", [("252", "105"), ("  1", "1  "), ("0007", "35"), (str(MAX_INPUT), "1")])
def test_valid_input(a, b):
    assert parse_input(a, b) == StartInput(int(a), int(b))


@pytest.mark.parametrize("a,b", [("", "1"), ("1", ""), ("0", "1"), ("1", "0"), ("-1", "2"), ("2.5", "1"), ("abc", "1"), ("1000000000", "1"), ("1e2", "1")])
def test_invalid_input(a, b):
    with pytest.raises(ValueError):
        parse_input(a, b)


@pytest.mark.parametrize("a,b", [(True, 1), (1.5, 2), (1, -3), (MAX_INPUT+1, 1)])
def test_invalid_dto(a, b):
    with pytest.raises(ValueError):
        StartInput(a, b)
