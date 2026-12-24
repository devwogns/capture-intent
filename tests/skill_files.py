from __future__ import annotations

import re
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
