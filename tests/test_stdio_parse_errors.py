import io
import json
import sys

import pytest

from conftest import ALICE
from nano_onto.mcp_server import MCPServer


@pytest.mark.parametrize("bad_line", ["depth", "integer"])
def test_stdio_recovers_from_json_parser_limits(engine, bad_line):
    if bad_line == "depth":
        depth = max(sys.getrecursionlimit() + 100, 10000)
        bad_line = "[" * depth + "]" * depth
    else:
        limit = getattr(sys, "get_int_max_str_digits", lambda: 0)()
        if not limit:
            pytest.skip("this Python does not limit integer-string conversion")
        bad_line = "9" * (limit + 1)
    output = io.StringIO()
    ping = {"jsonrpc": "2.0", "id": 7, "method": "ping"}
    MCPServer(engine, ALICE).serve(io.StringIO(bad_line + "\n" + json.dumps(ping) + "\n"), output)
    replies = [json.loads(line) for line in output.getvalue().splitlines()]
    assert replies[0]["error"]["code"] == -32700
    assert replies[1] == {"jsonrpc": "2.0", "id": 7, "result": {}}
