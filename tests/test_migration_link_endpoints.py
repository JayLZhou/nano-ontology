import copy

import pytest

from nano_onto import Engine, Ontology, Store
from nano_onto.migrate import migrate


@pytest.mark.parametrize("end,key", [("from", "a"), ("to", "b")])
@pytest.mark.parametrize("target_exists", [False, True])
def test_changed_link_endpoints_keep_referential_integrity(end, key, target_exists):
    raw = {
        "name": "links", "version": "1",
        "object_types": {name: {"properties": {"id": "string"}} for name in ("A", "B", "C")},
        "link_types": {"related": {"from": "A", "to": "B"}},
    }
    store = Store()
    try:
        engine = Engine(Ontology.from_dict(raw), store)
        engine.load_seed({
            "objects": {"A": [{"id": "a"}], "B": [{"id": "b"}],
                        "C": [{"id": key if target_exists else "other"}]},
            "links": [{"type": "related", "from": "a", "to": "b"}],
        })
        changed = copy.deepcopy(raw)
        changed["version"] = "2"
        changed["link_types"]["related"][end] = "C"
        result = migrate(store, Ontology.from_dict(changed))
        assert result.applied is target_exists
        if target_exists:
            assert result.problems == []
            assert store.get_meta("ontology")["version"] == "2"
        else:
            assert any("related" in problem and key in problem and "C" in problem
                       for problem in result.problems)
            assert store.get_meta("ontology")["version"] == "1"
        assert store.links_from("related", "a") == ["b"]
    finally:
        store.close()
