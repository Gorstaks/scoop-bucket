"""Run from the root of Gorstaks/scoop-bucket. Only trusted main may publish."""
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path("automation")
OUT = Path("staging")
BUCKET = "Gorstaks/scoop-bucket"
FORK = "Gorstaks/winget-pkgs"
UPSTREAM = "microsoft/winget-pkgs"
CHANNELS = ("scoop", "winget", "chocolatey")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump(data):
    return json.dumps(data, indent=4, ensure_ascii=False) + "\n"


def gh(path, data=None, method="POST", write=False):
    # gh handles API auth. Never put tokens on command lines or follow asset URLs with auth.
    env = dict(os.environ)
    if write:
        env["GH_TOKEN"] = env["WINGET_TOKEN"]
    env.pop("WINGET_TOKEN", None)
    env.pop("CHOCOLATEY_API_KEY", None)
    cmd = ["gh", "api", path]
    if data is not None:
        cmd += ["--method", method, "--input", "-"]
    raw = subprocess.check_output(cmd, input=json.dumps(data).encode() if data is not None else None, env=env)
    return json.loads(raw)


def version(s):
    require(re.fullmatch(r"(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}", s, re.ASCII), "Expected X.Y.Z")
    return tuple(map(int, s.split(".")))


def repo(name):
    return "Gnyida" if name == "GnyidaDiagnostics" else name


def releases():
    return {name: gh(f"repos/Gorstaks/{name}/releases/latest")
            for name in sorted({repo(n) for channel in CHANNELS for n in state(channel)})}


def release_version(r):
    require(not r["draft"] and not r["prerelease"], "Stable releases only")
    v = r["tag_name"].removeprefix("v")
    version(v)
    require(r["tag_name"] == "v" + v, "Unexpected release tag")
    return v


def scoop_files():
    return {("GnyidaDiagnostics" if p.stem == "gnyida-diagnostics" else read(p)["homepage"].split("/")[-1]): p
            for p in Path("bucket").glob("*.json")}


def state(channel):
    if channel == "scoop":
        return {name: {"version": read(path)["version"]} for name, path in scoop_files().items()}
    return read(ROOT / (channel + ".json"))


def target(channel, app, r):
    v = release_version(r)
    # GTalk's initial tag is different from the installer version.
    return "0.1.0" if channel == "winget" and app == "GTalk" and v == "0.0.1" else v


def changes(channel, latest, verify=False):
    for app, old in state(channel).items():
        if channel == "chocolatey" and not verify and old.get("review_hold"):
            summary(f"Chocolatey {app} paused: {old['review_hold']}")
            continue
        v = target(channel, app, latest[repo(app)])
        if version(v) < version(old["version"]):
            print(f"{channel}: {app} {v} below {old['version']}, downgrade skipped")
        elif verify or version(v) > version(old["version"]):
            yield app


def summary(line):
    print(line, flush=True)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            print("- " + line, file=f)


def cooling_down():
    after = os.getenv("CHOCOLATEY_RETRY_AFTER")
    return bool(after and datetime.now(timezone.utc) < datetime.fromisoformat(after))


def plan():
    latest = releases()
    verify = os.getenv("VERIFY") == "true"
    jobs = []
    for channel in CHANNELS:
        try:
            due = list(changes(channel, latest, verify))
        except ValueError as e:
            summary(f"{channel}: {e}")
            jobs.append(channel)
            continue
        if not due:
            summary(f"{channel}: no newer release")
            continue
        if channel == "chocolatey" and not verify and cooling_down():
            summary("Chocolatey pending until " + os.environ["CHOCOLATEY_RETRY_AFTER"])
            continue
        if not verify and channel != "scoop" and os.getenv(channel.upper() + "_READY") != "true":
            summary(f"{channel}: waiting for repository secret. Pending: {', '.join(due)}")
            continue
        if channel == "chocolatey" and not verify and (ROOT / "chocolatey.hold").exists() and os.getenv("RESUME") != "true":
            summary("Chocolatey paused after a push error. Check the last run before resuming.")
            continue
        jobs.append(channel)
        summary(f"{channel}: {', '.join(due)}")
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            print("channels=" + json.dumps(jobs), file=f)


def asset(app, r, name):
    v = release_version(r)
    require(re.fullmatch(r"[a-zA-Z0-9._+-]+", name) and not name.startswith("."), "Unsafe asset name")
    url = f"https://github.com/Gorstaks/{repo(app)}/releases/download/v{v}/{name}"
    matches = [a for a in r["assets"] if a["name"] == name and a["browser_download_url"] == url]
    require(len(matches) == 1, f"Missing expected asset {name}")
    a = matches[0]
    digest = (a["digest"] or "").removeprefix("sha256:")
    require(re.fullmatch("[a-f0-9]{64}", digest) and 0 < a["size"] < 1024**3, "Missing digest or invalid size")
    file = OUT / "downloads" / app / name
    file.parent.mkdir(parents=True, exist_ok=True)
    if not file.exists():
        with urllib.request.urlopen(url, timeout=120) as response, file.open("xb") as f:
            shutil.copyfileobj(response, f)
    require(file.stat().st_size == a["size"] and hashlib.sha256(file.read_bytes()).hexdigest() == digest,
            f"Release hash mismatch for {name}")
    return file, url, digest


def scoop(app, r):
    path = scoop_files()[app]
    m = read(path)
    v = release_version(r)
    data = m.get("architecture", {}).get("64bit", m)
    multi = isinstance(data["url"], list)
    urls = data["url"] if multi else [data["url"]]
    files = [asset(app, r, url.split("/")[-1].replace(m["version"], v)) for url in urls]
    for key, index in (("url", 1), ("hash", 2)):
        values = [f[index] for f in files]
        value = values if multi else values[0]
        if v == m["version"]:
            require(data[key] == value, f"{app} changed without a new tag")
        data[key] = value
    if m['version'] == v:
        return
    m["version"] = v
    path.write_text(dump(m), encoding="utf-8")


def chocolatey(app, r):
    v = release_version(r)
    package = "gorstaks-" + app.lower()
    src = ROOT / "chocolatey" / app
    folder = OUT / "chocolatey" / app
    tools = folder / "tools"
    tools.mkdir(parents=True)
    for template in src.rglob("*"):
        if template.is_file():
            text = template.read_text(encoding="utf-8-sig").replace("@VERSION@", v)
            (folder / template.relative_to(src)).write_text(text, encoding="utf-8")
    names = [f"GnyidaSetup-{v}.exe" if app == "Gnyida" else app + ".exe"]
    if app == "DriversGet":
        names.append("DriversGet.exe.config")
    notes = ["Unmodified publisher release assets. Verify with Get-FileHash -Algorithm SHA256."]
    for name in names:
        file, url, sha = asset(app, r, name)
        shutil.copyfile(file, tools / name)
        notes += ["Download: " + url, "SHA256: " + sha]
    (tools / (names[0] + ".ignore")).touch()
    (tools / "VERIFICATION.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    if app in ("DriversGet", "Harmony") and v == "0.0.1":
        shutil.copyfile(ROOT / "licenses" / (app + "-0.0.1.txt"), tools / "LICENSE.txt")
    else:
        license_file = gh(f"repos/Gorstaks/{app}/contents/LICENSE?ref=v{v}")
        (tools / "LICENSE.txt").write_bytes(base64.b64decode(license_file["content"]))
    subprocess.run(["choco", "pack", package + ".nuspec", "--no-progress"], cwd=folder, check=True)
    with zipfile.ZipFile(folder / f"{package}.{v}.nupkg") as z:
        for path in tools.iterdir():
            require(z.read("tools/" + path.name) == path.read_bytes(), "Package content mismatch")


def installer_name(app, prior, prev, tag):
    if app == "DriversGet" and prior == "DriversGet.zip" and version(tag) >= version("0.1.2"):
        return "DriversGet-net48.zip"
    return prior.replace(prev, tag)


def winget(app, r):
    old = state("winget")[app]
    v = target("winget", app, r)
    tag = release_version(r)
    package = "Gorstaks." + app
    folder = OUT / "winget" / app
    folder.mkdir(parents=True)
    prev = old["version"]
    for suffix in ("", ".installer", ".locale.en-US"):
        name = package + suffix + ".yaml"
        file = f"manifests/g/Gorstaks/{app}/{prev}/{name}"
        raw = gh(f"repos/{FORK}/contents/{file}?ref={old['head']}")
        text = base64.b64decode(raw["content"]).decode("utf-8-sig")
        require(f"PackageIdentifier: {package}\n" in text.replace("\r\n", "\n") and
                f"PackageVersion: {prev}" in text, "Unexpected WinGet template")
        text = text.replace("PackageVersion: " + prev, "PackageVersion: " + v)
        text = text.replace("/releases/tag/v" + prev, "/releases/tag/v" + tag)
        if suffix == ".installer":
            urls = set(re.findall(r"InstallerUrl: (\S+)", text))
            require(len(urls) == 1, "Review multi-asset manifest")
            url = urls.pop()
            path, new_url, digest = asset(app, r, installer_name(app, url.split("/")[-1], prev, tag))
            if app == "DriversGet":
                with zipfile.ZipFile(path) as archive:
                    require(sorted(archive.namelist()) == ["DriversGet.exe", "DriversGet.exe.config"],
                            "Unexpected DriversGet archive members")
                    for member in archive.namelist():
                        _, _, sha = asset(app, r, member)
                        require(hashlib.sha256(archive.read(member)).hexdigest() == sha,
                                "DriversGet archive differs from release files")
            if v == prev:
                require(url == new_url and set(re.findall(r"InstallerSha256: (\w+)", text.lower(), re.I)) == {digest},
                        "Unversioned WinGet asset change")
            text = text.replace(url, new_url)
            text = re.sub(r"InstallerSha256: [a-fA-F0-9]{64}", "InstallerSha256: " + digest.upper(), text)
            if path.suffix.lower() == ".zip":
                with zipfile.ZipFile(path) as z:
                    for nested in re.findall(r"RelativeFilePath: (\S+)", text):
                        require(nested in z.namelist(), f"Missing {nested}")
        (folder / name).write_bytes(text.encode())
    subprocess.run(["winget", "validate", "--manifest", str(folder), "--disable-interactivity"], check=True)


def guard():
    require(os.getenv("GITHUB_REPOSITORY") == BUCKET and os.getenv("GITHUB_REF") == "refs/heads/main"
            and os.getenv("GITHUB_EVENT_NAME") in {"schedule", "workflow_dispatch", "repository_dispatch"}
            and os.getenv("VERIFY") == "false", "Publishing disabled")


def commit(repository, branch, expected, message, files, delete=()):
    changeset = {"additions": [{"path": p, "contents": base64.b64encode(b).decode()} for p, b in files.items()],
                 "deletions": [{"path": p} for p in delete]}
    args = {"branch": {"repositoryNameWithOwner": repository, "branchName": branch},
            "expectedHeadOid": expected, "message": {"headline": message}, "fileChanges": changeset}
    mutation = "mutation($input:CreateCommitOnBranchInput!){createCommitOnBranch(input:$input){commit{oid}}}"
    result = gh("graphql", {"query": mutation, "variables": {"input": args}}, write=repository == FORK)
    return result["data"]["createCommitOnBranch"]["commit"]["oid"]


def submit_winget(app, old, v):
    package = "Gorstaks." + app
    base = f"manifests/g/Gorstaks/{app}/"
    root = f"repos/{UPSTREAM}"
    pulls = root + "/pulls"
    pr = gh(f"{pulls}/{old['pr']}")
    require(pr["head"]["repo"]["full_name"] == FORK and pr["base"]["ref"] == "master",
            "Wrong fork or target")
    files = {base + v + "/" + f.name: f.read_bytes() for f in (OUT / "winget" / app).glob("*.yaml")}
    require(len(files) == 3, "Incomplete WinGet package")
    title = f"New version: {package} version {v}"
    if pr["state"] == "open":
        branch = pr["head"]["ref"]
        require(branch.startswith(("new-" + app + "-", "release-" + app + "-")) and
                pr["head"]["sha"] == old["head"], "PR changed, reconcile manually")
        previous = [base + old["version"] + "/" + Path(p).name for p in files]
        paths = gh(f"{pulls}/{old['pr']}/files")
        require(sorted(previous) == sorted(p["filename"] for p in paths) and
                all(p["status"] == "added" for p in paths), "Unexpected PR diff")
        oid = commit(FORK, branch, old["head"], title, files, previous)
        edit = {key: (pr[key] or "").replace(old["version"], v) for key in ("title", "body")}
        gh(f"{pulls}/{old['pr']}", edit, method="PATCH", write=True)
        return {"version": v, "pr": old["pr"], "head": oid}
    require(pr["merged"], "PR closed without merge, review before resubmission")
    branch = f"release-{app}-{v}"
    pending = old.get("prepared")
    if pending:
        require(pending["version"] == v, "Prepared submission is stale")
        oid = pending["head"]
        require(gh(f"repos/{FORK}/git/ref/heads/{branch}")["object"]["sha"] == oid,
                "Prepared branch changed")
        compare = gh(f"{root}/compare/master...{oid}")
        diff = compare["files"]
        require(compare["ahead_by"] == 1 and sorted(p["filename"] for p in diff) == sorted(files)
                and all(p["status"] == "added" for p in diff), "Unexpected prepared diff")
        for path, content in files.items():
            raw = gh(f"repos/{FORK}/contents/{path}?ref={oid}")
            require(base64.b64decode(raw["content"]) == content, "Prepared content differs")
        existing = gh(f"{pulls}?head=Gorstaks:{branch}&state=all")
        if existing:
            require(len(existing) == 1 and existing[0]["head"]["sha"] == oid
                    and existing[0]["base"]["ref"] == "master"
                    and (existing[0]["state"] == "open" or existing[0]["merged_at"]),
                    "Review existing submission")
            return {"version": v, "pr": existing[0]["number"], "head": oid}
    else:
        parent = gh(root + "/git/ref/heads/master")["object"]["sha"]
        gh(f"repos/{FORK}/git/refs", {"ref": "refs/heads/" + branch, "sha": parent}, write=True)
        oid = commit(FORK, branch, parent, title, files)
    data = {"base": "master", "head": "Gorstaks:" + branch, "title": title,
            "body": f"Updates {package} to {v}. Verified the release SHA-256 and ran winget validate."}
    created = gh(pulls, data, write=True)
    return {"version": v, "pr": created["number"], "head": oid}


def prepare(channel):
    latest = releases()
    due = list(changes(channel, latest, os.environ["VERIFY"] == "true"))
    plan_data = {}
    failed = []
    OUT.mkdir(exist_ok=True)
    for app in due:
        try:
            r = latest[repo(app)]
            {"scoop": scoop, "winget": winget, "chocolatey": chocolatey}[channel](app, r)
            v = target(channel, app, r)
            summary(f"Verified {app} {v} for {channel}")
            plan_data[app] = v
        except Exception as e:
            summary(f"{channel}: {app} failed validation: {e}")
            failed.append(app)
    (OUT / "plan.json").write_text(dump(plan_data), encoding="utf-8")
    if failed:
        (OUT / "failed").write_text(", ".join(failed))


def publish(channel):
    guard()
    if channel == "chocolatey":
        require(not cooling_down(), "Respect Chocolatey retry interval")
    items = read(OUT / "plan.json")
    if not items:
        return
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    require(head == gh(f"repos/{BUCKET}/git/ref/heads/main")["object"]["sha"], "Main changed")
    if channel == "scoop":
        updates = {scoop_files()[n].as_posix(): scoop_files()[n].read_bytes() for n in items}
        commit(BUCKET, "main", head, "Update Scoop packages: " + ", ".join(items), updates)
        return
    ledger = ROOT / (channel + ".json")
    entries = read(ledger)
    hold = ROOT / "chocolatey.hold"
    if channel == "chocolatey" and hold.exists():
        require(os.getenv("RESUME") == "true", "Chocolatey paused")
    errors = []
    for app, v in items.items():
        try:
            require(version(v) > version(entries[app]["version"]), "Refusing downgrade or duplicate")
            if channel == "winget":
                entries[app] = submit_winget(app, entries[app], v)
                summary(f"{app} {v} submitted to WinGet PR #{entries[app]['pr']}")
            else:
                require(not entries[app].get("review_hold"), "Package awaiting moderator review")
                pkg = OUT / channel / app / f"gorstaks-{app.lower()}.{v}.nupkg"
                key = os.environ["CHOCOLATEY_API_KEY"]
                require(key and pkg.is_file(), "Missing API key or package")
                result = subprocess.run(["choco", "push", str(pkg), "--source=https://push.chocolatey.org/",
                                         "--api-key=" + key, "--no-progress"], check=False)
                require(result.returncode == 0, "Chocolatey push failed")
                entries[app]["version"] = v
                summary(f"Submitted {app} {v} for Chocolatey moderation")
            head = commit(BUCKET, "main", head, f"Record {channel} submission for {app} {v}",
                          {ledger.as_posix(): dump(entries).encode()})
        except Exception as e:
            errors.append(app)
            summary(f"Check {app} {v} submission before retrying ({type(e).__name__})")
            if channel == "chocolatey":
                if not hold.exists():
                    commit(BUCKET, "main", head, "Pause Chocolatey uploads pending review",
                           {hold.as_posix(): f"Check {app} {v} in run {os.environ['GITHUB_RUN_ID']}\n".encode()})
                break
    if channel == "chocolatey" and not errors and hold.exists():
        commit(BUCKET, "main", head, "Resume Chocolatey after successful retry", {}, [hold.as_posix()])
    require(not errors, "Submission failures: " + ", ".join(errors))


if __name__ == "__main__":
    if sys.argv[1] == "plan":
        plan()
    else:
        channel = sys.argv[2]
        require(channel in CHANNELS, "Unknown channel")
        {"prepare": prepare, "publish": publish}[sys.argv[1]](channel)
