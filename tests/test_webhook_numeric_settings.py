import pytest

from conftest import raw_schema
from nano_onto import Ontology, SchemaError


@pytest.mark.parametrize("key", ["max_attempts", "timeout"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")])
def test_webhook_limits_reject_nonfinite_numbers(key, value):
    raw = raw_schema()
    raw["webhooks"] = {"erp": {"url": "https://erp.example/hook", key: value}}

    with pytest.raises(SchemaError, match=key):
        Ontology.from_dict(raw)


def test_webhook_attempt_count_cannot_be_fractional():
    raw = raw_schema()
    raw["webhooks"] = {"erp": {"url": "https://erp.example/hook", "max_attempts": 1.5}}

    with pytest.raises(SchemaError, match="max_attempts"):
        Ontology.from_dict(raw)


@pytest.mark.parametrize("settings", [{"timeout": 0.5}, {"max_attempts": 3}, {"max_attempts": 3.0}])
def test_valid_numeric_webhook_settings_still_load(settings):
    raw = raw_schema()
    raw["webhooks"] = {"erp": {"url": "https://erp.example/hook", **settings}}
    assert Ontology.from_dict(raw).webhooks["erp"].items() >= settings.items()
