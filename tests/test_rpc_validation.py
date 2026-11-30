import io
import json

import pytest

from conftest import ALICE
from nano_onto.mcp_server import MCPServer


@pytest.mark.parametrize("changes", [
    {"jsonrpc": "1.0"}, {"jsonrpc": None}, {"method": 3}, {"method": None},
    {"id": True}, {"id": []}, {"id": {}},
])
def test_invalid_request_envelopes_are_rejected(engine, changes):
    reply = MCPServer(engine, ALICE).handle({"jsonrpc": "2.0", "id": 1, "method": "ping", **changes})
    assert reply["error"]["code"] == -32600


@pytest.mark.parametrize("params", [None, False, "", [], 0])
def test_falsey_nonobject_params_are_not_silently_replaced(engine, params):
    reply = MCPServer(engine, ALICE).handle({"jsonrpc": "2.0", "id": 1, "method": "ping", "params": params})
    assert reply["error"]["code"] == -32602


@pytest.mark.parametrize("arguments", [None, False, "", [], 0])
def test_falsey_nonobject_tool_arguments_are_rejected(engine, arguments):
    reply = MCPServer(engine, ALICE).handle({
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "onto_describe", "arguments": arguments},
    })
    assert reply["error"]["code"] == -32602


def test_explicit_null_id_gets_a_response(engine):
    reply = MCPServer(engine, ALICE).handle({"jsonrpc": "2.0", "id": None, "method": "ping"})
    assert reply == {"jsonrpc": "2.0", "id": None, "result": {}}


def test_empty_batch_reports_invalid_request(engine):
    output = io.StringIO()
    MCPServer(engine, ALICE).serve(io.StringIO("[]\n"), output)
    assert json.loads(output.getvalue())["error"]["code"] == -32600
