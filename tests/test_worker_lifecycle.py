import io
import threading

import pytest
import yaml

from conftest import raw_schema
from nano_onto import webhooks
from nano_onto.cli import main


@pytest.mark.parametrize("command", ["serve-mcp", "serve-http", "console", "bad-role"])
def test_cli_services_release_their_webhook_worker(tmp_path, monkeypatch, command):
    schema = raw_schema()
    schema["webhooks"] = {"erp": {"url": "https://erp.example/hook"}}
    path = tmp_path / "ontology.yaml"
    path.write_text(yaml.safe_dump(schema), encoding="utf-8")
    created = []
    real_worker = webhooks.Worker

    def start_worker(engine):
        worker = real_worker(engine, interval=3600)
        created.append(worker)
        return worker

    monkeypatch.setattr(webhooks, "Worker", start_worker)
    monkeypatch.setattr("sys.stdin", io.StringIO(""))

    class Server:
        server_address = ("127.0.0.1", 9999)
        closed = False

        def serve_forever(self):
            raise KeyboardInterrupt

        def server_close(self):
            self.closed = True

    server = Server()
    monkeypatch.setattr("nano_onto.http_server.make_server", lambda *args: server)
    monkeypatch.setattr("nano_onto.console.make_console", lambda *args: server)
    mode = "serve-mcp" if command == "bad-role" else command
    args = [mode, "--schema", str(path), "--db", str(tmp_path / "service.db")]
    if mode == "serve-mcp":
        args += ["--actor", "alice", "--role", "unknown" if command == "bad-role" else "employee"]
    elif mode == "serve-http":
        args += ["--tokens", str(tmp_path / "tokens.yaml")]
    else:
        args += ["--demo", "alice:employee"]

    assert main(args) == (2 if command == "bad-role" else 0)
    assert len(created) == 1
    worker = created[0]
    assert not worker._thread.is_alive()
    if mode != "serve-mcp":
        assert server.closed
    assert worker._thread not in threading.enumerate()


def test_worker_close_waits_for_in_flight_delivery_and_stops_future_sweeps():
    from conftest import make_engine

    def hooked(data):
        data["webhooks"] = {"erp": {"url": "https://erp.example/hook"}}

    engine = make_engine(hooked)
    with engine.store.transaction():
        engine.store.enqueue("erp", {"event": "test", "action": "test"})
    sending, release, closed = threading.Event(), threading.Event(), threading.Event()

    def sender(*_):
        sending.set()
        assert release.wait(5)
        return 200

    worker = webhooks.Worker(engine, interval=3600, sender=sender)
    worker.wake()
    assert sending.wait(5)

    def close():
        worker.close()
        closed.set()

    closer = threading.Thread(target=close)
    closer.start()
    try:
        assert worker._stop.wait(5)
        assert not closed.is_set()
    finally:
        release.set()
        closer.join(5)
    assert closed.is_set()
    assert engine.store.outbox()[0]["status"] == "delivered"
    worker.wake()
    worker.close()  # idempotent
    assert not worker._thread.is_alive()
