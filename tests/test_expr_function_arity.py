import pytest

from conftest import raw_schema
from nano_onto import Ontology, SchemaError, expr
from nano_onto.expr import ExprError


@pytest.mark.parametrize("source", ["today(1)", "len()", "len([], [])", "lower()", "upper('x', 'y')", "abs()", "min()", "max()"])
def test_invalid_function_arity_is_rejected_when_loading_rules(source):
    raw = raw_schema()
    raw["action_types"]["submit_purchase_order"]["rules"][0]["when"] = source

    with pytest.raises(SchemaError, match="argument"):
        Ontology.from_dict(raw)


@pytest.mark.parametrize("source", ["today()", "len([])", "lower('X')", "upper('x')", "abs(-1)", "min([1, 2])", "max(1, 2)"])
def test_supported_function_calls_still_validate(source):
    expr.validate(source)


def test_invalid_arity_is_an_expression_validation_error():
    with pytest.raises(ExprError, match="argument"):
        expr.validate("len([], [])")
