#!/usr/bin/env python3
"""Regression tests for deterministic PAX archives."""

import hashlib
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.build_pax import build_pax


class BuildPaxDeterminismTests(unittest.TestCase):
    def test_source_date_epoch_produces_identical_zip(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            pack = root / "example"
            (pack / "knowledge").mkdir(parents=True)
            (pack / "pax.yaml").write_text("name: example\nversion: 1.0.0\n")
            (pack / "knowledge" / "z.json").write_text('{"z": 1}\n')
            (pack / "knowledge" / "a.json").write_text('{"a": 1}\n')

            original = os.environ.get("SOURCE_DATE_EPOCH")
            os.environ["SOURCE_DATE_EPOCH"] = "1700000001"
            try:
                archive = build_pax(pack)
                first_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
                archive.unlink()
                archive = build_pax(pack)
                second_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
            finally:
                if original is None:
                    os.environ.pop("SOURCE_DATE_EPOCH", None)
                else:
                    os.environ["SOURCE_DATE_EPOCH"] = original

            self.assertEqual(first_hash, second_hash)
            with zipfile.ZipFile(archive) as zf:
                self.assertEqual(zf.namelist(), ["manifest.json", "knowledge/a.json", "knowledge/z.json", "pax.yaml"])
                self.assertTrue(all(info.date_time == (2023, 11, 14, 22, 13, 20) for info in zf.infolist()))
                manifest = json.loads(zf.read("manifest.json"))
                self.assertEqual(manifest["exported_at"], "2023-11-14T22:13:21Z")


if __name__ == "__main__":
    unittest.main()
