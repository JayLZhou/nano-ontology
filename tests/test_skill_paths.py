import shlex

from conftest import raw_schema
from nano_onto import Ontology
from nano_onto.compile import render_skill


def test_generated_common_flags_preserve_paths_with_spaces():
    schema = "/home/user/My ontology/definition's.yaml"
    database = "/home/user/My data/shop.sqlite"
    text = render_skill(Ontology.from_dict(raw_schema()), schema, database)
    flags = text.split("Common flags: `", 1)[1].split("`", 1)[0]
    assert shlex.split(flags)[:4] == ["--schema", schema, "--db", database]


def test_database_environment_placeholder_still_expands():
    text = render_skill(Ontology.from_dict(raw_schema()), "ontology.yaml", "postgresql://name:password@host/data")
    flags = text.split("Common flags: `", 1)[1].split("`", 1)[0]
    assert "password" not in text
    assert '--db "$NANO_ONTO_DB"' in flags
