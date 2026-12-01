import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from instagram_creator_outreach import backend as instagram
from tiktok_creator_outreach import backend as tiktok


class CsvUpdateTests(unittest.TestCase):
    def test_partial_update_preserves_other_fields_in_preview_and_storage(self):
        for backend in (instagram, tiktok):
            with self.subTest(platform=backend.__name__), tempfile.TemporaryDirectory() as temp:
                directory = Path(temp)
                with patch.object(backend, "DATA_DIR", directory), patch.object(
                    backend, "CANDIDATES_PATH", directory / "candidates.json"
                ):
                    backend.upsert_candidate({
                        "handle": "demo_creator", "name": "Demo Name", "status": "negotiating",
                        "followers": 12000, "niche": "workwear", "pinned": True, "quoteJpy": 30000,
                        "shippingAddress": "Sample address", "tags": ["priority"],
                        "followUpDate": "2026-12-10",
                    })
                    log_contact = backend.log_candidate_contact if backend is instagram else backend.mark_candidate_contacted
                    log_contact("demo_creator", note="sample", follow_up_date="2026-12-10")
                    old = backend.load_candidates()[0]
                    csv_text = "\ufeff账号,粉丝数,报价,详细地址\nDEMO_CREATOR,13500,,  \n"
                    preview = backend.preview_import_candidates(csv_text)
                    self.assertEqual(preview["summary"]["update"], 1)
                    self.assertEqual(preview["rows"][0]["changes"], ["followers"])
                    self.assertEqual(backend.load_candidates()[0], old)
                    self.assertEqual(backend.import_candidates_from_csv(csv_text)["updated"], 1)
                    row = backend.load_candidates()[0]
                    self.assertEqual(row["followers"], 13500)
                    for key in ("id", "handle", "name", "niche", "status", "pinned", "quoteJpy",
                                "shippingAddress", "tags", "followUpDate", "contactHistory", "createdAt"):
                        self.assertEqual(row[key], old[key], key)
                    backend.import_candidates_from_csv("handle,quoteJpy,pinned\ndemo_creator,0,false\n")
                    row = backend.load_candidates()[0]
                    self.assertEqual(row["quoteJpy"], 0)
                    self.assertIs(row["pinned"], False)
