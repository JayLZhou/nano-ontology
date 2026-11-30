import pytest

from nano_onto import Actor, Engine, Ontology


@pytest.mark.parametrize("second, expected", [("one", {"one": 2}), ("two", {"one": 1, "two": 1})])
def test_later_effects_observe_updates_through_equivalent_references(second, expected):
    engine = Engine(Ontology.from_dict({
        "name": "counters", "version": "1",
        "object_types": {"Counter": {"properties": {
            "id": {"type": "string", "required": True}, "value": {"type": "integer", "default": 0},
        }}},
        "action_types": {"increment": {
            "parameters": {
                "first": {"type": "object_ref", "object_type": "Counter"},
                "second": {"type": "object_ref", "object_type": "Counter"},
            },
            "effects": [
                {"update": "params.first", "set": {"value": "params.first.value + 1"}},
                {"update": "params.second", "set": {"value": "params.second.value + 1"}},
            ],
        }},
    }))
    engine.load_seed({"objects": {"Counter": [{"id": key} for key in expected]}})

    result = engine.execute("increment", {"first": "one", "second": second}, Actor("writer", "writer"))

    assert result.status == "executed"
    assert {key: engine.get("Counter", key)["properties"]["value"] for key in expected} == expected
