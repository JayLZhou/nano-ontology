from test_migrate import evolved

from nano_onto.migrate import migrate


def test_property_rename_refuses_a_source_that_is_still_declared(engine):
    def change(data):
        data["object_types"]["Supplier"]["properties"]["tier"] = {
            "type": "string", "renamed_from": "rating"
        }

    before = engine.store.get("Supplier", "S-001")
    result = migrate(engine.store, evolved(change))
    assert not result.applied
    assert any("rating" in problem and "still exists" in problem for problem in result.problems)
    assert len(result.problems) == len(set(result.problems)) == 1  # once, not once per stored supplier
    assert engine.store.get("Supplier", "S-001") == before
    assert engine.store.get_meta("ontology")["version"] == "0.1.0"
