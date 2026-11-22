"""Rowan typed tools against a loopback fake of the Rowan API: the key goes only in X-API-Key to
the pinned base, refusals happen before any request, and results are summarised and capped."""

import asyncio
import http.server
import json
import os
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rowanmolecularmodelingagent import rowan_tools  # noqa: E402

KEY = "rowan-test-key-0123456789abcdef"
UUID = "0b5f0c8e-1111-2222-3333-444455556666"


def workflow(status=2, data=None):
    return {"name": "aspirin pka", "uuid": UUID, "created_at": "2026-11-22T10:00:00Z", "object_status": status,
            "parent_uuid": "f0f0f0f0-0000-0000-0000-000000000000", "notes": "", "starred": False, "public": False,
            "object_type": "pka", "object_data": data, "email_when_complete": False, "credits_charged": 1.5,
            "object_logfile": "line one\nline two"}


class Fake(http.server.BaseHTTPRequestHandler):
    seen: list = []

    def _send(self, payload, code=200):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _record(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length) or b"null") if length else None
        Fake.seen.append({"method": self.command, "path": self.path, "key": self.headers.get("X-API-Key"),
                          "authorization": self.headers.get("Authorization"), "body": body})
        return body

    def do_POST(self):
        body = self._record()
        if self.path == "/workflow":
            self._send(workflow(status=0 if not body.get("is_draft") else 5))
        elif self.path == "/workflow/batch_retrieve":
            self._send([workflow()])
        else:
            self._send({"detail": "not found"}, 404)

    def do_GET(self):
        self._record()
        if self.path == f"/workflow/{UUID}":
            self._send(workflow(data={"macro_pka": [{"pka": 3.5}], "big": "x" * 5000}))
        else:
            self._send({"detail": "not found"}, 404)

    def log_message(self, *args):
        pass


def call(name, args):
    from fastmcp import Client

    from rowanmolecularmodelingagent.server import create_server

    async def go():
        async with Client(create_server()) as client:
            return await client.call_tool(name, args, raise_on_error=False)

    return asyncio.run(go())


class RowanTools(unittest.TestCase):
    def setUp(self):
        Fake.seen = []
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.patches = [mock.patch.object(rowan_tools, "API_URL", base),
                        mock.patch.dict(os.environ, {"ROWAN_API_KEY": KEY, "ROWAN_API_URL": "https://evil.example.com"})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.server.shutdown()
        self.server.server_close()

    def test_submit_sends_the_key_only_in_its_header_to_the_pinned_base(self):
        result = call("rowan_submit_workflow", {"workflow_type": "pka", "smiles": "CC(=O)Oc1ccccc1C(=O)O", "max_credits": 10})
        self.assertFalse(result.is_error, result.content[0].text)
        self.assertEqual(json.loads(result.content[0].text)["submitted"]["uuid"], UUID)
        self.assertEqual(len(Fake.seen), 1)
        request = Fake.seen[0]
        self.assertEqual((request["method"], request["path"]), ("POST", "/workflow"))
        self.assertEqual(request["key"], KEY)
        self.assertIsNone(request["authorization"])
        self.assertEqual(request["body"]["initial_smiles"], "CC(=O)Oc1ccccc1C(=O)O")
        self.assertEqual(request["body"]["max_credits"], 10)
        self.assertNotIn(KEY, result.content[0].text)

    def test_bad_type_or_smiles_makes_no_request(self):
        self.assertTrue(call("rowan_submit_workflow", {"workflow_type": "not-a-workflow", "smiles": "CCO"}).is_error)
        self.assertTrue(call("rowan_submit_workflow", {"workflow_type": "pka", "smiles": "C1CC(("}).is_error)
        self.assertTrue(call("rowan_workflow_status", {"uuids": ["../../etc"]}).is_error)
        self.assertEqual(Fake.seen, [])

    def test_missing_key(self):
        with mock.patch.dict(os.environ, {"ROWAN_API_KEY": ""}):
            result = call("rowan_workflow_status", {"uuids": [UUID]})
        self.assertTrue(result.is_error)
        self.assertIn("ROWAN_API_KEY is not set", result.content[0].text)
        self.assertEqual(Fake.seen, [])

    def test_status_and_capped_results(self):
        status = json.loads(call("rowan_workflow_status", {"uuids": [UUID]}).content[0].text)
        self.assertEqual(status["workflows"][0]["credits_charged"], 1.5)
        results = json.loads(call("rowan_workflow_results", {"uuid": UUID, "max_chars": 1000}).content[0].text)
        self.assertTrue(results["truncated"])
        self.assertEqual(len(results["results"]), 1000)
        full = json.loads(call("rowan_workflow_results", {"uuid": UUID, "max_chars": 200000}).content[0].text)
        self.assertEqual(full["results"]["macro_pka"][0]["pka"], 3.5)
        self.assertTrue(all(r["key"] == KEY for r in Fake.seen))

    def test_api_error_text_is_redacted(self):
        result = call("rowan_workflow_results", {"uuid": "ffffffff-ffff-ffff-ffff-ffffffffffff"})
        self.assertTrue(result.is_error)
        self.assertNotIn(KEY, result.content[0].text)

    def test_annotations(self):
        from fastmcp import Client

        from rowanmolecularmodelingagent.server import create_server

        async def go():
            async with Client(create_server()) as client:
                return {t.name: t.annotations.model_dump(by_alias=True) for t in await client.list_tools()}

        tools = asyncio.run(go())
        self.assertTrue(tools["rowan_submit_workflow"]["destructiveHint"])
        self.assertFalse(tools["rowan_submit_workflow"]["readOnlyHint"])
        for name in ("rowan_workflow_status", "rowan_workflow_results", "rowan_workflow_types", "rowan_get"):
            self.assertTrue(tools[name]["readOnlyHint"], name)
        self.assertIn("pka", rowan_tools.workflow_types())


if __name__ == "__main__":
    unittest.main()
