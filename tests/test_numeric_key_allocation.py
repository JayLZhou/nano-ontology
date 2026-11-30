from test_backends import postgres_url as postgres_url
from test_backends import url as url

from nano_onto import Actor, Engine, Ontology, Store


def test_generated_document_numeric_keys_skip_existing_rows(url):
    onto = Ontology.from_dict({
        "name": "numeric-documents", "version": "1",
        "object_types": {"Item": {"primary_key": "id", "properties": {"id": "integer", "name": "string"}}},
        "action_types": {"add": {"parameters": {"name": "string"},
                                  "effects": [{"create": "Item", "as": "item", "set": {"name": "params.name"}}]}},
    })
    store = Store(url)
    try:
        engine = Engine(onto, store)
        engine.load_seed({"objects": {"Item": [{"id": 1, "name": "seeded"}]}})
        result = engine.execute("add", {"name": "added"}, Actor("user", "user"))
        assert result.status == "executed"
        assert result.created == {"item": "2"}
        assert store.get("Item", "1") == {"id": 1, "name": "seeded"}
        assert store.get("Item", "2") == {"id": 2, "name": "added"}
    finally:
        store.close()
