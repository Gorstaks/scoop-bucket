# Gorstaks Scoop bucket

This bucket contains installation instructions for Scoop. Each package downloads a separate application. Review its permissions and side effects before installing.

Install [Scoop](https://scoop.sh) and Git, then run in PowerShell.

```powershell
scoop bucket add gorstaks https://github.com/Gorstaks/scoop-bucket
scoop install gorstaks/gcenter
```

| Package | Application |
| --- | --- |
| `gorstaks/gcenter` | [GCenter](https://github.com/Gorstaks/GCenter) |
| `gorstaks/benchmark` | [Benchmark](https://github.com/Gorstaks/Benchmark) |
| `gorstaks/harmony` | [Harmony](https://github.com/Gorstaks/Harmony) |
| `gorstaks/driversget` | [DriversGet](https://github.com/Gorstaks/DriversGet) |
| `gorstaks/gide` | [GIDE](https://github.com/Gorstaks/GIDE) |
| `gorstaks/gbrowser` | [GBrowser](https://github.com/Gorstaks/GBrowser) |
| `gorstaks/ceprkac` | [Ceprkac](https://github.com/Gorstaks/Ceprkac) |
| `gorstaks/gtalk` | [GTalk](https://github.com/Gorstaks/GTalk) |
| `gorstaks/behavedr` | [Behavedr](https://github.com/Gorstaks/Behavedr) |
| `gorstaks/ftts` | [Football Tactics Test Sim](https://github.com/Gorstaks/FTTS) |
| `gorstaks/gnyida-diagnostics` | [Gnyida Diagnostics CLI](https://github.com/Gorstaks/Gnyida) |

Install the standalone diagnostics tool with `scoop install gorstaks/gnyida-diagnostics`. Run `gnyida-diagnostics verify-pack DIRECTORY` to check an evidence pack. This package does not install the Gnyida service.

Install FTTS with `scoop install gorstaks/ftts`. Open **Football Tactics Test Sim** from the Start menu to use it locally in your default browser.

Run `scoop update` followed by `scoop update gcenter` to upgrade. Exit tray apps first. Use one update mechanism per app and leave GCenter automatic updates disabled for Scoop-managed copies. Remove with `scoop uninstall gcenter`.

Packages use SHA-256 hashes of upstream GitHub releases. The binaries are unsigned. Respect Windows security warnings. Use Windows x64 with .NET Framework 4.8 and WebView2 for the full selection. Scoop extracts installer files without running setup. GTalk does not add firewall rules, GIDE skips shell integration, and Behavedr uses the portable archive without registering a service. GTalk uses release tag 0.0.1 for Windows build 0.1.0. Benchmark's command is `gorstak-benchmark`.

Each application retains its upstream license.

## Automatic package updates

[Sync release packages](https://github.com/Gorstaks/scoop-bucket/actions/workflows/publish.yml) checks the latest stable GitHub release for each tracked project at 13 and 43 minutes past each hour UTC. Runs can be delayed. Publish a higher `vX.Y.Z` release with the existing asset names and layout. If several releases land between checks, only the latest is considered. Drafts, previews and downgrades are excluded.

* **Scoop** checks release hashes and runs installation tests before committing manifests to main with the built-in token. It does not launch the apps.
* **WinGet** runs `winget validate`, updates the existing submission branch in Gorstaks/winget-pkgs or opens a new PR after a merge. A changed branch or a closed, unmerged PR needs review.
* **Chocolatey** embeds the verified release files, packs the reviewed templates and checks the archive before uploading. GCenter stays at 0.9.3 until upstream exceeds that version.

Submission does not guarantee catalog approval. Hashes check that downloaded files match GitHub's release metadata. They do not establish that a binary is safe. Review template changes when installers, switches, dependencies or licenses change.

### Enable submissions

In [Actions secrets](https://github.com/Gorstaks/scoop-bucket/settings/secrets/actions), add `WINGET_TOKEN` for the fork and Microsoft PRs (a classic GitHub token with public_repo access) and `CHOCOLATEY_API_KEY` from the Chocolatey publisher account. Or run the following locally with an authenticated GitHub CLI and enter each secret at its prompt.

```powershell
gh secret set WINGET_TOKEN --repo Gorstaks/scoop-bucket
gh secret set CHOCOLATEY_API_KEY --repo Gorstaks/scoop-bucket
```

Missing keys skip the affected channel. Adding a key enables pending submissions on the next scheduled check. Use **Run workflow** on main with the defaults for a read-only check, or select **publish** to check for updates immediately.

After a Chocolatey push error, check the submission status and rate limits before selecting both **publish** and **resume_chocolatey**. If an upload or PR succeeded but its tracking commit failed, reconcile the version and PR details on main before retrying. Remove `automation/chocolatey.hold` after manual reconciliation if nothing remains to retry.

Only existing listings are tracked. To onboard a project, add its Scoop manifest under `bucket/`, its WinGet submission number, commit SHA and version in [winget.json](automation/winget.json), or its reviewed Chocolatey templates and last submitted version in [chocolatey.json](automation/chocolatey.json). Check asset naming in [sync.py](automation/sync.py) and run verification before enabling uploads.

## Legal disclaimer

Manifests point to third-party downloads and may run installation scripts. Review the source, checksum, scripts and license for each package. Inclusion does not guarantee safety or compatibility.

This project is provided as is. To the extent permitted by law, the authors and contributors disclaim warranties and liability for harm arising from its use. This notice does not change any applicable license or limit rights that the law protects.

### Publication recovery

A Chocolatey entry with `review_hold` remains available for local verification. Publishing skips it until the moderation issue is resolved and the field is removed. Benchmark 0.0.5 needs vendor review and a moderator rescan. The attempted 0.0.6 upload returned 403. Verify account permissions if another upload fails.

A WinGet entry with `prepared` points to a single existing fork commit. Before opening a pull request, the workflow checks its parent history, changed paths and contents against freshly validated manifests. Successful submission replaces the entry with the version, PR and commit. If the branch changes, review it manually.
