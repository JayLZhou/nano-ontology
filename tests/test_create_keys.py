import pytest

from nano_onto import Actor, Engine, Ontology


def integer_key_engine():
    return Engine(Ontology.from_dict({
        "name": "keys", "version": "1", "roles": {"writer": {}},
        "object_types": {"Item": {"primary_key": "id", "properties": {
            "id": {"type": "integer", "required": True},
            "label": {"type": "string", "required": True},
        }}},
        "action_types": {"create_zero": {"effects": [
            {"create": "Item", "set": {"id": 0, "label": "'new'"}},
        ]}, "create": {"parameters": {"id": {"type": "string"}}, "effects": [
            {"create": "Item", "set": {"id": "params.id", "label": "'new'"}},
        ]}},
    }))


def test_create_preserves_explicit_zero_primary_key():
    engine = integer_key_engine()
    result = engine.execute("create_zero", {}, Actor("writer", "writer"))
    assert result.status == "executed"
    assert engine.get("Item", "0")["properties"] == {"id": 0, "label": "new"}


@pytest.mark.parametrize("key", ["01", "1.0"])
def test_create_checks_uniqueness_after_key_coercion(key):
    engine = integer_key_engine()
    engine.load_seed({"objects": {"Item": [{"id": 1, "label": "original"}]}})
    result = engine.execute("create", {"id": key}, Actor("writer", "writer"))
    assert result.status == "invalid"
    assert engine.get("Item", "1")["properties"]["label"] == "original"
    assert engine.store.count("Item") == 1
