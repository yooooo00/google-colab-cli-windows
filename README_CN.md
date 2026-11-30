# Google Colab CLI for Windows（原生 Windows 适配版）

> **免 WSL、免 Docker，直接在 Windows PowerShell / Windows Terminal 中管理 Google Colab CPU / GPU / TPU 运行时、执行代码、交互式 REPL、SSH 隧道与远程文件编辑。同时完整兼容 Linux 与 macOS。**

[![CI](https://github.com/yooooo00/google-colab-cli-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/yooooo00/google-colab-cli-windows/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/yooooo00/google-colab-cli-windows)](https://github.com/yooooo00/google-colab-cli-windows/releases)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-blue)](https://github.com/yooooo00/google-colab-cli-windows)
[![Python](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue)](https://pyproject.toml)
[![License](https://img.shields.io/badge/license-Apache--2.0-green)](./LICENSE)

[English](./README.md) | **简体中文**

---

## 一键安装

支持通过 [`uv`](https://docs.astral.sh/uv/)（推荐）或 `pip` 直接安装：

```powershell
# 使用 uv（推荐，Windows / Linux / macOS 原生可用）
uv tool install git+https://github.com/yooooo00/google-colab-cli-windows.git

# 使用 pip
pip install git+https://github.com/yooooo00/google-colab-cli-windows.git
```

也可以前往 [GitHub Releases](https://github.com/yooooo00/google-colab-cli-windows/releases) 下载构建好的 `.whl` / `.tar.gz`，或克隆到本地以可编辑模式安装：

```powershell
git clone https://github.com/yooooo00/google-colab-cli-windows.git
cd google-colab-cli-windows
uv tool install --editable .
```

### 代理环境配置（Clash / HTTP / SOCKS5）

国内网络环境下，只需在 PowerShell 中设置 `HTTP_PROXY` / `HTTPS_PROXY`，所有 HTTP API 与 `colab ssh` WebSocket 隧道均会自动走代理：

```powershell
$env:HTTP_PROXY="http://127.0.0.1:7890"
$env:HTTPS_PROXY="http://127.0.0.1:7890"
# 同样支持 SOCKS5 / SOCKS5h（远程 DNS 解析）：
# $env:HTTPS_PROXY="socks5h://127.0.0.1:7890"

colab whoami
```

---

## 为什么选择本版本？（与官方原版 / WSL 对比）

Google 官方仓库 [`googlecolab/google-colab-cli`](https://github.com/googlecolab/google-colab-cli) 明确声明**仅支持 Linux 和 macOS**。在 Windows 11 + Python 3.12 环境下直接运行上游基线测试有 **18 项失败**。本版本针对 Windows 原生环境做了完整适配与三平台 CI 验证：

| 场景 / 功能 | Google 官方原版 | WSL2 方案 | **本版本（原生 Windows）** |
| --- | --- | --- | --- |
| 原生 Windows 运行（免 WSL / Docker） | ❌ 不支持 | ❌ 需开 Linux 子系统 | ✅ **PowerShell / WT 开箱即用** |
| `colab edit` 远程编辑文件 | ❌ `PermissionError`（`WinError 32` 句柄占用） | ✅ 可用 | ✅ **改用独立临时目录，Notepad / VS Code 正常保存上传** |
| `colab repl`（管道 / 无控制台 / Git Bash） | ❌ `NoConsoleScreenBufferError` | ✅ 可用 | ✅ **自动回退 `DummyInput/Output`** |
| `colab drivemount` / `colab auth` 确认提示 | ⚠️ 直接跳过 `/dev/tty` | ✅ 使用 `/dev/tty` | ✅ **优先读取 Windows `CONIN$` 控制台输入** |
| 中文 Windows（GBK 默认编码） | ⚠️ 状态/配置/`exec` 未指定 UTF-8 易乱码 | ✅ 默认 UTF-8 | ✅ **全链路显式 `encoding="utf-8"`** |
| WebSocket 代理（HTTP / SOCKS5 / NO_PROXY） | ⚠️ 缺少 SOCKS5 类型识别与代理回退 | ⚠️ 需额外配置 WSL 网络 | ✅ **完整解析 `HTTP(S)_PROXY` / `socks5h` / `NO_PROXY`** |
| SSH `SIGBREAK` 清理与缺客户端提示 | ⚠️ 缺失 `SIGBREAK` 及友好报错 | ✅ 原生 OpenSSH | ✅ **支持 `SIGBREAK` 自动 `--rm` 清理与安装引导** |
| `colab exec` 执行 `sys.exit(0)` | ❌ 错误返回退出码 `1`（上游 `7370b25` bug） | ❌ 同上游 bug | ✅ **已修复：正常退出码 `0`** |
| Windows `uv tool` 路径识别 | ❌ 硬编码 `/uv/tools/` 无法匹配 `\` | ✅ 可用 | ✅ **兼容 Windows 反斜杠路径** |
| 三平台持续测试保障 | ❌ 仅关注 Linux/macOS | — | ✅ **Win / Linux / macOS × Py 3.12/3.13 共 630 测试全绿** |

---

## 快速上手（PowerShell）

```powershell
# 1. 首次使用查看账号信息（自动打印 OAuth 授权链接，浏览器登录后粘贴授权码即可）
colab whoami

# 2. 创建 T4 GPU 会话
colab new -s dev --gpu T4

# 3. 执行单行代码、本地 Python 脚本或 Jupyter Notebook
'import torch; print(torch.cuda.get_device_name(0))' | colab exec -s dev
colab exec -s dev -f train.py
colab exec -s dev -f experiment.ipynb

# 4. 使用本地编辑器（如 VS Code）直接编辑远程文件
$env:EDITOR = "code --wait"
colab edit -s dev /content/config.yaml

# 5. 释放运行时，停止消耗算力单元
colab stop -s dev
```

### 一次性临时任务（`colab run`）

自动申请 GPU -> 上传并运行本地脚本（支持传参）-> 完成后自动销毁实例：

```powershell
colab run --gpu T4 train.py --epochs 5 --lr 1e-4
```

### VS Code / Cursor Remote-SSH 直连 Colab（Windows）

确保已启用 Windows 系统自带的 **OpenSSH 客户端**，且 `%USERPROFILE%\.ssh\` 下有 `id_ed25519` 或 `id_ecdsa` 密钥后，在 `%USERPROFILE%\.ssh\config` 添加：

```sshconfig
Host colab-gpu
    HostName colab-runtime
    User root
    ProxyCommand colab ssh --proxy-mode -s my-gpu --gpu T4
    StrictHostKeyChecking no
    UserKnownHostsFile NUL
```

之后即可在终端执行 `ssh colab-gpu`，或在 VS Code / Cursor 中选择 **Remote-SSH: Connect to Host -> `colab-gpu`** 远程开发（若在 `ProxyCommand` 末尾加上 `--rm`，断开 SSH 时会自动销毁云端 VM）。

---

## 常用命令速查

使用 `colab <命令> --help` 查看完整参数说明：

| 分类 | 命令 | 说明 |
| --- | --- | --- |
| **会话管理** | `colab new [-s NAME] [--gpu GPU] [--tpu TPU] [--high-mem]` | 创建 CPU / GPU（T4, L4, G4, H100, A100）/ TPU（v5e1, v6e1）运行时 |
| | `colab sessions` / `colab status` | 查看当前活跃会话与硬件状态 |
| | `colab restart-kernel` / `colab stop [--all]` | 重启内核 / 停止并释放指定或全部会话 |
| | `colab url [-s NAME] [--open]` | 打印或用浏览器打开会话链接 |
| **代码执行** | `colab run [OPTIONS] SCRIPT [ARGS...]` | 申请临时 VM 执行脚本并自动释放 |
| | `colab exec [-s NAME] [-f FILE] [--env K=V]` | 从 `stdin`、`.py` 或 `.ipynb` 执行代码 |
| | `colab repl [-s NAME]` | 启动交互式远程 Python REPL |
| | `colab ssh [-s NAME] [--proxy-mode] [-- CMD]` | 打开交互式 SSH、执行单次命令或作为 `ProxyCommand` |
| **文件管理** | `colab ls` / `upload` / `download` / `rm` / `edit` | 浏览、上传、下载、删除与就地编辑远程文件 |
| **自动化与工具** | `colab drivemount` / `colab install` | 挂载 Google Drive / 使用 `uv` 或 `pip` 装包 |
| | `colab log [-o FILE]` / `colab usage` / `colab logout` | 导出历史记录 / 查询算力余额 / 清除本地登录凭证 |

---

## 参与贡献

欢迎提交 Windows 兼容性改进、Issue 或 Pull Request！本地开发环境搭建与测试规范请参阅 [`CONTRIBUTING.md`](./CONTRIBUTING.md)。

---

## 上游致谢与开源协议

本项目基于 Google 官方 [`googlecolab/google-colab-cli`](https://github.com/googlecolab/google-colab-cli)（Copyright 2026 Google LLC）进行 Windows 原生适配与增强，遵循 [Apache License 2.0](./LICENSE) 开源协议。

使用本工具连接 Google Colab 服务需遵守 Google Colab [服务条款](https://research.google.com/colaboratory/tos_v6.html) 与 [Google 隐私政策](https://policies.google.com/privacy)。
