import os
import unittest
from unittest.mock import patch
import sync


def release(v):
    return dict(tag_name="v" + v, draft=False, prerelease=False, assets=[])


class Safety(unittest.TestCase):
    def test_driversget_transition(self):
        self.assertEqual(sync.installer_name("DriversGet", "DriversGet.zip", "0.0.1", "0.1.2"), "DriversGet-net48.zip")
        self.assertEqual(sync.installer_name("DriversGet", "DriversGet.zip", "0.0.1", "0.0.1"), "DriversGet.zip")
        self.assertEqual(sync.installer_name("Other", "DriversGet.zip", "0.0.1", "0.1.2"), "DriversGet.zip")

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

    @patch("sync.state", return_value={"Benchmark": {"version":"0.0.5","review_hold":"pending"},
                                       "DriversGet": {"version":"0.0.1"}})
    def test_scoped_hold(self, _):
        latest = {"Benchmark":release("0.0.7"),"DriversGet":release("0.1.2")}
        self.assertEqual(list(sync.changes("chocolatey", latest)), ["DriversGet"])
        self.assertEqual(list(sync.changes("chocolatey", latest, True)), ["Benchmark", "DriversGet"])

    @patch("sync.gh")
    def test_prepared_branch(self, api):
        from pathlib import Path
        import base64
        import tempfile
        old = {"version":"0.0.1","pr":1,"prepared":{"version":"0.1.2","head":"abc"}}
        pr = {"head":{"repo":{"full_name":sync.FORK}}, "base":{"ref":"master"},
              "state":"closed","merged":True}
        with tempfile.TemporaryDirectory() as root, patch("sync.OUT", Path(root)):
            folder = Path(root)/"winget"/"DriversGet"
            folder.mkdir(parents=True)
            diff = []
            for name in ("a.yaml","b.yaml","c.yaml"):
                (folder/name).write_bytes(b"ok")
                diff.append({"filename":"manifests/g/Gorstaks/DriversGet/0.1.2/"+name,"status":"added"})
            checks = [pr, {"object":{"sha":"abc"}}, {"ahead_by":1,"files":diff}]
            api.side_effect = checks + [{"content":base64.b64encode(b"bad")}]
            with self.assertRaisesRegex(ValueError, "content differs"):
                sync.submit_winget("DriversGet",old,"0.1.2")
            checks += [{"content":base64.b64encode(b"ok")}]*3
            api.side_effect = checks + [[],{"number":42}]
            self.assertEqual(sync.submit_winget("DriversGet",old,"0.1.2")["pr"],42)
            self.assertTrue(api.call_args.kwargs["write"])
            api.side_effect = checks + [[{"number":42,"head":{"sha":"abc"},"state":"open","base":{"ref":"master"}}]]
            self.assertEqual(sync.submit_winget("DriversGet",old,"0.1.2")["pr"],42)
            self.assertFalse(api.call_args.kwargs.get("write"))
