import json

import pytest

from conftest import ALICE, BOB, CAROL, PROCUREMENT, make_engine
from nano_onto import Actor, ActionError
from nano_onto.cli import main
from nano_onto.mcp_server import MCPServer


@pytest.mark.parametrize("condition, expected", [
    ({"gt": "8600"}, ["PO-0002"]),
    ({"gte": 8600, "lt": 23800}, ["PO-0001"]),
    ({"lte": "8600"}, ["PO-0001"]),
    ({"ne": 8600}, ["PO-0002"]),
    ({"eq": "8600"}, ["PO-0001"]),
    ({"in": ["8600", 23800]}, ["PO-0001", "PO-0002"]),
    ({"in": []}, []),
])
def test_typed_numeric_operators(engine, condition, expected):
    assert [r["po_id"] for r in engine.query("PurchaseOrder", {"amount": condition})] == expected


def test_operator_filters_keep_exact_values_and_permissions(engine):
    assert [r["po_id"] for r in engine.query("PurchaseOrder", {"amount": {"gt": 100}, "status": "paid"})] == ["PO-0001"]
    assert engine.query("PurchaseOrder", {"amount": {"gt": 10000}}, actor=ALICE) == []
    assert [r["po_id"] for r in engine.query("PurchaseOrder", {"amount": {"gt": 10000}}, actor=BOB)] == ["PO-0002"]
    for condition in ({"ne": None}, {"gt": ""}, {"in": ["x"]}):
        with pytest.raises(ActionError, match="may not filter"):
            engine.query("Supplier", {"bank_account": condition}, actor=ALICE)
    assert len(engine.query("Supplier", {"bank_account": {"ne": None}}, actor=CAROL)) == 3


def test_limit_is_applied_after_operator_filter_and_visibility(engine):
    assert [r["po_id"] for r in engine.query("PurchaseOrder", {"amount": {"gt": 10000}}, limit=1)] == ["PO-0002"]
    assert engine.query("PurchaseOrder", {"amount": {"gt": 10000}}, limit=1, actor=ALICE) == []


@pytest.mark.parametrize("condition, expected", [
    ({"eq": None}, ["S-001"]),
    ({"ne": None}, ["S-002", "S-003"]),
    ({"in": [None, "B"]}, ["S-001", "S-002"]),
    ({"lt": "C"}, ["S-002"]),
])
def test_null_and_string_filters(condition, expected):
    engine = make_engine()
    engine.store.update("Supplier", "S-001", {"rating": None})
    assert [r["supplier_id"] for r in engine.query("Supplier", {"rating": condition})] == expected


@pytest.mark.parametrize("where, message", [
    ([], "mapping"),
    ({"amount": {}}, "non-empty"),
    ({"amount": {"unknown": 3}}, "operator"),
    ({"amount": {"in": "8600"}}, "list"),
    ({"amount": {"gt": None}}, "null"),
    ({"amount": {"in": [[], 1]}}, "valid number"),
    ({"blacklisted": {"lt": True}}, "boolean"),
])
def test_invalid_filter_shapes_are_descriptive(engine, where, message):
    type_name = "Supplier" if "blacklisted" in where else "PurchaseOrder"
    with pytest.raises(ActionError, match=message):
        engine.query(type_name, where)


def test_boolean_membership_is_coerced(engine):
    assert [r["supplier_id"] for r in engine.query("Supplier", {"blacklisted": {"in": ["true"]}})] == ["S-003"]


def test_mcp_accepts_comparison_filters_and_refuses_hidden_filters(engine):
    server = MCPServer(engine, ALICE)
    payload, error = server.call_tool("onto_query", {"type": "PurchaseOrder", "where": {"amount": {"gte": "8600"}}})
    assert not error and [r["po_id"] for r in payload["objects"]] == ["PO-0001"] and payload["truncated"] is False
    payload, error = server.call_tool("onto_query", {"type": "Supplier", "where": {"bank_account": {"in": ["x"]}}})
    assert error and "may not filter" in payload["error"]


def test_cli_json_where_supports_operators_and_exact_overrides(tmp_path, capsys):
    common = ["--schema", str(PROCUREMENT / "ontology.yaml"), "--db", str(tmp_path / "p.db")]
    assert main(["init", *common, "--seed", str(PROCUREMENT / "seed.json")]) == 0
    capsys.readouterr()
    assert main(["query", "PurchaseOrder", *common, "--json", "--where-json", '{"amount":{"gt":10000}}']) == 0
    assert [r["po_id"] for r in json.loads(capsys.readouterr().out)["objects"]] == ["PO-0002"]
    assert main(["query", "PurchaseOrder", *common, "--json", "--where-json", '{"amount":{"gt":10000}}',
                 "--where", "amount=8600"]) == 0
    assert [r["po_id"] for r in json.loads(capsys.readouterr().out)["objects"]] == ["PO-0001"]


@pytest.mark.parametrize("value, message", [("[]", "object"), ("{", "valid JSON")])
def test_cli_where_json_rejects_invalid_shapes(tmp_path, value, message):
    with pytest.raises(SystemExit, match=message):
        main(["query", "Supplier", "--schema", str(PROCUREMENT / "ontology.yaml"),
              "--db", str(tmp_path / "p.db"), "--where-json", value])



def test_hidden_property_operator_is_rejected_before_scanning_rows(engine, monkeypatch):
    def forbidden_scan(*args, **kwargs):
        raise AssertionError("a hidden property filter must be refused before scanning")

    monkeypatch.setattr(engine.store, "query", forbidden_scan)
    with pytest.raises(ActionError, match="may not filter"):
        engine.query("Supplier", {"bank_account": {"gt": "0"}}, actor=ALICE)


def test_bad_stored_values_fail_descriptively_only_for_visible_rows(engine):
    engine.store.update("PurchaseOrder", "PO-0002", {"amount": "legacy invalid value"})
    assert [r["po_id"] for r in engine.query("PurchaseOrder", {"amount": {"gt": 100}}, actor=ALICE)] == ["PO-0001"]
    with pytest.raises(ActionError, match="stored value cannot be compared"):
        engine.query("PurchaseOrder", {"amount": {"gt": 100}}, actor=BOB)


def test_operator_filters_and_pagination_work_together(engine):
    """A page is cut after filtering, and `next` continues the filtered set (PRs #4 and #24 together)."""
    for amount in (12000, 13000, 14000, 15000):
        assert engine.execute("submit_purchase_order", {"title": "t", "amount": amount, "supplier": "S-001"},
                              BOB).status == "executed"  # bob holds the manager sign-off himself
    where = {"amount": {"gt": 10000}}
    seen, after = [], None
    while True:
        page = engine.query("PurchaseOrder", where, limit=2, actor=Actor("carol", "cfo"), after=after)
        seen += [r["amount"] for r in page]
        if not page.truncated:
            break
        after = page.next
    assert sorted(seen) == [12000, 13000, 14000, 15000, 23800] and len(seen) == len(set(seen))
    first = engine.query("PurchaseOrder", where, limit=2, actor=Actor("carol", "cfo"))
    assert len(first) == 2 and first.truncated and first.next == first[-1]["po_id"]
