import pytest

from conftest import CAROL, make_engine


@pytest.mark.parametrize("target", ["params['supplier']", 'params["supplier"]'])
def test_subscript_object_target_is_accepted_and_updates(target):
    def mutate(raw):
        raw["action_types"]["blacklist_supplier"]["effects"][0]["update"] = target

    engine = make_engine(mutate)
    result = engine.execute("blacklist_supplier", {"supplier": "S-001"}, CAROL)

    assert result.status == "executed"
    assert engine.view("Supplier", "S-001").props["blacklisted"] is True
