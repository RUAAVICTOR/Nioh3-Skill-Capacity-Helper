"""Offline tests for public release metadata."""
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import updates


class Releases(unittest.TestCase):
    def test_version_order(self):
        with patch.object(updates, "VERSION", "1.9.0"):
            for tag, expected in [("v1.8.9", False), ("v1.9.0", False),
                                  ("v1.10.0", True), ("v2.0.0", True)]:
                result = updates.release_status({"tag_name": tag, "html_url": "invalid"})
                self.assertEqual(result["available"], expected)
                self.assertEqual(result["url"], updates.RELEASE_URL)

    def test_invalid_release(self):
        for payload in [{}, {"tag_name": "v1.0.1-beta"},
                        {"tag_name": "v1.0.1", "draft": True},
                        {"tag_name": "v1.0.1", "prerelease": True}]:
            with self.assertRaises(ValueError):
                updates.release_status(payload)


class Installer(unittest.TestCase):
    def setUp(self):
        self.tag = "v99.2.0"
        self.name = f"Nioh3-Skill-Capacity-Helper-{self.tag}.exe"
        self.data = b"verified asset"
        self.asset = {"name": self.name, "size": len(self.data), "state": "uploaded",
                      "browser_download_url": f"{updates.PROJECT_URL}/releases/download/{self.tag}/{self.name}",
                      "digest": "sha256:" + hashlib.sha256(self.data).hexdigest()}
        self.release = {"tag_name": self.tag, "assets": [self.asset]}

    def test_reject_untrusted_or_ambiguous_assets(self):
        for change in [{"digest": None}, {"size": -1}, {"name": "wrong.exe"},
                       {"browser_download_url": "https://example.org/x"}, {"state": "starter"}]:
            data = dict(self.release, assets=[dict(self.asset, **change)])
            self.assertNotIn("download", updates.release_status(data))
        self.release["assets"].append(self.asset)
        self.assertNotIn("download", updates.release_status(self.release))

    def test_download_and_reject_corruption(self):
        info = updates.release_status(self.release)
        with tempfile.TemporaryDirectory() as tmp:
            for index, data in enumerate([self.data, self.data[:-1], self.data + b"x", b"x" * len(self.data)]):
                path = Path(tmp) / str(index)
                response = io.BytesIO(data)
                response.url = info["download"]
                with patch.object(updates, "urlopen", return_value=response):
                    if index:
                        with self.assertRaises(ValueError):
                            updates.download(info, path)
                    else:
                        updates.download(info, path)
                        self.assertEqual(path.read_bytes(), data)

    def test_install_failure_keeps_running_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "helper.exe"
            target.write_bytes(b"old")
            with patch.object(updates.sys, "executable", str(target)), \
                 patch.object(updates.sys, "frozen", True, create=True), \
                 patch.object(updates, "check_update", return_value=updates.release_status(self.release)), \
                 patch.object(updates, "download", side_effect=ValueError), \
                 patch.object(updates, "launch_worker") as worker:
                self.assertTrue(updates.install("99.2.0", lambda: self.fail("unexpected exit")))
                worker.assert_not_called()
                self.assertEqual(list(Path(tmp).iterdir()), [target])
                self.assertEqual(target.read_bytes(), b"old")


if __name__ == "__main__":
    unittest.main()
