from __future__ import annotations

import re
from typing import Final

from skill_files import README, SKILL, SKILL_DIR, frontmatter

AGENT_CONFIG: Final = (SKILL_DIR / "agents" / "openai.yaml").read_text(encoding="utf-8")
SECTIONS: Final = ["문제", "기대 결과", "범위", "영향 범위", "제약조건", "열린 질문", "참조"]


def intent_documents() -> list[str]:
    """Return the template (step 5) and the example result, in that order."""
    return re.findall(r"^```markdown\n(# Intent: .*?)^```$", SKILL, re.DOTALL | re.MULTILINE)


def headings(document: str) -> list[str]:
    return re.findall(r"^## (.+?)(?:\s+←.*)?$", document, re.MULTILINE)


def test_frontmatter_names_skill_after_its_folder() -> None:
    # Given: the Agent Skills format, which limits descriptions to 1024 characters.
    description = re.search(r"^description: (.+)$", frontmatter(), re.MULTILINE)

    # When / Then: the name matches the folder and the description fits.
    assert f"name: {SKILL_DIR.name}\n" in frontmatter()
    assert description is not None
    assert len(description.group(1)) <= 1024


def test_template_and_example_keep_fixed_sections() -> None:
    # Given: the bundled template and example.
    template, example = intent_documents()

    # When / Then: both use the seven fixed sections; only updates add a history.
    assert headings(template) == [*SECTIONS, "변경 이력"]
    assert headings(example) == SECTIONS


def test_documents_start_as_draft_with_conventional_path() -> None:
    # Given / When / Then: new documents are drafts under the default path.
    template, example = intent_documents()
    assert "docs/intent/YYYY-MM-DD-<slug>-intent.md" in template
    assert re.search(r"docs/intent/\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*-intent\.md", example)
    for document in (template, example):
        assert "상태: draft" in document


def test_skill_asks_before_saving_and_committing() -> None:
    # Given / When / Then: both confirmation points and the single-file commit remain.
    assert "| 6단계 교정 |" in SKILL
    assert "| 7단계 커밋 |" in SKILL
    assert 'commit -m "docs(intent): <slug>" -- "$F"' in SKILL
    assert "임의로 커밋하지 않는다" in SKILL


def test_readme_describes_the_fixed_format() -> None:
    # Given / When / Then: README lists the same sections, statuses, and file name.
    assert "·".join(f"`{section}`" for section in SECTIONS) in README
    for marker in ("`draft`", "`accepted`", "`docs/intent/`", "`YYYY-MM-DD-<slug>-intent.md`"):
        assert marker in README, marker


def test_agent_prompt_invokes_the_skill() -> None:
    # Given / When / Then: the Codex prompt calls the skill by its name.
    assert 'display_name: "Capture Intent"' in AGENT_CONFIG
    assert "$capture-intent" in AGENT_CONFIG
