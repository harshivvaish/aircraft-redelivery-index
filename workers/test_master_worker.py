import json
import os
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(__file__))
import master_worker


class DummyResult:
    """Stands in for the Celery AsyncResult -- returns canned classifier
    output as if the vision workers had already run."""
    def join(self):
        return [
            {"file_name": "cert.pdf", "document_type": "B001", "confidence": 0.87, "status": "SUCCESS"},
            {"file_name": "noise.pdf", "document_type": "UNKNOWN", "confidence": 0.12, "status": "SUCCESS"},
        ]


class DummyJob:
    def apply_async(self):
        return DummyResult()


class MasterWorkerTests(unittest.TestCase):
    def test_download_and_extract_writes_full_sectioned_report(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            # Build a real, valid zip so extraction succeeds and the
            # classification path (mocked below) actually runs.
            source_zip_path = os.path.join(temp_dir, "source.zip")
            with zipfile.ZipFile(source_zip_path, "w") as zf:
                zf.writestr("cert.pdf", b"%PDF-1.4 dummy airframe check history")
                zf.writestr("noise.pdf", b"%PDF-1.4 unrelated scan")

            def fake_download(bucket, key, dest):
                with open(source_zip_path, "rb") as src, open(dest, "wb") as out:
                    out.write(src.read())

            with patch.object(master_worker.s3_client, "download_file", side_effect=fake_download), \
                 patch.object(master_worker, "group", return_value=DummyJob()):
                master_worker.download_and_extract("sample.zip")

            report_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database", "missing_docs.json")
            self.assertTrue(os.path.exists(report_path))

            with open(report_path, "r") as handle:
                payload = json.load(handle)

            self.assertEqual(payload["filename"], "sample.zip")
            self.assertEqual(payload["status"], "complete")

            all_items = [item for section in payload["sections"] for item in section["items"]]
            found_codes = {item["code"] for item in all_items if item["status"] == "FOUND"}

            self.assertIn("B001", found_codes)
            self.assertNotIn("B001", payload["missing"])
            self.assertEqual(payload["summary"]["found"], 1)
            self.assertEqual(payload["summary"]["total_required"], len(all_items))
            self.assertEqual(payload["summary"]["missing"], len(all_items) - 1)

    def test_invalid_zip_writes_error_report(self):
        with tempfile.TemporaryDirectory():
            def fake_download(bucket, key, dest):
                with open(dest, "wb") as out:
                    out.write(b"not-a-real-zip")

            with patch.object(master_worker.s3_client, "download_file", side_effect=fake_download):
                master_worker.download_and_extract("broken.zip")

            report_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database", "missing_docs.json")
            with open(report_path, "r") as handle:
                payload = json.load(handle)

            self.assertEqual(payload["status"], "error")
            self.assertEqual(payload["filename"], "broken.zip")


if __name__ == "__main__":
    unittest.main()