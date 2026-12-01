import pytest

from conftest import raw_schema
from nano_onto import Ontology, SchemaError


@pytest.mark.parametrize("location", ["property", "parameter"])
@pytest.mark.parametrize("value", ["false", 0, None, []])
def test_required_must_be_a_boolean(location, value):
    raw = raw_schema()
    spec = (
        raw["object_types"]["Supplier"]["properties"]["name"]
        if location == "property"
        else raw["action_types"]["submit_purchase_order"]["parameters"]["title"]
    )
    spec["required"] = value

    with pytest.raises(SchemaError, match="required.*boolean"):
        Ontology.from_dict(raw)


@pytest.mark.parametrize("required", [True, False])
def test_boolean_required_flags_keep_their_meaning(required):
    raw = raw_schema()
    raw["object_types"]["Supplier"]["properties"]["name"]["required"] = required
    raw["action_types"]["submit_purchase_order"]["parameters"]["title"]["required"] = required

    ontology = Ontology.from_dict(raw)
    assert ontology.object_types["Supplier"].properties["name"].required is required
    assert ontology.action_types["submit_purchase_order"].parameters["title"].required is required
