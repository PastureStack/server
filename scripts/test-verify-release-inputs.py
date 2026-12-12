"""Network-free negative controls for the component byte preflight."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import MagicMock, patch

tool = runpy.run_path(str(Path(__file__).with_name("verify-release-inputs.py")))
source = tool["DOCKERFILE"].read_text(encoding="utf8")


class ReleaseInputs(unittest.TestCase):
    def test_real_inputs(self):
        rows = list(tool["inputs"](source))
        self.assertGreaterEqual(len(rows), 18)
        self.assertEqual(len(rows), len(set(r[:3] for r in rows)))
        self.assertEqual(sum(r[0] == "PastureStack/web-console" for r in rows), 2)
        self.assertEqual(len({r[4] for r in rows if r[4]}), 4)

    def test_incomplete_or_changed_plan(self):
        for text in (source.replace("ARG WEB_CONSOLE_RUNTIME_SBOM_SHA256=", "# omitted="),
                     source.replace("ARG WEB_CONSOLE_SBOM_ASSET_API_URL=", "# omitted="),
                     source.replace("web-console/releases/assets/", "icon-font/releases/assets/"),
                     source + "\nARG WEB_CONSOLE_ASSET_API_URL=https://api.github.com/repos/PastureStack/web-console/releases/assets/9\n",
                     source.replace("github.com/PastureStack/", "github.com/other/"),
                     source + "\nARG WEB_CONSOLE_RELEASE_TAG=wrong\n"):
            with self.subTest(), self.assertRaises(ValueError):
                list(tool["inputs"](text))

    def test_old_native_url_is_not_a_valid_fallback(self):
        digest = hashlib.sha256(b"test").hexdigest()
        pin = ("PastureStack/web-console", "1.2.3", "file.tar.gz", digest, 42)
        meta = dict(tag_name=pin[1], draft=False, prerelease=False,
                    assets=[dict(name=pin[2], id=43, size=4, digest="sha256:" + digest, state="uploaded")])
        with patch("subprocess.check_output", return_value=json.dumps(meta)), patch("subprocess.Popen") as download:
            result = tool["verify"](pin)
            self.assertFalse(result["ok"])
            self.assertIn("different release asset", result["error"])
            download.assert_not_called()

    def test_download_integrity(self):
        digest = hashlib.sha256(b"test").hexdigest()
        pin = ("PastureStack/example", "v1.2.3", "file.tar.gz", digest, 1)
        asset = dict(name=pin[2], id=1, size=4, digest="sha256:" + digest, state="uploaded")
        for data, code, files, ok in [(b"test", 0, [asset], True), (b"fail", 0, [asset], False),
                                     (b"tes", 0, [asset], False), (b"test", 1, [asset], False),
                                     (b"test", 0, [asset, asset], False), (b"test", 0, [], False)]:
            meta = dict(tag_name=pin[1], draft=False, prerelease=False, assets=files)
            fake = MagicMock(stdout=io.BytesIO(data), returncode=code)
            fake.__enter__.return_value = fake
            with self.subTest(data=data, code=code, count=len(files)), \
                    patch("subprocess.check_output", return_value=json.dumps(meta)), \
                    patch("subprocess.Popen", return_value=fake):
                self.assertIs(tool["verify"](pin)["ok"], ok)


if __name__ == "__main__":
    unittest.main()
