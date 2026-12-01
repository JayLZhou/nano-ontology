import pytest
import nano_onto.store as store_module

from test_backends import postgres_url as postgres_url
from test_backends import url as url

from nano_onto import Ontology, Store, StoreError, open_store


@pytest.mark.parametrize("mapped", [False, True])
def test_failed_store_constructors_close_their_connection(url, monkeypatch, mapped):
    setup = Store(url)
    if not mapped:
        setup._run("DROP TABLE onto_links")
        setup._run("CREATE TABLE onto_links (unrelated TEXT)")
    setup.close()
    opened = []
    connect = store_module._connect

    def tracking_connect(path):
        dialect, connection, driver_error = connect(path)
        opened.append((connection, driver_error))
        return dialect, connection, driver_error

    monkeypatch.setattr(store_module, "_connect", tracking_connect)
    onto = Ontology.from_dict({
        "name": "missing-source", "version": "1",
        "object_types": {"Item": {"source": {"table": "missing_table"}, "properties": {"id": "string"}}},
    })
    with pytest.raises(StoreError):
        open_store(url, onto) if mapped else Store(url)
    assert len(opened) == 1
    connection, driver_error = opened[0]
    try:
        with pytest.raises(driver_error):
            connection.execute("SELECT 1")
    finally:
        connection.close()
