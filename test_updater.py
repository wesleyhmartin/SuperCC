import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import updater


class UpdateTests(unittest.TestCase):
    def test_versions(self):
        self.assertEqual(updater.version_parts("v1.0"), (1, 0, 0))
        self.assertGreater(updater.version_parts("v1.10.0"), updater.version_parts("v1.9.9"))
        with self.assertRaises(ValueError):
            updater.version_parts("v2.0-beta")

    def test_release_metadata(self):
        data = {"tag_name": "v1.1.0", "body": "Changes", "assets": [
            {"name": "SuperCC-Setup.exe", "size": 42, "digest": "sha256:" + "a" * 64}
        ]}
        with patch.object(updater, "urlopen", return_value=io.BytesIO(json.dumps(data).encode())):
            release = updater.latest_release()
        self.assertEqual(release["version"], (1, 1, 0))
        self.assertEqual(release["size"], 42)
        self.assertTrue(release["url"].endswith("/v1.1.0/SuperCC-Setup.exe"))

    def test_missing_installer(self):
        data = {"tag_name": "v2.0.0", "assets": []}
        with patch.object(updater, "urlopen", return_value=io.BytesIO(json.dumps(data).encode())):
            self.assertIsNone(updater.latest_release()["url"])

    def test_cancelled_download_cleans_up(self):
        cancel = threading.Event()
        cancel.set()
        release = {"url": updater.RELEASE_BASE + "v2.0.0/SuperCC-Setup.exe",
                   "size": 4, "digest": None}
        response = io.BytesIO(b"test")
        response.headers = {"Content-Length": "4"}
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(updater, "urlopen", return_value=response):
                with self.assertRaises(InterruptedError):
                    updater.download_installer(release, folder, cancel, lambda *_: None)
            self.assertEqual(list(Path(folder).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
