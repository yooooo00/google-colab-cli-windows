# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Cross-platform and native Windows compatibility regression tests."""

import io
import os
import signal
import sys
from unittest.mock import MagicMock, patch

import pytest
from prompt_toolkit.input import DummyInput
from prompt_toolkit.output import DummyOutput
from typer.testing import CliRunner

from colab_cli import auto_update
from colab_cli.cli import app
from colab_cli.commands import automation, ssh
from colab_cli.repl import ColabREPL, NoConsoleScreenBufferError
from colab_cli.state import SessionState, StateStore
from colab_cli.utils import get_websocket_proxy_kwargs

runner = CliRunner()


def test_repl_falls_back_to_dummy_io_on_no_console_buffer(mocker):
    """Headless / piped Windows environments should fall back to DummyInput/DummyOutput."""
    calls = []

    def fake_prompt_session(**kwargs):
        calls.append(kwargs)
        if "output" not in kwargs:
            raise NoConsoleScreenBufferError()
        return MagicMock()

    mocker.patch("colab_cli.repl.PromptSession", side_effect=fake_prompt_session)

    repl_inst = ColabREPL(MagicMock())

    assert len(calls) == 2
    assert isinstance(calls[1]["input"], DummyInput)
    assert isinstance(calls[1]["output"], DummyOutput)
    assert repl_inst.session is not None


def test_state_store_utf8_roundtrip(tmp_path):
    """Session state JSON must read and write UTF-8 regardless of OS codepage."""
    store = StateStore(str(tmp_path / "sessions.json"))
    sess = SessionState(
        name="中文会话",
        token="tok",
        url="https://example.com",
        endpoint="ep-1",
        last_execution=("脚本.py", "标题", "2026-11-27 12:00:00"),
    )
    store.add(sess)

    loaded = store.get("中文会话")
    assert loaded is not None
    assert loaded.name == "中文会话"
    assert loaded.last_execution == ("脚本.py", "标题", "2026-11-27 12:00:00")


def test_edit_does_not_hold_open_file_handle_during_download_and_edit(
    mock_common_state, mocker
):
    """`colab edit` must release handles so Windows editors/downloads don't hit WinError 32."""
    mock_session = MagicMock()
    mock_common_state.store.get.return_value = mock_session
    mock_common_state.resolve_session.return_value = "s1"

    contents = MagicMock()

    def fake_download(remote_path, local_path):
        # On Windows, opening with exclusive rename/write fails if the caller
        # holds an open NamedTemporaryFile handle.
        with open(local_path, "w", encoding="utf-8") as f:
            f.write("original\n")

    contents.download.side_effect = fake_download
    mocker.patch("colab_cli.commands.files.ContentsClient", return_value=contents)

    def fake_edit(filename, **kwargs):
        assert not os.path.isabs(filename) or os.path.exists(filename)
        with open(filename, "a", encoding="utf-8") as f:
            f.write("edited\n")

    mocker.patch("click.edit", side_effect=fake_edit)

    result = runner.invoke(app, ["edit", "-s", "s1", "notes.txt"])
    assert result.exit_code == 0, result.output
    contents.upload.assert_called_once()
    assert "Edited and uploaded 'notes.txt'" in result.output


def test_auto_update_detects_windows_uv_tools_path(monkeypatch):
    """Windows backslash uv tool paths must be recognized as uv tool installs."""
    win_uv_exe = (
        r"C:\Users\A\AppData\Roaming\uv\tools\google-colab-cli\Scripts\python.exe"
    )
    monkeypatch.setattr(sys, "executable", win_uv_exe)

    assert auto_update._is_uv_tool_install(win_uv_exe) is True
    assert auto_update._get_install_command() == "uv tool install -U google-colab-cli"


def test_get_websocket_proxy_kwargs(monkeypatch):
    """Proxy env vars map to websocket-client kwargs while respecting NO_PROXY."""
    for k in (
        "http_proxy",
        "HTTP_PROXY",
        "https_proxy",
        "HTTPS_PROXY",
        "no_proxy",
        "NO_PROXY",
    ):
        monkeypatch.delenv(k, raising=False)

    assert get_websocket_proxy_kwargs("wss://colab.example.com/ssh") == {}

    monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:7890")
    assert get_websocket_proxy_kwargs("wss://colab.example.com/ssh") == {
        "http_proxy_host": "127.0.0.1",
        "http_proxy_port": 7890,
        "proxy_type": "http",
    }

    monkeypatch.setenv("HTTPS_PROXY", "socks5h://user:p%40ss@127.0.0.1:1080")
    monkeypatch.setenv("NO_PROXY", "localhost,127.0.0.1")
    assert get_websocket_proxy_kwargs("wss://colab.example.com/ssh") == {
        "http_proxy_host": "127.0.0.1",
        "http_proxy_port": 1080,
        "proxy_type": "socks5h",
        "http_proxy_auth": ("user", "p@ss"),
        "http_no_proxy": ["localhost", "127.0.0.1"],
    }
    assert get_websocket_proxy_kwargs("wss://localhost/ssh") == {}


def test_ssh_installs_sigbreak_when_present(monkeypatch):
    """Windows SIGBREAK should be registered for `--rm` cleanup if available."""
    registered = []
    monkeypatch.setattr(signal, "SIGBREAK", 21, raising=False)
    monkeypatch.setattr(
        ssh.signal, "signal", lambda sig, handler: registered.append(sig)
    )

    ssh._install_rm_signal_handlers(lambda: None)
    assert 21 in registered


def test_ssh_missing_binary_exits_with_helpful_message(monkeypatch):
    """Missing `ssh` executable produces a clear error instead of a raw traceback."""
    monkeypatch.setattr(
        ssh.subprocess, "call", MagicMock(side_effect=FileNotFoundError("ssh"))
    )
    sess = SessionState(name="s1", token="t", url="https://u", endpoint="e")

    with pytest.raises(ssh.typer.Exit) as exc:
        ssh._run_interactive_ssh(sess, None)
    assert exc.value.exit_code == 1


def test_automation_drivefs_uses_conin_on_windows(monkeypatch, mock_common_state):
    """On Windows, drivefs auth prompt should try CONIN$ before falling back to stdin."""
    opened_paths = []
    original_open = open

    def fake_open(path, *args, **kwargs):
        opened_paths.append(path)
        if path == "CONIN$":
            return io.StringIO("\n")
        return original_open(path, *args, **kwargs)

    mock_session = SessionState(name="s1", token="t", url="https://u", endpoint="e")
    mock_common_state.store.get.return_value = mock_session
    mock_common_state.resolve_session.return_value = "s1"

    fake_creds = MagicMock()
    get_resp = MagicMock(status_code=200, response=None, text='{"token": "tok"}')
    dry_resp = MagicMock(
        status_code=200,
        response=None,
        text='{"success": false, "unauthorized_redirect_uri": "https://auth.example"}',
    )
    prop_resp = MagicMock(status_code=200, response=None, text="{}")
    fake_creds.request.side_effect = [get_resp, dry_resp, prop_resp]

    fake_runtime = MagicMock()

    def fake_execute(code, **kwargs):
        msg = {
            "metadata": {"colab_msg_id": "m1"},
            "content": {"request": {"authType": "dfs_ephemeral"}},
        }
        wsclient = MagicMock()
        assert fake_runtime.colab_request_hook(msg, wsclient) is True
        return []

    fake_runtime.execute_code.side_effect = fake_execute

    monkeypatch.setattr(automation.sys, "platform", "win32")
    monkeypatch.setattr(
        automation, "ColabRuntime", MagicMock(return_value=fake_runtime)
    )
    monkeypatch.setattr(
        automation, "get_credentials", MagicMock(return_value=fake_creds)
    )
    monkeypatch.setattr(
        automation, "open_url_in_browser", MagicMock(return_value=False)
    )
    with patch("builtins.open", side_effect=fake_open):
        automation.run_automation("s1", "drivemount", "drive.mount('/content/drive')")

    assert "CONIN$" in opened_paths
