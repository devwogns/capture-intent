from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).parents[1]
SKILL_DIR: Final = ROOT / "skills" / "capture-intent"
SKILL: Final = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
README: Final = (ROOT / "README.md").read_text(encoding="utf-8")


def frontmatter() -> str:
    match = re.match(r"---\n(.*?\n)---\n", SKILL, re.DOTALL)
    assert match is not None, "SKILL.md has no frontmatter"
    return match.group(1)


def find_bash() -> str | None:
    """Return a POSIX bash. On Windows, `bash` on PATH may be the WSL launcher, so use the one shipped with Git."""
    if os.name != "nt":
        return shutil.which("bash")
    git = shutil.which("git")
    if git is None:
        return None
    for parent in list(Path(git).resolve().parents)[:3]:
        for candidate in (parent / "usr" / "bin" / "bash.exe", parent / "bin" / "bash.exe"):
            if candidate.is_file():
                return str(candidate)
    return None


def shell_environment(bash: str) -> dict[str, str]:
    """Return an environment where git ignores user settings and the tools next to bash are on PATH."""
    return {
        **{key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "PATH": str(Path(bash).parent) + os.pathsep + os.environ.get("PATH", ""),
    }
