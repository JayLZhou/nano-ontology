from nano_onto.cli import main

from test_surfaces import SCHEMA


def test_skill_export_does_not_create_a_database(tmp_path, capsys):
    db = tmp_path / "must-not-be-created.db"
    out = tmp_path / "skill"
    assert main(["export-skill", "--schema", SCHEMA, "--db", str(db), "--out", str(out)]) == 0
    assert (out / "SKILL.md").exists()
    assert not db.exists()


def test_skill_export_does_not_connect_to_the_database(tmp_path, monkeypatch):
    def offline(*args):
        raise RuntimeError("database is offline")
    monkeypatch.setattr("nano_onto.cli.open_store", offline)
    assert main(["export-skill", "--schema", SCHEMA, "--db", "postgresql://example/db",
                 "--out", str(tmp_path / "skill")]) == 0
