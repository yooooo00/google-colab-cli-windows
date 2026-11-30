# Google Colab CLI for Windows

> **Native Windows, Linux & macOS support — run Google Colab GPU/TPU runtimes, interactive REPLs, SSH tunnels, and remote scripts directly from PowerShell or Windows Terminal without WSL or Docker.**

[![CI](https://github.com/yooooo00/google-colab-cli-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/yooooo00/google-colab-cli-windows/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/yooooo00/google-colab-cli-windows)](https://github.com/yooooo00/google-colab-cli-windows/releases)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-blue)](https://github.com/yooooo00/google-colab-cli-windows)
[![Python](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue)](https://pyproject.toml)
[![License](https://img.shields.io/badge/license-Apache--2.0-green)](./LICENSE)

**English** | [简体中文](./README_CN.md)

---

## Quick Install

Install in one command on **Windows**, **Linux**, or **macOS** using [`uv`](https://docs.astral.sh/uv/) (recommended) or `pip`:

```powershell
# Using uv (recommended)
uv tool install git+https://github.com/yooooo00/google-colab-cli-windows.git

# Using pip
pip install git+https://github.com/yooooo00/google-colab-cli-windows.git
```

Or download pre-built `.whl` / `.tar.gz` artifacts from [GitHub Releases](https://github.com/yooooo00/google-colab-cli-windows/releases), or install locally in editable mode:

```powershell
git clone https://github.com/yooooo00/google-colab-cli-windows.git
cd google-colab-cli-windows
uv tool install --editable .
```

### Proxy Setup (PowerShell)

If you are behind a local HTTP or SOCKS5 proxy (such as Clash / v2ray on `127.0.0.1:7890`), set `HTTP_PROXY` / `HTTPS_PROXY` before running `colab` — WebSocket connections (`colab ssh`) and HTTP requests automatically route through your proxy:

```powershell
$env:HTTP_PROXY="http://127.0.0.1:7890"
$env:HTTPS_PROXY="http://127.0.0.1:7890"
# SOCKS5 with remote DNS is also supported for SSH WebSockets:
# $env:HTTPS_PROXY="socks5h://127.0.0.1:7890"

colab new --gpu T4
```

---

## Why This Edition? (Upstream vs This Edition vs WSL)

The official [`googlecolab/google-colab-cli`](https://github.com/googlecolab/google-colab-cli) states **Linux & macOS only**. Out of the box on Windows 11 (Python 3.12), the upstream test suite hits **18 failures** across file editing, REPL, help parsing, and exit-code handling.

| Scenario / Feature | Official Upstream | WSL2 Workaround | **This Edition (Native Windows)** |
| --- | --- | --- | --- |
| Native Windows (no WSL / Docker) | ❌ Unsupported | ❌ Needs Linux VM | ✅ **Works natively in PowerShell / WT** |
| `colab edit` (remote file editing) | ❌ `PermissionError` (`WinError 32`) | ✅ Works in Linux | ✅ **Safe `TemporaryDirectory` editing** |
| `colab repl` (piped / headless / Mintty) | ❌ `NoConsoleScreenBufferError` | ✅ Works in Linux | ✅ **Graceful `DummyInput/Output` fallback** |
| `colab drivemount` / `colab auth` prompt | ⚠️ Skips `/dev/tty` directly | ✅ Uses `/dev/tty` | ✅ **Uses Windows `CONIN$` console** |
| Non-UTF-8 Windows locales (GBK / Chinese) | ⚠️ Locale-dependent file I/O | ✅ UTF-8 in Linux | ✅ **Explicit UTF-8 across state, auth & `.py`** |
| `colab ssh` over HTTP / SOCKS5 proxy | ⚠️ Limited SOCKS/fallback handling | ⚠️ Extra WSL bridge | ✅ **Full `HTTP(S)_PROXY` / `socks5h` & `NO_PROXY`** |
| Missing OpenSSH / Ctrl+Break cleanup | ⚠️ Raw traceback / no `SIGBREAK` | ✅ Native `ssh` | ✅ **`SIGBREAK` cleanup & clear SSH hint** |
| `colab exec` with `sys.exit(0)` | ❌ Exits `1` (upstream `7370b25` bug) | ❌ Same upstream bug | ✅ **Fixed: exits `0` cleanly** |
| `uv tool` detection (`\uv\tools\...`) | ❌ Assumes POSIX `/` slashes | ✅ Works in Linux | ✅ **Cross-platform path detection** |
| Automated 3-OS CI verification | ❌ Linux/macOS focused | — | ✅ **630 tests passed on Win / Linux / macOS** |

---

## Quick Start (PowerShell)

```powershell
# 1. Authenticate (opens OAuth URL on first run) & check account
colab whoami

# 2. Spin up a CPU / GPU / TPU runtime
colab new -s dev --gpu T4

# 3. Execute inline Python or local scripts / notebooks
'import torch; print(torch.cuda.get_device_name(0))' | colab exec -s dev
colab exec -s dev -f train.py
colab exec -s dev -f experiment.ipynb

# 4. Edit a remote file in Notepad / VS Code
$env:EDITOR = "code --wait"
colab edit -s dev /content/config.yaml

# 5. Stop and release compute units
colab stop -s dev
```

### One-Shot Ephemeral GPU Job (`colab run`)

Provision a fresh GPU runtime, run a local script with arguments, and automatically tear down the VM when finished:

```powershell
colab run --gpu T4 train.py --epochs 5 --lr 1e-4
```

### VS Code / Cursor Remote-SSH on Windows

Add the following to `%USERPROFILE%\.ssh\config` (requires Windows built-in **OpenSSH Client** and an `ed25519`/`ecdsa` key in `%USERPROFILE%\.ssh\`):

```sshconfig
Host colab-gpu
    HostName colab-runtime
    User root
    ProxyCommand colab ssh --proxy-mode -s my-gpu --gpu T4
    StrictHostKeyChecking no
    UserKnownHostsFile NUL
```

Then connect directly via `ssh colab-gpu` or **Remote-SSH: Connect to Host -> `colab-gpu`** in VS Code / Cursor. Add `--rm` to `ProxyCommand` if you want the VM automatically stopped when SSH disconnects.

---

## Key Features

* **Instant VM Provisioning:** Spin up CPU, GPU (`T4`, `L4`, `G4`, `H100`, `A100`), or TPU (`v5e1`, `v6e1`) runtimes in seconds.
* **Code Execution:** Run local `.py` scripts, `.ipynb` notebooks (outputs saved to `*_output.ipynb`), piped `stdin`, interactive `colab repl`, or ephemeral `colab run` jobs.
* **SSH & IDE Integration:** Interactive shell (`colab ssh`), one-shot remote commands (`colab ssh -- CMD`), and OpenSSH `ProxyCommand` bridge for VS Code / Cursor.
* **File Operations:** `ls`, `upload`, `download`, `rm`, and in-place `edit` via Jupyter Contents API.
* **Workspace Automation:** Mount Google Drive (`colab drivemount`), authenticate GCP (`colab auth`), install packages via `uv`/`pip` (`colab install`), and export history logs (`.ipynb`, `.md`, `.jsonl`).

---

## Command Index

Run `colab <command> --help` for full options and defaults.

### Session Management
| Command | Description |
| --- | --- |
| `colab new [-s NAME] [--gpu GPU] [--tpu TPU] [--high-mem]` | Allocate a new CPU, GPU, or TPU VM runtime |
| `colab sessions` | List active sessions on the backend |
| `colab status [-s NAME]` | Show hardware, machine shape, and metadata for active sessions |
| `colab restart-kernel [-s NAME]` | Restart the active session's Jupyter kernel |
| `colab stop [-s NAME \| --all]` | Terminate a session VM (or all sessions) and release resources |
| `colab url [-s NAME] [--open]` | Print or open a browser URL connecting to the active session |

### Execution
| Command | Description |
| --- | --- |
| `colab run [--gpu GPU] [--tpu TPU] [--high-mem] [--keep] SCRIPT [ARGS...]` | Run a local script on a fresh VM, forward args, then release it |
| `colab exec [-s NAME] [-f FILE] [--env KEY=VALUE] [--output-image PATH]` | Execute Python from `stdin`, `.py`, or `.ipynb` |
| `colab repl [-s NAME] [--output-image PATH]` | Start an interactive Python REPL on the VM |
| `colab ssh [-s NAME] [--proxy-mode] [-i KEY] [--gpu GPU] [--tpu TPU] [--rm] [-- CMD ...]` | Open an SSH shell, run `-- CMD`, or act as an OpenSSH `ProxyCommand` |

### File Operations
| Command | Description |
| --- | --- |
| `colab ls [-s NAME] [PATH]` | List remote files on the VM |
| `colab upload [-s NAME] LOCAL REMOTE` | Upload a local file to the VM |
| `colab download [-s NAME] REMOTE LOCAL` | Download a remote file from the VM |
| `colab rm [-s NAME] PATH` | Delete a remote file |
| `colab edit [-s NAME] PATH` | Edit a remote file in-place using `$EDITOR` |

### Automation & Utilities
| Command | Description |
| --- | --- |
| `colab drivemount [-s NAME] [PATH]` | Mount Google Drive on the VM (default: `/content/drive`) |
| `colab install [-s NAME] [-r FILE \| PKG...]` | Install packages on the VM using `uv` (falls back to `pip`) |
| `colab log [-s NAME] [-n N] [-o FILE]` | View or export session history (`.ipynb`, `.md`, `.txt`, `.jsonl`) |
| `colab usage` | Show compute-unit balance and burn rate |
| `colab pay` | Open the Colab subscription page |
| `colab logout` | Clear cached OAuth2 and runtime tokens |
| `colab version` / `colab update` | Print CLI version or check for updates |

### Global Options & Storage Paths
* `--auth {oauth2,adc}` — Use interactive OAuth2 (`oauth2`, default) or Google Application Default Credentials (`adc`).
* `-c, --client-oauth-config PATH` — Custom OAuth client credentials JSON (default: `~/.colab-cli-oauth-config.json`).
* `--config PATH` — Custom session metadata file (default: `~/.config/colab-cli/sessions.json`).
* Global settings are stored at `~/.config/colab-cli/settings.json` (`%USERPROFILE%\.config\colab-cli\settings.json` on Windows).

---

## Contributing & Testing

Contributions, bug reports, and Windows compatibility improvements are welcome! See [`CONTRIBUTING.md`](./CONTRIBUTING.md) for local setup, `pytest`, and `ruff` instructions.

---

## Upstream Attribution & License

This project is an independent, community-maintained Windows-compatible edition derived from [`googlecolab/google-colab-cli`](https://github.com/googlecolab/google-colab-cli) (Copyright 2026 Google LLC), licensed under the [Apache License 2.0](./LICENSE).

* Original upstream documentation: [`docs/`](./docs/) and [`docs/demos.md`](./docs/demos.md).
* Google Colab [Terms of Service](https://research.google.com/colaboratory/tos_v6.html) and [Google Privacy Policy](https://policies.google.com/privacy) apply when connecting to Google Colab runtimes.
