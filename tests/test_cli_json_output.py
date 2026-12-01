import json

from nano_onto.cli import main

from test_surfaces import SCHEMA, SEED


def test_validate_json_is_machine_readable(capsys):
    assert main(["validate", "--schema", SCHEMA, "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["valid"] is True
    assert result["name"] == "procurement"


def test_init_json_reports_created_objects(tmp_path, capsys):
    assert main(["init", "--schema", SCHEMA, "--db", str(tmp_path / "db"), "--seed", SEED, "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["counts"]["Supplier"] > 0


def test_export_skill_json_reports_the_written_path(tmp_path, capsys):
    out = tmp_path / "skill"
    assert main(["export-skill", "--schema", SCHEMA, "--db", str(tmp_path / "db"), "--out", str(out), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["path"] == str(out / "SKILL.md")


def test_outbox_retry_json_reports_missing_delivery(tmp_path, capsys):
    assert main(["outbox", "--schema", SCHEMA, "--db", str(tmp_path / "db"), "--retry", "missing", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"id": "missing", "queued": False}
