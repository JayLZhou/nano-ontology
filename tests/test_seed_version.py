import pytest

from conftest import make_engine, raw_schema
from nano_onto import Actor, Engine, Ontology, VersionError
from nano_onto.migrate import migrate
from nano_onto.webhooks import deliver


def test_seed_refuses_an_engine_whose_ontology_was_replaced():
    old = make_engine()
    updated = raw_schema()
    updated["version"] = "0.2.0"
    assert migrate(old.store, Ontology.from_dict(updated)).applied
    before = old.store.query("Supplier")

    with pytest.raises(VersionError):
        old.load_seed({"objects": {"Supplier": [{
            "supplier_id": "S-NEW", "name": "stale write", "blacklisted": False, "rating": "A",
        }]}})

    assert old.store.query("Supplier") == before


def test_seed_still_loads_under_the_current_ontology():
    engine = make_engine()
    assert engine.load_seed({"objects": {"Supplier": [{
        "supplier_id": "S-NEW", "name": "current write", "blacklisted": False, "rating": "A",
    }]}}) == {"Supplier": 1}
    assert engine.get("Supplier", "S-NEW")["properties"]["name"] == "current write"


def test_delivery_refuses_a_stale_webhook_configuration():
    def with_hook(data):
        data["webhooks"] = {"erp": {"url": "https://old.example/hook"}}
        data["action_types"]["submit_purchase_order"]["effects"].append(
            {"webhook": "erp", "payload": {"title": "params.title"}})

    old = make_engine(with_hook)
    old.execute("submit_purchase_order", {"title": "queued", "amount": 10, "supplier": "S-001"},
                Actor("alice", "employee"))
    queued = old.store.outbox()
    updated = raw_schema()
    with_hook(updated)
    updated["version"] = "0.2.0"
    updated["webhooks"]["erp"]["url"] = "https://new.example/hook"
    onto = Ontology.from_dict(updated)
    assert migrate(old.store, onto).applied
    sent = []

    with pytest.raises(VersionError):
        deliver(old, sender=lambda url, *_: sent.append(url) or 200)
    assert sent == []
    assert old.store.outbox() == queued

    assert deliver(Engine(onto, old.store), sender=lambda url, *_: sent.append(url) or 200)[0]["status"] == "delivered"
    assert sent == ["https://new.example/hook"]
