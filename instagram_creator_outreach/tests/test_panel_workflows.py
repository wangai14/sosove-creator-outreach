import http.client
import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from instagram_creator_outreach import backend as instagram
from instagram_creator_outreach.server import InstagramOutreachHandler
from tiktok_creator_outreach import backend as tiktok


class PanelWorkflowTests(unittest.TestCase):
    def test_login_unlocks_both_workspaces_and_exports_and_approved_dm_is_retained(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict("os.environ", {"OUTREACH_ADMIN_TOKEN": "test-panel-token"}):
            root = Path(temp)
            with patch.object(instagram, "DATA_DIR", root / "ig"), patch.object(
                instagram, "CANDIDATES_PATH", root / "ig" / "candidates.json"
            ), patch.object(tiktok, "DATA_DIR", root / "tk"), patch.object(
                tiktok, "CANDIDATES_PATH", root / "tk" / "candidates.json"
            ), ThreadingHTTPServer(("127.0.0.1", 0), InstagramOutreachHandler) as httpd:
                thread = threading.Thread(target=httpd.serve_forever, daemon=True)
                thread.start()
                conn = http.client.HTTPConnection(*httpd.server_address, timeout=3)
                try:
                    def request(method, path, body=None, cookie=""):
                        headers = {"Content-Type": "application/json"}
                        if cookie:
                            headers["Cookie"] = cookie
                        conn.request(method, path, None if body is None else json.dumps(body), headers)
                        response = conn.getresponse()
                        return response.status, response.getheader("Set-Cookie"), response.read()

                    for prefix in ("/api", "/tiktok/api"):
                        self.assertEqual(request("GET", f"{prefix}/workspace")[0], 401)
                        self.assertEqual(request("GET", f"{prefix}/candidates.csv")[0], 401)

                    status, cookie_header, _ = request("POST", "/api/auth/login", {"token": "test-panel-token"})
                    self.assertEqual(status, 200)
                    self.assertIn("HttpOnly", cookie_header)
                    cookie = cookie_header.split(";", 1)[0]

                    for prefix in ("/api", "/tiktok/api"):
                        with self.subTest(prefix=prefix):
                            self.assertEqual(request("GET", f"{prefix}/candidates.csv", cookie=cookie)[0], 200)
                            status, _, payload = request("POST", f"{prefix}/candidates", {"handle": "creator_one", "quoteJpy": 30000}, cookie)
                            self.assertEqual(status, 200)
                            candidate_id = json.loads(payload)["candidate"]["id"]
                            status, _, payload = request("POST", f"{prefix}/candidates/approved-dm",
                                                         {"id": candidate_id, "text": "確認済みのご案内"}, cookie)
                            self.assertEqual(status, 200)
                            self.assertTrue(json.loads(payload)["ok"])
                            request("POST", f"{prefix}/import", {"csvText": "handle,followers\ncreator_one,11000\n"}, cookie)
                            _, _, payload = request("GET", f"{prefix}/workspace", cookie=cookie)
                            row = json.loads(payload)["candidates"][0]
                            self.assertEqual(row["approvedDm"], "確認済みのご案内")
                            self.assertEqual(row["quoteJpy"], 30000)
                            status, _, _ = request("POST", f"{prefix}/candidates/approved-dm", {"id": candidate_id, "text": ""}, cookie)
                            self.assertEqual(status, 200)
                            _, _, payload = request("GET", f"{prefix}/workspace", cookie=cookie)
                            self.assertEqual(json.loads(payload)["candidates"][0]["approvedDm"], "")
                    self.assertEqual(request("POST", "/api/auth/logout", {}, cookie)[0], 200)
                    self.assertEqual(request("GET", "/tiktok/api/workspace", cookie=cookie)[0], 401)
                finally:
                    conn.close()
                    httpd.shutdown()
                    thread.join(timeout=3)
