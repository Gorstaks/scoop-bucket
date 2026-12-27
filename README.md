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

## Legal disclaimer

Manifests point to third-party downloads and may run installation scripts. Review the source, checksum, scripts and license for each package. Inclusion does not guarantee safety or compatibility.

This project is provided as is. To the extent permitted by law, the authors and contributors disclaim warranties and liability for harm arising from its use. This notice does not change any applicable license or limit rights that the law protects.
