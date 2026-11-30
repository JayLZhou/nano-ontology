import pytest

from conftest import make_engine, submit
from nano_onto.schema import coerce


@pytest.mark.parametrize("amount", ["1.0000000000000001", "-1.0000000000000001", "1e-9999"])
def test_fractional_strings_cannot_round_into_integer_action_parameters(amount):
    def mutate(raw):
        raw["action_types"]["submit_purchase_order"]["parameters"]["amount"]["type"] = "integer"

    engine = make_engine(mutate)
    result = submit(engine, amount)
    assert result.status == "invalid"
    assert engine.store.count("PurchaseOrder") == 2


@pytest.mark.parametrize("value, expected", [("3", 3), ("3.0", 3), ("3e2", 300), ("-3.0", -3), ("0.0", 0)])
def test_exact_integral_strings_keep_working(value, expected):
    assert coerce("integer", value) == expected
