import os
import unittest
from unittest.mock import patch
import sync


def release(v):
    return dict(tag_name="v" + v, draft=False, prerelease=False, assets=[])


class Safety(unittest.TestCase):
    def test_numeric(self):
        self.assertGreater(sync.version("1.10.0"), sync.version("1.9.9"))
        for bad in ["01.1.1", "1.1.1-rc1", "../1.2.3"]:
            with self.assertRaises(ValueError):
                sync.version(bad)

    def test_stable(self):
        with self.assertRaises(ValueError):
            sync.release_version(dict(release("1.2.3"), prerelease=True))

    @patch("sync.state", return_value={"A": {"version": "2.0.0"}})
    def test_no_replay(self, _):
        for v in ("1.0.0", "2.0.0"):
            self.assertFalse(list(sync.changes("scoop", {"A": release(v)})))
        self.assertEqual(list(sync.changes("scoop", {"A": release("2.0.1")})), ["A"])

    def test_origin(self):
        r = release("1.0.0")
        r["assets"].append(dict(name="A.exe", browser_download_url="https://example.org/A.exe"))
        for name in ("../A.exe", "A.exe"):
            with self.assertRaises(ValueError):
                sync.asset("A", r, name)

    @patch.dict(os.environ, GITHUB_REPOSITORY=sync.BUCKET, GITHUB_REF="refs/heads/main",
                GITHUB_EVENT_NAME="workflow_dispatch", VERIFY="true")
    def test_preview(self):
        with self.assertRaises(ValueError):
            sync.publish("scoop")
        os.environ["VERIFY"] = "false"
        sync.guard()
        os.environ["GITHUB_REF"] = "refs/heads/other"
        with self.assertRaises(ValueError):
            sync.guard()

    @patch("sync.gh")
    def test_closed_pr(self, api):
        api.return_value = {"head": {"repo": {"full_name": sync.FORK}},
                            "base": {"ref": "master"}, "state": "closed", "merged": False}
        with patch("sync.Path.glob", return_value=[sync.Path(__file__), sync.ROOT / "sync.py", sync.ROOT / "winget.json"]):
            with self.assertRaisesRegex(ValueError, "closed without merge"):
                sync.submit_winget("A", {"pr": 1}, "2.0.0")
        api.assert_called_once()
