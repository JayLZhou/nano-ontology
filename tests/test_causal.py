"""The causal layer: mechanisms, consequence rules, shadow worlds, why, replay, plans and the graph."""

import json

import pytest

from conftest import ALICE, BOB, CAROL, PROCUREMENT, make_engine, raw_schema, submit
from nano_onto import ActionError, Actor, Engine, Ontology, SchemaError, Store
from nano_onto.causal import ShadowStore, dot, graph, mermaid, plan, replay, why
from nano_onto.cli import main
from nano_onto.mcp_server import MCPServer

MANAGER, BUYER = Actor("meg", "manager"), Actor("ben", "buyer")


def budget_ontology(**overrides) -> dict:
    """Departments with budgets; orders count against them; the budget is checked on the consequence."""
    data = {
        "name": "budget", "version": "1",
        "roles": {"buyer": {}, "manager": {}},
        "object_types": {
            "Department": {"primary_key": "id", "properties": {
                "id": {"type": "string", "required": True}, "budget": {"type": "number", "required": True},
                "frozen": {"type": "boolean", "default": False}}},
            "Order": {"primary_key": "id", "id_prefix": "O-", "properties": {
                "id": {"type": "string", "required": True}, "amount": {"type": "number", "required": True},
                "status": {"type": "string", "enum": ["open", "cancelled"], "default": "open"}}},
        },
        "link_types": {"department": {"from": "Order", "to": "Department"}},
        "causal": {"Department": {
            "committed": {"sum": "amount", "over": "department", "where": "obj.status == 'open'"},
            "open_orders": {"count": True, "over": "department", "where": "obj.status == 'open'"},
            "remaining": {"expr": "obj.budget - obj.committed", "label": "Remaining budget"},
        }},
        "action_types": {
            "order": {
                "allowed_roles": ["buyer", "manager"],
                "parameters": {"amount": "number", "department": "Department"},
                "rules": [
                    {"id": "frozen", "when": "params.department.frozen", "then": "deny", "message": "frozen"},
                    {"id": "over_budget", "when": "after.params.department.remaining < 0", "then": "deny",
                     "message": "this order would overspend the budget"},
                    {"id": "big_share", "when": "after.o.amount > after.params.department.budget * 0.5",
                     "then": {"require_approval": "manager"}, "message": "more than half the budget"},
                ],
                "effects": [{"create": "Order", "as": "o", "set": {"amount": "params.amount"}},
                            {"link": "department", "from": "o", "to": "params.department"}],
            },
            "cancel": {"allowed_roles": ["buyer", "manager"], "parameters": {"order": "Order"},
                       "effects": [{"update": "params.order", "set": {"status": "'cancelled'"}}]},
            "raise_budget": {"allowed_roles": ["manager"], "parameters": {"department": "Department"},
                             "effects": [{"update": "params.department", "set": {"budget": "params.department.budget + 10000"}}]},
            "unfreeze": {"allowed_roles": ["manager"], "parameters": {"department": "Department"},
                         "effects": [{"update": "params.department", "set": {"frozen": False}}]},
        },
    }
    data.update(overrides)
    return data


@pytest.fixture
def shop():
    engine = Engine(Ontology.from_dict(budget_ontology()), Store())
    engine.load_seed({"objects": {"Department": [{"id": "IT", "budget": 10000}, {"id": "HR", "budget": 5000, "frozen": True}],
                                  "Order": [{"id": "O-0001", "amount": 3000}]},
                      "links": [{"type": "department", "from": "O-0001", "to": "IT"}]})
    return engine


def order(engine, amount, department="IT", who=BUYER):
    return engine.execute("order", {"amount": amount, "department": department}, who)


# ------------------------------------------------------------------ mechanisms
def test_mechanisms_are_computed_from_the_graph_and_never_stale(shop):
    it = shop.get("Department", "IT")
    assert it["derived"] == {"committed": 3000, "open_orders": 1, "remaining": 7000}
    order(shop, 2000)
    assert shop.get("Department", "IT")["derived"]["remaining"] == 5000
    shop.execute("cancel", {"order": "O-0001"}, BUYER)
    assert shop.get("Department", "IT")["derived"] == {"committed": 2000, "open_orders": 1, "remaining": 8000}
    assert shop.get("Department", "HR")["derived"] == {"committed": 0, "open_orders": 0, "remaining": 5000}


def test_rules_can_read_mechanisms_now_and_after():
    data = budget_ontology()
    data["action_types"]["order"]["rules"].append(
        {"id": "busy", "when": "params.department.open_orders >= 2", "then": "warn", "message": "busy"})
    engine = Engine(Ontology.from_dict(data), Store())
    engine.load_seed({"objects": {"Department": [{"id": "IT", "budget": 100000}]}})
    assert order(engine, 1).messages == []
    assert order(engine, 1).messages == []
    assert order(engine, 1).messages == ["warning: busy"]  # two open orders existed before this one


@pytest.mark.parametrize("change, message", [
    (lambda c: c["Department"]["committed"].pop("over"), "needs 'over'"),
    (lambda c: c["Department"]["committed"].update(over="nope"), "'over' must name a link type"),
    (lambda c: c["Department"]["committed"].update(where="status == 'open'"), "unknown name 'status'"),
    (lambda c: c["Department"]["committed"].update(sum="colour"), "has no property or derived value 'colour'"),
    (lambda c: c["Department"]["committed"].update(sum="status"), "sum needs a number"),
    (lambda c: c["Department"].update(budget={"expr": "1"}), "not a property or link"),
    (lambda c: c["Department"].update(x={"sum": "amount", "expr": "1", "over": "department"}), "exactly one of"),
    (lambda c: c["Department"].update(x={"expr": "1", "over": "department"}), "belong to aggregates"),
    (lambda c: c.update(Nope={"x": {"expr": "1"}}), "unknown object type 'Nope'"),
    (lambda c: c["Department"].update(a={"expr": "obj.b"}, b={"expr": "obj.a + 1"}), "form a cycle"),
    (lambda c: c["Department"]["remaining"].update(readable_by=["ceo"]), "unknown role 'ceo'"),
])
def test_mechanism_mistakes_are_load_errors(change, message):
    data = budget_ontology()
    change(data["causal"])
    with pytest.raises(SchemaError, match=message):
        Ontology.from_dict(data)


def test_a_mechanism_over_hidden_rows_must_say_who_may_read_it():
    data = budget_ontology()
    data["object_types"]["Order"]["visible_when"] = "actor.role == 'manager'"
    with pytest.raises(SchemaError, match="committed summarises data some roles may not read"):
        Ontology.from_dict(data)
    for name in ("committed", "open_orders", "remaining"):  # remaining reads committed, so it leaks too
        data["causal"]["Department"][name]["readable_by"] = ["manager"]
    engine = Engine(Ontology.from_dict(data), Store())
    engine.load_seed({"objects": {"Department": [{"id": "IT", "budget": 10}]}})
    assert engine.get("Department", "IT", BUYER)["derived"] == {"committed": "***", "open_orders": "***", "remaining": "***"}
    assert engine.get("Department", "IT", MANAGER)["derived"]["remaining"] == 10


@pytest.mark.parametrize("when, message", [
    ("after.nope.amount > 1", "not a parameter or the alias"),
    ("after.params.department.colour", "has no property or link 'colour'"),
    ("after > 1", "use after.params"),
])
def test_consequence_paths_are_checked(when, message):
    data = budget_ontology()
    data["action_types"]["order"]["rules"].append({"id": "x", "when": when, "then": "deny"})
    with pytest.raises(SchemaError, match=message):
        Ontology.from_dict(data)


# ------------------------------------------------------------ consequence rules
def test_a_consequence_rule_denies_what_would_overspend(shop):
    fine = order(shop, 4000)
    assert fine.status == "executed" and fine.created == {"o": "O-0002"}
    over = order(shop, 3500)
    assert over.status == "denied" and over.messages == ["denied: this order would overspend the budget"]
    assert shop.store.count("Order") == 2  # the simulated order was never written
    assert shop.get("Department", "IT")["derived"]["remaining"] == 3000
    assert order(shop, 3000).created == {"o": "O-0003"}  # and it did not use up an id
    assert [r["outcome"] for r in shop.store.audit_log()] == ["executed", "denied", "executed"]


def test_a_consequence_can_require_approval_and_is_rechecked_when_approved(shop):
    held = order(shop, 6000)  # more than half of the 10,000 budget
    assert held.status == "pending_approval" and held.required_approvals == ["manager"]
    assert shop.store.count("Order") == 1
    order(shop, 1500)  # meanwhile the budget is used up further: 3000 + 1500 + 6000 > 10000
    final = shop.approve(held.request_id, MANAGER)
    assert final.status == "denied" and "overspend" in final.messages[0]
    assert shop.store.count("Order") == 2


def test_a_dry_run_reports_the_impact(shop):
    res = shop.explain("order", {"amount": 2500, "department": "IT"}, BUYER)
    assert res.status == "executed" and res.dry_run
    assert res.impact == [{"object": "Department:IT", "value": "committed", "before": 3000, "after": 5500},
                          {"object": "Department:IT", "value": "open_orders", "before": 1, "after": 2},
                          {"object": "Department:IT", "value": "remaining", "before": 7000, "after": 4500}]
    assert shop.store.count("Order") == 1
    cancel = shop.explain("cancel", {"order": "O-0001"}, BUYER)
    assert {i["value"]: i["after"] for i in cancel.impact} == {"committed": 0, "open_orders": 0, "remaining": 10000}


def test_effects_that_would_fail_make_the_request_invalid_up_front():
    data = budget_ontology()
    data["action_types"]["order"]["effects"][1]["to"] = "'NOPE'"
    engine = Engine(Ontology.from_dict(data), Store())
    engine.load_seed({"objects": {"Department": [{"id": "IT", "budget": 10}]}})
    res = order(engine, 1)
    assert res.status == "invalid" and "the effects would fail" in res.messages[0] and engine.pending() == []


def test_the_procurement_example_warns_about_supplier_exposure(engine):
    res = engine.explain("submit_purchase_order", {"title": "t", "amount": 60000, "supplier": "S-002"}, BOB)
    assert "warning: This order takes the supplier's open exposure above 75,000" in res.messages
    assert res.impact == [{"object": "Supplier:S-002", "value": "open_exposure", "before": 23800, "after": 83800}]
    hidden = engine.explain("submit_purchase_order", {"title": "t", "amount": 60000, "supplier": "S-002"}, ALICE)
    assert hidden.impact == [{"object": "Supplier:S-002", "value": "open_exposure", "before": "***", "after": "***"}]
    # alice's order waits for bob; when bob signs, the result is his, so he sees what alice could not
    held = engine.execute("submit_purchase_order", {"title": "t", "amount": 20000, "supplier": "S-002"}, ALICE)
    assert held.impact[0]["after"] == "***"
    signed = engine.approve(held.request_id, BOB)
    assert signed.status == "executed" and signed.impact[0]["after"] == 43800


# ------------------------------------------------------------------ shadow worlds
def test_a_shadow_world_changes_nothing_underneath(shop):
    world = shop.fork()
    assert world.execute("order", {"amount": 500, "department": "IT"}, BUYER).status == "executed"
    world.execute("cancel", {"order": "O-0001"}, BUYER)
    assert world.store.count("Order") == 2 and world.get("Department", "IT")["derived"]["committed"] == 500
    assert shop.store.count("Order") == 1 and shop.get("Department", "IT")["derived"]["committed"] == 3000
    assert len(shop.store.audit_log()) == 0 and len(world.store.audit_log()) == 2
    deeper = world.fork()  # worlds stack
    deeper.execute("cancel", {"order": "O-0002"}, BUYER)
    assert deeper.get("Department", "IT")["derived"]["committed"] == 0
    assert world.get("Department", "IT")["derived"]["committed"] == 500


def test_shadow_transactions_roll_back(shop):
    store = ShadowStore(shop.store, shop.onto)
    with pytest.raises(RuntimeError):
        with store.transaction():
            store.put("Order", "O-9", {"id": "O-9", "amount": 1, "status": "open"})
            store.add_link("department", "O-9", "IT")
            raise RuntimeError
    assert store.get("Order", "O-9") is None and store.links_to("department", "IT") == ["O-0001"]
    store.remove_link("department", "O-0001")
    assert store.links_to("department", "IT") == [] and shop.store.links_to("department", "IT") == ["O-0001"]
    store.add_link("department", "O-0001", "HR")
    assert store.links_from("department", "O-0001") == ["HR"]
    assert [r["id"] for r in store.query("Order", {"status": "open"}, None)] == ["O-0001"]


# ------------------------------------------------------------------------- why
def test_why_traces_every_change_to_its_action_rules_and_approvals(shop):
    held = order(shop, 6000)
    done = shop.approve(held.request_id, MANAGER)
    shop.execute("cancel", {"order": done.created["o"]}, BUYER)
    story = why(shop, "Order", done.created["o"], "status")
    assert story["value"] == "cancelled"
    created, cancelled = story["history"]
    assert created["event"] == "approve" and created["actor"] == "meg" and created["requested_by"]["id"] == "ben"
    assert created["approved_by"] == {"manager": "meg"} and {"rule": "big_share", "outcome": "approval by manager satisfied"} \
        in created["rules"]
    assert cancelled["action"] == "cancel" and cancelled["change"] == {"set": {"status": "cancelled"}, "was": {"status": "open"}}
    links = why(shop, "Order", done.created["o"], "department")
    assert links["value"] == ["IT"] and links["history"][0]["change"] == {"link": f"department: {done.created['o']} -> IT"}


def test_why_explains_a_mechanism_with_its_inputs(shop):
    order(shop, 2000)
    story = why(shop, "Department", "IT", "remaining")
    assert story["value"] == 5000 and story["mechanism"]["equation"] == "obj.budget - obj.committed"
    committed = why(shop, "Department", "IT", "committed")
    assert committed["mechanism"]["equation"] == "sum(amount) over Order --department--> Department where obj.status == 'open'"
    assert committed["mechanism"]["inputs"] == [{"object": "Order:O-0001", "amount": 3000},
                                                {"object": "Order:O-0002", "amount": 2000}]


def test_why_respects_read_permissions(engine):
    submit(engine, 100)
    with pytest.raises(ActionError, match="not found"):
        why(engine, "PurchaseOrder", "PO-0002", None, ALICE)  # dave's order is hidden from alice
    with pytest.raises(ActionError, match="may not read Supplier.bank_account"):
        why(engine, "Supplier", "S-001", "bank_account", ALICE)
    with pytest.raises(ActionError, match="may not read Supplier.open_exposure"):
        why(engine, "Supplier", "S-001", "open_exposure", ALICE)
    exposure = why(engine, "Supplier", "S-001", "open_exposure", BOB)
    assert exposure["value"] == 100 and len(exposure["mechanism"]["inputs"]) == 1
    hidden = why(engine, "Supplier", "S-002", "open_exposure", CAROL)
    assert hidden["mechanism"]["inputs"] == [{"object": "PurchaseOrder:PO-0002", "amount": 23800}]


# ---------------------------------------------------------------------- replay
def history(engine):
    engine.execute("submit_purchase_order", {"title": "Printers", "amount": 7000, "supplier": "S-001"}, ALICE)
    held = engine.execute("submit_purchase_order", {"title": "Servers", "amount": 60000, "supplier": "S-002"}, ALICE)
    engine.approve(held.request_id, BOB)
    done = engine.approve(held.request_id, CAROL)
    engine.execute("cancel_purchase_order", {"po": done.created["po"]}, ALICE)
    return done.created["po"]


def test_replaying_under_the_same_ontology_changes_nothing(engine):
    history(engine)
    report = replay(engine)
    assert report["differences"] == 0 and report["state"] == []
    assert [e["happened"] for e in report["events"]] == ["executed", "pending_approval", "recorded", "executed", "executed"]


def test_replay_under_a_lower_threshold(engine):
    history(engine)
    before = (engine.store.count("PurchaseOrder"), len(engine.store.audit_rows()))
    data = raw_schema()
    data["version"] = "0.2.0"
    data["action_types"]["submit_purchase_order"]["rules"][2]["when"] = "params.amount > 5000"
    report = replay(engine, Ontology.from_dict(data))
    assert report["differences"] == 1
    first = report["events"][0]
    assert (first["happened"], first["would_happen"]) == ("executed", "pending_approval")
    assert report["state"] == [{"object": "PurchaseOrder:PO-0003", "difference": "exists only in what happened"}]
    assert (engine.store.count("PurchaseOrder"), len(engine.store.audit_rows())) == before  # nothing written


def test_replay_without_an_approval_follows_the_consequences(engine):
    po = history(engine)
    carol = next(e["seq"] for e in replay(engine)["events"] if e["actor"] == "carol")
    report = replay(engine, without={carol})
    outcomes = {e["seq"]: e["would_happen"] for e in report["events"]}
    assert outcomes[carol] == "removed"
    last = report["events"][-1]
    assert last["action"] == "cancel_purchase_order" and last["would_happen"] == "invalid"
    assert "never created" in last["messages"][0]
    assert {"object": f"PurchaseOrder:{po}", "difference": "exists only in what happened"} in report["state"]


def test_replay_maps_ids_that_differ_between_worlds(engine):
    engine.execute("submit_purchase_order", {"title": "a", "amount": 100, "supplier": "S-003"}, ALICE)  # denied
    first = engine.execute("submit_purchase_order", {"title": "b", "amount": 100, "supplier": "S-001"}, ALICE)
    engine.execute("cancel_purchase_order", {"po": first.created["po"]}, ALICE)
    data = raw_schema()
    data["version"] = "0.2.0"
    data["action_types"]["submit_purchase_order"]["rules"].pop(0)  # what if blacklisted suppliers were allowed?
    report = replay(engine, Ontology.from_dict(data))
    assert [(e["happened"], e["would_happen"]) for e in report["events"]] == [
        ("denied", "executed"), ("executed", "executed"), ("executed", "executed")]
    # in the counterfactual the first order took PO-0003, so "b" became PO-0004 -- and was still the one cancelled
    assert {"object": "PurchaseOrder:PO-0004", "difference": "exists only in the counterfactual"} not in report["state"]
    assert any(s["object"] == "PurchaseOrder:PO-0003" for s in report["state"])


def test_replay_refuses_what_it_cannot_reconstruct(engine):
    submit(engine, 100)
    engine.load_seed({"objects": {"Supplier": [{"supplier_id": "S-009", "name": "late", "rating": "A"}]}})
    submit(engine, 100)
    with pytest.raises(ActionError, match="seed data was loaded inside the window"):
        replay(engine)
    assert replay(engine, since=1)["differences"] == 0


def test_replay_says_when_its_window_crosses_a_migration(engine):
    from nano_onto.migrate import migrate

    submit(engine, 7000)  # executed under the 10,000 threshold
    data = raw_schema()
    data["version"] = "0.2.0"
    data["action_types"]["submit_purchase_order"]["rules"][2]["when"] = "params.amount > 5000"
    newer = Ontology.from_dict(data)
    migrate(engine.store, newer, actor="carol")
    engine = Engine(newer, engine.store)
    submit(engine, 100)
    assert replay(engine)["crosses"] == [] and replay(engine)["window"]["rows"] == 1  # default: after the migration
    report = replay(engine, since=0)
    assert report["crosses"] == [2]
    # the 7,000 order ran under 0.1.0; replayed under 0.2.0 it would have waited -- the schema change, not an intervention
    assert [(e["happened"], e["would_happen"]) for e in report["events"]][0] == ("executed", "pending_approval")


# ----------------------------------------------------------------------- plans
def test_a_plan_finds_the_permitted_path(engine):
    result = plan(engine, "submit_purchase_order", {"title": "Chips", "amount": 4800, "supplier": "S-003"}, ALICE)
    assert result["status"] == "possible" and result["goal"]["now"] == "denied"
    (step,) = result["steps"]
    assert (step["action"], step["params"], step["role"], step["by"]) == \
        ("reinstate_supplier", {"supplier": "S-003"}, "cfo", "someone with role cfo")
    assert "Supplier.blacklisted" in step["because"] and "no_blacklisted_supplier" in step["because"]
    assert engine.store.get("Supplier", "S-003")["blacklisted"] is True  # planning changed nothing
    assert engine.store.count("PurchaseOrder") == 2 and engine.store.audit_log() == []


def test_a_plan_can_take_several_steps_and_approvals(shop):
    result = plan(shop, "order", {"amount": 5000, "department": "HR"}, BUYER)  # HR is frozen with 5,000 budget
    assert result["status"] == "possible"
    assert [s["action"] for s in result["steps"]] == ["unfreeze"]
    assert result["finally"]["approvals"] == ["manager"]  # 5,000 is more than half of HR's budget
    tight = plan(shop, "order", {"amount": 9000, "department": "IT"}, BUYER)  # 3,000 already committed
    assert tight["status"] == "possible"
    assert [s["action"] for s in tight["steps"]] in (["raise_budget"], ["cancel"])


def test_a_blocked_plan_says_what_blocks_it(engine):
    result = plan(engine, "cancel_purchase_order", {"po": "PO-0002"}, BOB)  # dave's order
    assert result["status"] == "blocked" and result["others_could"] == [
        {"role": "cfo", "outcome": "executed", "approvals": []}]
    assert {"variable": "PurchaseOrder:PO-0002.requester", "changeable_by": "no other action changes it"} \
        in result["blockers"]
    role = plan(engine, "blacklist_supplier", {"supplier": "S-001"}, ALICE)
    assert role["status"] == "blocked" and role["blockers"][0] == {"variable": "who is asking", "changeable_by": ["cfo"]}
    hidden = plan(engine, "cancel_purchase_order", {"po": "PO-0002"}, ALICE)
    assert hidden["status"] == "invalid"


def test_plans_never_invent_values(shop):
    data = budget_ontology()
    data["action_types"]["raise_budget"] = {"allowed_roles": ["manager"], "parameters": {
        "department": "Department", "by": "number"},
        "effects": [{"update": "params.department", "set": {"budget": "params.department.budget + params.by"}}]}
    engine = Engine(Ontology.from_dict(data), Store())
    engine.load_seed({"objects": {"Department": [{"id": "IT", "budget": 100}]}})
    result = plan(engine, "order", {"amount": 500, "department": "IT"}, BUYER)
    assert result["status"] == "blocked"  # raising the budget needs an amount nobody gave
    assert {"variable": "Department:IT.remaining", "changeable_by": ["raise_budget"]} in result["blockers"]


# ----------------------------------------------------------------------- graph
def test_the_causal_graph(shop):
    order(shop, 100)
    shop.execute("cancel", {"order": "O-0001"}, BUYER)
    g = graph(shop)
    edges = {(e["from"], e["to"], e["kind"]) for e in g["edges"]}
    assert ("action:order", "Order.amount", "sets") in edges
    assert ("action:order", "link:department", "sets") in edges
    assert ("Order.amount", "Department.committed", "feeds") in edges
    assert ("link:department", "Department.committed", "feeds") in edges
    assert ("Department.committed", "Department.remaining", "feeds") in edges
    assert ("Department.remaining", "rule:order.over_budget", "read by") in edges
    assert ("rule:order.over_budget", "action:order", "gates") in edges
    consequence = [e for e in g["edges"] if e["to"] == "rule:order.over_budget" and e["kind"] == "read by"]
    assert consequence[0]["consequence"] is True
    observed = {(e["from"], e["to"]): e["observed"] for e in g["edges"] if e["kind"] == "sets"}
    assert observed[("action:order", "Order.amount")] == 1 and observed[("action:cancel", "Order.status")] == 1
    assert observed[("action:raise_budget", "Department.budget")] == 0
    assert g["never_executed"] == ["raise_budget", "unfreeze"]
    text = mermaid(g)
    assert text.startswith("flowchart LR") and "Remaining budget" in text and "|1x|" in text
    assert dot(g).startswith("digraph causal {")


def test_the_graph_notices_changes_made_outside_nano_onto(shop):
    order(shop, 100)
    shop.store.update("Order", "O-0002", {"amount": 999})  # someone edits the table directly
    assert graph(shop)["drift"] == [{"object": "Order:O-0002", "value": "amount", "last_written": 100, "now": 999}]


# ------------------------------------------------------------------- surfaces
def test_cli_causal_commands(tmp_path, capsys):
    schema = tmp_path / "budget.yaml"
    import yaml

    schema.write_text(yaml.safe_dump(budget_ontology()), encoding="utf-8")
    seed = tmp_path / "seed.json"
    seed.write_text(json.dumps({"objects": {"Department": [{"id": "IT", "budget": 10000}]}}), encoding="utf-8")
    common = ["--schema", str(schema), "--db", str(tmp_path / "b.db")]
    buyer = ["--actor", "ben", "--role", "buyer"]
    assert main(["init", *common, "--seed", str(seed)]) == 0
    capsys.readouterr()
    assert main(["explain", "order", *common, *buyer, "-p", "amount=2000", "-p", "department=IT"]) == 0
    assert "impact: Department:IT.remaining 10000 -> 8000" in capsys.readouterr().out
    assert main(["run", "order", *common, *buyer, "-p", "amount=12000", "-p", "department=IT"]) == 2
    assert "overspend" in capsys.readouterr().out
    assert main(["plan", "order", *common, *buyer, "-p", "amount=12000", "-p", "department=IT"]) == 0
    out = capsys.readouterr().out
    assert "someone with role manager: raise_budget department=IT" in out and "you: order" in out
    assert main(["run", "order", *common, *buyer, "-p", "amount=2000", "-p", "department=IT"]) == 0
    capsys.readouterr()
    assert main(["why", "Department", "IT", "committed", *common, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["value"] == 2000
    other = tmp_path / "strict.yaml"
    strict = budget_ontology()
    strict["action_types"]["order"]["rules"][1]["when"] = "after.params.department.remaining < 9000"
    other.write_text(yaml.safe_dump(strict), encoding="utf-8")
    assert main(["replay", *common, "--with", str(other)]) == 0
    out = capsys.readouterr().out
    assert "1 of 2 event(s) would have gone differently" in out and "executed          -> denied" in out
    assert main(["causal", *common, "--format", "mermaid"]) == 0
    assert capsys.readouterr().out.startswith("flowchart LR")
    assert main(["causal", *common]) == 0
    assert "Order.amount -> Department.committed" in capsys.readouterr().out


def test_mcp_plan_and_why_tools(engine):
    server = MCPServer(engine, ALICE)
    names = {t["name"] for t in server.list_tools()}
    assert {"onto_plan", "onto_why"} <= names
    result, error = server.call_tool("onto_plan", {"action": "submit_purchase_order",
                                                    "params": {"title": "x", "amount": 10, "supplier": "S-003"}})
    assert not error and result["steps"][0]["action"] == "reinstate_supplier"
    story, error = server.call_tool("onto_why", {"type": "Supplier", "id": "S-001", "member": "bank_account"})
    assert error and "may not read" in story["error"]
    explained, _ = MCPServer(engine, BOB).call_tool("onto_explain", {"action": "submit_purchase_order", "params": {
        "title": "x", "amount": 60000, "supplier": "S-002"}})
    assert explained["impact"][0]["after"] == 83800


def test_mechanisms_on_mapped_tables(tmp_path):
    import sqlite3

    from nano_onto import open_store

    path = str(tmp_path / "erp.db")
    db = sqlite3.connect(path)
    db.executescript("""CREATE TABLE departments (id TEXT PRIMARY KEY, budget REAL, frozen INTEGER);
                        CREATE TABLE orders (id TEXT PRIMARY KEY, amount REAL, status TEXT, dept TEXT);
                        INSERT INTO departments VALUES ('IT', 10000, 0);
                        INSERT INTO orders VALUES ('O-0001', 3000, 'open', 'IT');""")
    db.commit()
    db.close()
    data = budget_ontology()
    data["object_types"]["Department"]["source"] = {"table": "departments"}
    data["object_types"]["Order"]["source"] = {"table": "orders"}
    data["link_types"]["department"]["source"] = {"column": "dept"}
    onto = Ontology.from_dict(data)
    engine = Engine(onto, open_store(path, onto))
    assert engine.get("Department", "IT")["derived"]["remaining"] == 7000
    assert order(engine, 8000).status == "denied"
    assert sqlite3.connect(path).execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 1
    assert order(engine, 2000).status == "executed"
    assert engine.get("Department", "IT")["derived"]["remaining"] == 5000


def test_the_example_still_loads_and_its_seed_is_unaffected():
    onto = Ontology.load(PROCUREMENT / "ontology.yaml")
    assert [d.name for d in onto.derived] == ["open_exposure"]
    assert make_engine().get("Supplier", "S-002")["derived"]["open_exposure"] == 23800


from test_backends import postgres_url as postgres_url  # noqa: E402,F401
from test_backends import url as url  # noqa: E402,F401


def test_the_causal_layer_on_every_backend(url):  # noqa: F811
    engine = make_engine(store=Store(url))
    po = history(engine)
    assert replay(engine)["differences"] == 0
    assert plan(engine, "submit_purchase_order", {"title": "x", "amount": 10, "supplier": "S-003"}, ALICE)["steps"][0][
        "action"] == "reinstate_supplier"
    assert engine.explain("submit_purchase_order", {"title": "x", "amount": 60000, "supplier": "S-002"}, BOB).impact[0][
        "after"] == 83800
    assert [h["action"] for h in why(engine, "PurchaseOrder", po, "status")["history"]] == [
        "submit_purchase_order", "cancel_purchase_order"]
    assert engine.store.get("Supplier", "S-003")["blacklisted"] is True and engine.store.count("PurchaseOrder") == 4
