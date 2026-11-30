from test_backends import postgres_url as postgres_url
from test_backends import url as url

from nano_onto import Ontology, Store, open_store


def test_mapped_sql_keyword_names_round_trip(url):
    setup = Store(url)
    setup._run('CREATE TABLE "order" ("select" TEXT PRIMARY KEY, "from" TEXT, "join" TEXT)')
    setup._run('CREATE TABLE "group" ("select" TEXT PRIMARY KEY)')
    setup._run('CREATE TABLE "union" ("left" TEXT, "right" TEXT)')
    setup.close()
    onto = Ontology.from_dict({
        "name": "quoted-mapping", "version": "1",
        "object_types": {
            "Order": {"primary_key": "id", "source": {"table": "order", "columns": {"id": "select", "name": "from"}},
                      "properties": {"id": "string", "name": "string"}},
            "Group": {"primary_key": "id", "source": {"table": "group", "columns": {"id": "select"}},
                      "properties": {"id": "string"}},
        },
        "link_types": {
            "group": {"from": "Order", "to": "Group", "source": {"column": "join"}},
            "groups": {"from": "Order", "to": "Group", "cardinality": "many_to_many",
                       "source": {"table": "union", "from_column": "left", "to_column": "right"}},
        },
    })
    store = open_store(url, onto)
    try:
        store.put("Order", "a", {"id": "a", "name": "initial"})
        store.put("Group", "g", {"id": "g"})
        assert store.get("Order", "a") == {"id": "a", "name": "initial"}
        assert store.query("Order", {"name": "initial"}) == [{"id": "a", "name": "initial"}]
        assert store.update("Order", "a", {"name": "updated"})["name"] == "updated"
        for link in ("group", "groups"):
            store.add_link(link, "a", "g")
            assert store.links_from(link, "a") == ["g"]
            assert store.links_to(link, "g") == ["a"]
            store.remove_link(link, "a", "g")
            assert store.links_from(link, "a") == []
        store.delete("Order", "a")
        assert store.count("Order") == 0
    finally:
        store.close()
