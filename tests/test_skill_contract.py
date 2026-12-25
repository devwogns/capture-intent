from __future__ import annotations

import os
import re
import shlex
import subprocess
from pathlib import Path
from typing import Final

from skill_files import README, SKILL, SKILL_DIR, frontmatter

AGENT_CONFIG: Final = (SKILL_DIR / "agents" / "openai.yaml").read_text(encoding="utf-8")
SECTIONS: Final = ["문제", "기대 결과", "범위", "영향 범위", "제약조건", "열린 질문", "참조"]


def intent_documents() -> list[str]:
    """Return the template (step 5) and the example result, in that order."""
    return re.findall(r"^```markdown\n(# Intent: .*?)^```$", SKILL, re.DOTALL | re.MULTILINE)


def step(number: int) -> str:
    """Return the text of one numbered procedure step."""
    match = re.search(rf"^### {number}단계 .*?(?=^### |^---$)", SKILL, re.DOTALL | re.MULTILINE)
    assert match is not None, f"step {number} not found"
    return match.group(0)


def assert_in_order(text: str, *markers: str) -> None:
    position = -1
    for marker in markers:
        found = text.find(marker, position + 1)
        assert found != -1, f"missing or out of order: {marker}"
        position = found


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
    assert "<확정된 경로>/YYYY-MM-DD-<slug>-intent.md" in template
    assert re.search(r"docs/intent/\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*-intent\.md", example)
    for document in (template, example):
        assert "상태: draft" in document


def test_intent_search_finds_dated_documents_from_any_folder(tmp_path: Path) -> None:
    # Given: the search command from step 2 and a repository with look-alike files.
    command = re.search(r"^git -c core\.quotepath=false ls-files .+$", step(2), re.MULTILINE)
    assert command is not None, "search command not found"
    environment = {
        **{key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
    }

    def git(*arguments: str) -> None:
        subprocess.run(("git", *arguments), cwd=tmp_path, env=environment, check=True, capture_output=True)

    expected = {
        "tasks/a/2026-01-02-a-b-intent.md",
        "tasks/한글 작업/2026-01-03-c-d-intent.md",
        "2026-01-06-root-one-intent.md",
    }
    for name in (
        *expected,
        ".remember/2026-01-05-g-h-intent.md",
        "docs/plans/task-10-write-intent.md",
        "sub/other.md",
    ):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Intent: x\n", encoding="utf-8")
    (tmp_path / ".gitignore").write_text(".remember/\n", encoding="utf-8")
    git("init", "--quiet")
    git("add", "--", "tasks/a")

    # When: it runs from a subfolder.
    result = subprocess.run(
        shlex.split(command.group(0)),
        cwd=tmp_path / "sub",
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )

    # Then: tracked and untracked intents appear; ignored and undated files do not.
    assert set(result.stdout.splitlines()) == expected


def test_path_follows_repository_before_default() -> None:
    # Given / When / Then: the four sources keep their order and the old search is gone.
    assert_in_order(
        step(2),
        "1. 사용자가 지정한 경로",
        "2. 저장소의 기존 방식",
        "3. 이번 작업의 작업 폴더",
        "4. 기본 경로 `docs/intent/`",
    )
    assert 'ls "$ROOT/docs/intent/"' not in SKILL
    assert "기본 경로는 `docs/intent/`다" not in SKILL


def test_scope_changing_questions_precede_the_draft() -> None:
    # Given / When / Then: the check exists and the unconditional shortcut is gone.
    assert "범위의 포함·제외나 작업이 끝나는 지점이 달라지는 것" in step(3)
    assert "첫 메시지에서 충족되면 질문 없이 초안으로 간다" not in SKILL


def test_proposals_are_explained_and_judged_before_saving() -> None:
    # Given / When / Then: explanations come before the save question, and saving is not approval.
    review = step(6)
    assert_in_order(review, "- 이유:", "- 채택하면:", '"저장해"라고만 하시면', "| 채택 |", "| 기각 |", "| 보류 |")
    assert "제안이 없으면" in review
    assert "`accepted`로 바꾸지 않는다" in review
    assert "헤더의 경로·파일명·작성자" in review


def test_old_approval_and_single_file_rules_are_gone() -> None:
    # Given / When / Then: no leftover sentence contradicts step 7.
    for sentence in (
        "이 스킬의 범위 밖",
        "커밋은 **이 파일만** 한다",
        "8단계 안내대로 검토자가 한다",
        "어느 확인 지점에도 포함되지 않는다",
        "세 단계로 구분해",
    ):
        assert sentence not in SKILL, sentence
    assert "검토자의 몫" not in README


def test_self_approval_line_has_no_commit_hash() -> None:
    # Given: the review lines in the template.
    template, _ = intent_documents()
    review_lines = re.findall(r"^- 검토: .+$", template, re.MULTILINE)

    # When / Then: self-approval is dated and named; other reviewers cite a commit.
    own = [line for line in review_lines if "(작성자 자기 승인)" in line]
    others = [line for line in review_lines if "(작성자 자기 승인)" not in line]
    assert len(own) == 1
    assert "@" not in own[0]
    assert len(others) == 1
    assert "@<커밋 해시>" in others[0]


def test_step7_acts_only_on_what_was_asked_in_a_safe_order() -> None:
    # Given: the save, approval, commit, and push step.
    finish = step(7)

    # When / Then: each permission is separate, and push comes last with a named branch.
    assert "**말하지 않은 항목은 하지 않는다.**" in finish
    assert '| "응" / "커밋해" | 상태 그대로 | intent만 | 안 함 |' in finish
    assert_in_order(
        finish,
        "상태와 `검토:` 줄을 고친다",
        'git -C "$ROOT" --literal-pathspecs add --',
        'git -C "$ROOT" --literal-pathspecs commit',
        "git -C \"$ROOT\" show --name-only",
        'git -C "$ROOT" push',
    )
    assert "HEAD:refs/heads/" in finish
    for command in ("--force", "push --all", "add -A", "add ."):
        assert command not in SKILL, command


def test_step7_guards_approval_files_and_push_range() -> None:
    # Given / When / Then: rules that keep an explicit answer from reaching too far.
    finish = step(7)
    for rule in (
        "`accepted`를 직접 말해도 바꾸지 않고",
        "파일 이름을 질문에 모두 적고, 적은 파일만 커밋한다",
        "이미 스테이지된 변경도 함께 들어갑니다",
        "`git log --oneline <원격>/<현재 브랜치>..HEAD`",
        "병합이 진행 중이면",
        '"응"이라고만 하시면 intent만 커밋합니다',
    ):
        assert rule in finish, rule


def test_confirmation_points_list_saving_and_finishing() -> None:
    # Given / When / Then: the two standing confirmation points remain.
    assert "| 6단계 교정 |" in SKILL
    assert "| 7단계 마무리 |" in SKILL


def test_readme_describes_the_fixed_format() -> None:
    # Given / When / Then: README lists the same sections, statuses, and file name.
    assert "·".join(f"`{section}`" for section in SECTIONS) in README
    for marker in ("`draft`", "`accepted`", "`docs/intent/`", "`YYYY-MM-DD-<slug>-intent.md`"):
        assert marker in README, marker


def test_agent_prompt_invokes_the_skill() -> None:
    # Given / When / Then: the Codex prompt calls the skill by its name.
    assert 'display_name: "Capture Intent"' in AGENT_CONFIG
    assert "$capture-intent" in AGENT_CONFIG
