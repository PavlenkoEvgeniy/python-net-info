import re
from pathlib import Path

from net_info import __author__, __email__, __version__
from net_info.config import config

ROOT = Path(__file__).resolve().parent.parent


def _toml_version() -> str:
    match = re.search(
        r'^version\s*=\s*"([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M
    )
    assert match is not None
    return match.group(1)


def test_version_is_consistent():
    assert __version__ == config.version == _toml_version()


def test_readme_mentions_current_version():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"**Version:** {__version__}" in readme


def test_metadata():
    assert __author__
    assert "@" in __email__
