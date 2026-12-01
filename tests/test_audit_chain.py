"""The audit log is a hash chain: edits, deletions and rewrites are detected (issue #3)."""

import sqlite3


from conftest import ALICE, BOB, make_engine, submit
from nano_onto import Store
from nano_onto.cli import main
from test_backends import postgres_url as postgres_url  # noqa: F401
from test_backends import url as url  # noqa: F401


def busy(engine):
    submit(engine, 100)
    submit(engine, 100, supplier="S-003")
    held = submit(engine, 20000)
    engine.approve(held.request_id, BOB)
    engine.explain("submit_purchase_order", {"title": "t", "amount": 1, "supplier": "S-001"}, ALICE)


def test_a_normal_log_verifies_on_every_backend(url):  # noqa: F811
    engine = make_engine(store=Store(url))
    busy(engine)
    report = engine.store.verify_audit()
    assert report["ok"] and report["problems"] == [] and report["rows"] == 6 and report["unchained"] == 0
    assert report["head"]["seq"] == 6 and len(report["head"]["hash"]) == 64
    assert engine.store.verify_audit(report["head"]["hash"])["ok"]


def test_editing_a_row_is_detected(url):  # noqa: F811
    engine = make_engine(store=Store(url))
    busy(engine)
    engine.store._run("UPDATE onto_audit SET outcome = 'executed' WHERE seq = 2")  # hide a denial
    report = engine.store.verify_audit()
    assert not report["ok"] and report["problems"] == ["row 2: content or order does not match its hash"]


def test_deleting_from_the_middle_or_the_end_is_detected(engine):
    busy(engine)
    engine.store._run("DELETE FROM onto_audit WHERE seq = 3")
    problems = engine.store.verify_audit()["problems"]
    assert "rows 3..3 are missing" in problems and "row 4: content or order does not match its hash" in problems

    other = make_engine()
    busy(other)
    other.store._run("DELETE FROM onto_audit WHERE seq >= 5")
    assert other.store.verify_audit()["problems"] == ["rows 5..6 were written and are missing"]


def test_stripping_hashes_is_detected(engine):
    busy(engine)
    engine.store._run("UPDATE onto_audit SET hash = NULL WHERE seq = 4")
    assert "row 4: hash removed" in engine.store.verify_audit()["problems"]


def test_a_consistent_rewrite_needs_a_recorded_head_to_be_caught(engine):
    from nano_onto.store import GENESIS, _audit_hash

    busy(engine)
    recorded = engine.store.verify_audit()["head"]["hash"]  # e.g. shipped to another system every night
    # someone with database access removes the denial and rebuilds the whole chain and the counter
    store = engine.store
    store._run("DELETE FROM onto_audit WHERE seq = 2")
    rows = store._rows("SELECT * FROM onto_audit ORDER BY seq")
    store._run("DELETE FROM onto_audit")
    prev = GENESIS
    for seq, row in enumerate(rows, start=1):
        fields = (seq, row["ts"], row["actor"], row["role"], row["event"], row["action"], row["outcome"], row["detail"])
        prev = _audit_hash(prev, *fields)
        store._run("INSERT INTO onto_audit VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (*fields, prev))
    store._set_counter("onto:audit", len(rows))
    assert store.verify_audit()["ok"]  # the chain alone cannot tell
    caught = store.verify_audit(recorded)
    assert not caught["ok"] and "the recorded head is not in the chain" in caught["problems"][0]


def test_older_databases_are_upgraded_and_keep_their_rows(tmp_path):
    path = str(tmp_path / "old.db")
    db = sqlite3.connect(path)  # the 0.2 table, without a hash column
    db.execute("CREATE TABLE onto_audit (seq BIGINT PRIMARY KEY, ts TEXT NOT NULL, actor TEXT NOT NULL, role TEXT NOT NULL,"
               " event TEXT NOT NULL, action TEXT, outcome TEXT NOT NULL, detail TEXT NOT NULL)")
    db.execute("INSERT INTO onto_audit VALUES (1, '2026-11-01T00:00:00+00:00', 'alice', 'employee', 'execute', "
               "'submit_purchase_order', 'executed', '{}')")
    db.execute("CREATE TABLE onto_counters (name TEXT PRIMARY KEY, value BIGINT NOT NULL)")
    db.execute("INSERT INTO onto_counters VALUES ('onto:audit', 1)")
    db.commit()
    db.close()
    engine = make_engine(store=Store(path))
    submit(engine, 100)
    report = engine.store.verify_audit()
    assert report["ok"] and report["rows"] == 2 and report["unchained"] == 1 and report["head"]["seq"] == 2


def test_cli_verify(tmp_path, capsys):
    from conftest import PROCUREMENT

    common = ["--schema", str(PROCUREMENT / "ontology.yaml"), "--db", str(tmp_path / "a.db")]
    main(["init", *common, "--seed", str(PROCUREMENT / "seed.json")])
    main(["run", "blacklist_supplier", *common, "--actor", "alice", "--role", "employee", "-p", "supplier=S-001"])
    capsys.readouterr()
    assert main(["audit", *common, "--verify"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("ok: 1 row(s)") and "head: seq 1" in out
    head = out.split("head: seq 1", 1)[1].split()[0]
    assert main(["audit", *common, "--verify", "--expect-head", head]) == 0
    capsys.readouterr()
    sqlite3.connect(str(tmp_path / "a.db")).execute("UPDATE onto_audit SET outcome = 'executed'").connection.commit()
    assert main(["audit", *common, "--verify", "--json"]) == 1
    assert "TAMPERED" not in capsys.readouterr().out  # --json prints the report, not the banner
    assert main(["audit", *common, "--verify"]) == 1
    assert capsys.readouterr().out.startswith("TAMPERED")
