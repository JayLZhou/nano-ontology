"""SQLite OLTP + LadybugDB graph replica: the same engine, with graph queries served from Ladybug."""

import pytest

from conftest import BOB, CAROL, make_engine, submit
from nano_onto import Engine, Ontology, open_store

ladybug = pytest.importorskip("ladybug")


@pytest.fixture
def paths(tmp_path):
    sqlite = str(tmp_path / "t.sqlite")
    graph = str(tmp_path / "t.lbdb")
    return sqlite, graph


@pytest.fixture
def engine(paths):
    import conftest

    sqlite, graph = paths
    onto = Ontology.from_dict(conftest.raw_schema())
    store = open_store(sqlite, onto, graph=graph)
    engine = Engine(onto, store)
    engine.load_seed(conftest.seed())
    yield engine
    engine.store.close()


def test_document_store_end_to_end_on_dual_store(engine):
    assert submit(engine, 8000).created == {"po": "PO-0003"}
    assert submit(engine, 100, supplier="S-003").status == "denied"
    held = submit(engine, 60000)
    assert engine.approve(held.request_id, BOB).required_approvals == ["cfo"]
    assert engine.approve(held.request_id, CAROL).created == {"po": "PO-0004"}
    # one-hop reads come from the Ladybug replica
    assert engine.store.links_from("supplier", "PO-0004") == ["S-001"]
    assert engine.store.links_to("supplier", "S-001") == ["PO-0001", "PO-0003", "PO-0004"]
    status = engine.store.graph_status()
    assert status["converged"] is True
    assert status["sqlite"] == status["ladybug"]


def test_lbdb_path_implies_sqlite_sibling(tmp_path):
    pytest.importorskip("ladybug")
    graph = str(tmp_path / "shop.lbdb")
    store = open_store(graph, None)
    try:
        assert store.sqlite_path == str(tmp_path / "shop.sqlite")
        assert store.graph_path == graph
        store.put("T", "a", {"id": "a"})
        store.add_link("rel", "a", "a")
        assert store.links_from("rel", "a") == ["a"]
        assert store.graph_status()["converged"] is True
    finally:
        store.close()


def test_traverse_and_shortest_path(paths):
    sqlite, graph = paths
    store = open_store(sqlite, None, graph=graph)
    try:
        for pk in ("a", "b", "c", "d"):
            store.put("N", pk, {"id": pk})
        store.add_link("rel", "a", "b")
        store.add_link("rel", "b", "c")
        store.add_link("rel", "c", "d")
        assert store.traverse("rel", "a", depth=2) == {"b": 1, "c": 2}
        assert store.traverse("rel", "a", depth=10) == {"b": 1, "c": 2, "d": 3}
        assert store.shortest_path("rel", "a", "d") == ["a", "b", "c", "d"]
        assert store.shortest_path("rel", "a", "a") == ["a"]
        assert store.shortest_path("rel", "d", "a") is None
        assert store.shortest_path("rel", "d", "a", direction="in") == ["d", "c", "b", "a"]
    finally:
        store.close()


def test_failed_effects_do_not_diverge_the_replica(tmp_path):
    sqlite, graph = str(tmp_path / "f.sqlite"), str(tmp_path / "f.lbdb")

    def broken(data):
        data["action_types"]["submit_purchase_order"]["effects"][1]["to"] = "'S-404'"

    eng = make_engine(broken, store=open_store(sqlite, None, graph=graph))
    assert submit(eng, 100).status == "invalid"
    assert eng.store.graph_status()["converged"] is True
    assert eng.store.links_from("supplier", "PO-0001") == ["S-001"]
    assert eng.store.count("PurchaseOrder") == 2 and eng.store.outbox() == []
    eng.store.close()


def test_migrate_converges_the_replica(tmp_path):
    from nano_onto.migrate import migrate

    sqlite, graph = tmp_path / "m.db", tmp_path / "m.lbdb"
    eng = make_engine(store=open_store(str(sqlite), None, graph=str(graph)))
    status = eng.store.graph_status()
    assert status["converged"] is True

    from conftest import raw_schema

    data = raw_schema()
    data["object_types"]["Supplier"]["properties"]["country"] = {"type": "string", "default": "CN"}
    assert migrate(eng.store, Ontology.from_dict(data)).applied
    assert eng.store.get("Supplier", "S-001")["country"] == "CN"
    assert eng.store.graph_status()["converged"] is True
    assert eng.store.graph.object_props("Supplier", "S-001")["country"] == "CN"
    eng.store.close()


def test_graph_env_var(tmp_path, monkeypatch):
    sqlite = str(tmp_path / "e.sqlite")
    graph = str(tmp_path / "e.lbdb")
    monkeypatch.setenv("NANO_ONTO_GRAPH", graph)
    store = open_store(sqlite, None)
    try:
        from nano_onto.ladybug_store import LadybugStore

        assert isinstance(store, LadybugStore)
        store.put("T", "a", {"id": "a"})
        assert store.links_from("rel", "a") == []
    finally:
        store.close()
    monkeypatch.delenv("NANO_ONTO_GRAPH")
