# Contributing

Contributions, bug reports, and pull requests are welcome — especially around Windows compatibility, proxy support, terminal UX, and cross-platform test coverage!

## Development Setup

1. Clone the repository and install dependencies with [`uv`](https://docs.astral.sh/uv/):

   ```powershell
   git clone https://github.com/yooooo00/google-colab-cli-windows.git
   cd google-colab-cli-windows
   uv sync --locked
   ```

2. Run the full test suite and linter before opening a PR:

   ```powershell
   uv run pytest -v
   uv run ruff check src tests
   uv run ruff format --check src tests
   ```

3. Please add regression tests in `tests/` (such as `tests/test_windows_compat.py`) for any platform-specific fixes and make sure changes remain compatible with Windows, Linux, and macOS.

## License

By contributing, you agree that your contributions will be licensed under the [Apache License 2.0](./LICENSE).
