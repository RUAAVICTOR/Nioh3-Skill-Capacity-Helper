"""Offline tests for public release metadata."""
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


if __name__ == "__main__":
    unittest.main()
