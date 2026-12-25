from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Final

import pytest

from skill_files import SKILL, find_bash, shell_environment

SETUP: Final = SKILL.split("## 실행 환경과 기준 위치", 1)[1].split("## 확인 지점", 1)[0]

# mode: (shell lines run before the probe, expected ROOT seen from the working folder, expected IN_REPO)
MODES: Final = {
    "nested": ("", "..", "1"),
    "outside": ("", ".", "0"),
    "missing": ("PATH=''", ".", "0"),
    "error": ("git() { echo 'fatal: bad config' >&2; return 128; }", ".", "0"),
    "warning": ("git() { echo 'warning: noisy' >&2; (cd .. && pwd); }", "..", "1"),
}
DIAGNOSTICS: Final = {"error": "fatal: bad config", "warning": "warning: noisy"}


def root_probe() -> str:
    """Return the first bash block of the environment section."""
    match = re.search(r"^```bash\n(.*?)^```$", SETUP, re.DOTALL | re.MULTILINE)
    assert match is not None, "probe block not found"
    return match.group(1)


def test_root_probe_has_no_empty_fallback_or_fixed_error_file() -> None:
    # Given / When / Then: the probe never leaves ROOT empty or writes to a fixed temp file.
    assert 'ROOT=""' not in SETUP
    assert "/tmp/git-err" not in SETUP
    assert "127 없음" not in SETUP
    assert "상대경로로 정한 경로는 항상 ROOT 기준이다" in SETUP


@pytest.mark.parametrize("mode", MODES)
def test_root_probe_uses_expected_directory(tmp_path: Path, mode: str) -> None:
    # Given: the probe block from SKILL.md and a working folder whose name has a space and Korean.
    bash = find_bash()
    if bash is None:
        pytest.skip("bash not available; the probe block cannot be executed")
    prepare, expected, in_repo = MODES[mode]
    work = tmp_path / "작업 폴더"
    work.mkdir()
    environment = {**shell_environment(bash), "GIT_CEILING_DIRECTORIES": tmp_path.parent.as_posix()}
    if mode == "nested":
        subprocess.run(("git", "init", "--quiet"), cwd=tmp_path, env=environment, check=True, capture_output=True)
    check = '[[ -n "$ROOT" && "$ROOT" -ef "$1" && "$IN_REPO" == "$2" ]]'

    # When: it runs in that folder, with git real, absent, failing, or noisy.
    result = subprocess.run(
        [bash, "--noprofile", "--norc", "-c", "\n".join((prepare, root_probe(), check)), "probe", expected, in_repo],
        cwd=work,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    # Then: ROOT is the repository top inside a repository and the working folder otherwise.
    assert result.returncode == 0, (mode, result.stdout, result.stderr)
    # And: both values are printed for the next shell call, and git's own message is not swallowed.
    assert "ROOT=" in result.stdout and f"IN_REPO={in_repo}" in result.stdout, result.stdout
    assert DIAGNOSTICS.get(mode, "") in result.stderr, result.stderr
