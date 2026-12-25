from __future__ import annotations

import re
from typing import Final

from skill_files import README, ROOT, SKILL_DIR, frontmatter

SEMVER: Final = r"\d+\.\d+\.\d+"
REPOSITORY: Final = "https://github.com/devwogns/capture-intent"


def skill_version() -> str:
    version = re.search(
        rf'^metadata:\n(?:  .*\n)*?  version: "({SEMVER})"$',
        frontmatter(),
        re.MULTILINE,
    )
    assert version is not None
    return version.group(1)


def test_readme_file_list_matches_distribution_files() -> None:
    # Given: the README list of distributed files and the skill folder.
    listed = set(re.findall(r"^- `(skills/capture-intent/[^`]+)`$", README, re.MULTILINE))
    actual = {path.relative_to(ROOT).as_posix() for path in SKILL_DIR.rglob("*") if path.is_file()}

    # When / Then: they are identical, so nothing unlisted reaches an install.
    assert listed == actual


def test_skill_folder_carries_no_repository_instructions() -> None:
    # Given: installers copy the whole folder that holds SKILL.md.
    # When / Then: repository files stay at the root and never reach an install.
    assert not (ROOT / "SKILL.md").exists()
    assert (ROOT / "AGENTS.md").exists()
    for name in ("AGENTS.md", "CLAUDE.md", "README.md", "CHANGELOG.md", ".gitignore"):
        assert not (SKILL_DIR / name).exists(), name


def test_skill_version_matches_latest_changelog_release() -> None:
    # Given: the version in SKILL.md and the release headings in CHANGELOG.md.
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    releases = re.findall(rf"^## \[({SEMVER})\] - \d{{4}}-\d{{2}}-\d{{2}}$", changelog, re.MULTILINE)

    # When / Then: the newest release is the version the skill declares.
    assert "## [Unreleased]" in changelog
    assert releases, "CHANGELOG.md has no release heading"
    assert releases[0] == skill_version()


def test_readme_installs_from_repository_address() -> None:
    # Given / When / Then: install commands name the real repository and a version tag.
    assert f"npx skills add {REPOSITORY} --skill capture-intent" in README
    assert f"npx skills add {REPOSITORY}/tree/v{skill_version()} " in README
