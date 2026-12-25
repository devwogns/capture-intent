from __future__ import annotations

import os
import re
import shlex
import subprocess
from pathlib import Path
from typing import Final

import pytest

from skill_files import README, SKILL, SKILL_DIR, find_bash, frontmatter, shell_environment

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


def test_description_lists_path_sources_in_step2_order() -> None:
    # Given: the description, which is all an agent reads before the skill body loads.
    description = re.search(r"^description: (.+)$", frontmatter(), re.MULTILINE)

    # When / Then: it names the same four sources in the same order as step 2.
    assert description is not None
    assert_in_order(
        description.group(1),
        "사용자가 지정한 곳",
        "저장소의 기존 intent 방식",
        "이번 작업의 작업 폴더",
        "기본 `docs/intent/`",
    )
    assert "없으면 `docs/intent/`" not in description.group(1)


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


def test_reports_name_items_instead_of_counting() -> None:
    # Given / When / Then: no tallies remain, and the eight steps keep their order.
    assert re.findall(r"[0-9NMK]\s?(?:영역|건)\b", SKILL) == []
    titles = re.findall(r"^### (\d)단계 — ", SKILL, re.MULTILINE)
    assert titles == [str(number) for number in range(1, 9)]
    assert_in_order(step(8), "**한 번만** 보고한다", "1. **한 일**", "2. **남은 것**", "3. **다음 단계**")


def test_example_report_follows_step8() -> None:
    # Given: the last action line of the example.
    report = re.search(r"^10\. 보고: .+$", SKILL, re.MULTILINE)

    # When / Then: it names what is left, and README describes the same report.
    assert report is not None
    assert "남은 것" in report.group(0)
    assert "미확인 사항·다음 단계 보고" not in README


def test_constraints_cover_what_was_said_or_touched() -> None:
    # Given / When / Then: the draft step decides each area in one fixed order.
    assert "묻지 않은 영역은 미확인이다" not in SKILL
    assert_in_order(
        step(5),
        "1. 사용자가 말했거나 준 자료에 있는 제약",
        "2. 물어서 없다고 한 영역",
        "3. 모른다고 했거나 답을 못 받은 영역, 그리고 작업이 닿는데 확인하지 못한 영역",
        "4. 그 밖의 영역 → 적지 않는다",
        "`- 논의된 제약 없음`",
    )


def test_rules_from_the_exception_table_live_in_the_steps() -> None:
    # Given / When / Then: the table is gone and the rules only it held moved.
    for leftover in ("## 예외 상황별 기대 동작", "플레이북 원문", "저장까지만"):
        assert leftover not in SKILL, leftover
    assert "1개뿐이면" in step(2)
    assert "## 플레이북과 다른 점" in README


def test_review_result_needs_confirmation_and_matching_file() -> None:
    # Given / When / Then: acceptance is confirmed, compared, and only then recorded.
    assert_in_order(
        step(8),
        "코드 승인이나 병합만으로는",
        'diff --quiet <해시> -- "$F"',
        "커밋·push만 묻는다",
    )
    assert "그 검토자가 이미 승인했다고 하면" not in SKILL


def test_reviewed_file_check_rejects_anything_but_the_same_file(tmp_path: Path) -> None:
    # Given: the comparison command from step 8 and an intent committed after an unrelated commit.
    command = re.search(r"`(git [^`]*diff --quiet <해시>[^`]*)`", step(8))
    assert command is not None, "comparison command not found"
    environment = {
        **{key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
    }
    name = "docs/intent/2026-01-02-a-b-intent.md"
    intent = tmp_path / name

    def git(*arguments: str) -> str:
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.com")
        result = subprocess.run(
            ("git", *identity, *arguments),
            cwd=tmp_path,
            env=environment,
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()

    def is_same(commit: str) -> bool:
        text = command.group(1).replace("$ROOT", tmp_path.as_posix()).replace("$F", name).replace("<해시>", commit)
        return all(
            subprocess.run(shlex.split(part), cwd=intent.parent, env=environment, capture_output=True).returncode == 0
            for part in text.split(" && ")
        )

    git("init", "--quiet")
    git("commit", "--quiet", "--allow-empty", "-m", "before")
    before = git("rev-parse", "HEAD")
    intent.parent.mkdir(parents=True)
    intent.write_text("# Intent: x\n", encoding="utf-8")

    # When / Then: a commit without the file never matches, even while it is untracked.
    assert not is_same(before)
    git("add", "--", name)
    git("commit", "--quiet", "-m", "intent")
    reviewed = git("rev-parse", "HEAD")
    assert is_same(reviewed)
    assert not is_same("0" * 40)
    assert not is_same(git("rev-parse", "HEAD^{tree}"))
    intent.write_text("# Intent: y\n", encoding="utf-8")
    assert not is_same(reviewed)


def test_review_results_have_an_entry_point() -> None:
    # Given: the skill description and the judgment table.
    description = re.search(r"^description: (.+)$", frontmatter(), re.MULTILINE)

    # When / Then: a later session can reach the record from either.
    assert description is not None
    assert "검토자가 수락하거나 거절한 결과" in description.group(1)
    assert "| 검토 결과를 적어 달라는 요청 |" in step(2)
    assert "다른 검토자의 거절이 `변경 이력`에 있음" in step(2)


def test_conflicts_and_bare_yes_are_bounded() -> None:
    # Given / When / Then: conflicting material is asked about, and a bare yes covers only what was asked.
    assert "하나를 고르지 말고 진행 중인 질문에 합쳐 묻는다" in step(3)
    assert '승인만 물었을 때의 "응"은 승인이다.' in step(7)


def test_bare_yes_approves_only_when_nothing_else_was_asked() -> None:
    # Given / When / Then: the answer table and the exception agree.
    finish = step(7)
    assert '| 승인만 물었을 때의 "응" | `accepted` | 안 함 | 안 함 |' in finish
    assert '"응"만으로는 승인하지 않는다' in finish


def test_review_record_targets_one_file_and_keeps_existing_state() -> None:
    # Given / When / Then: a record names its file first and never undoes an earlier acceptance.
    assert_in_order(
        step(8),
        "ROOT 기준 상대경로를 `F`로 다시 둔다",
        "수락했다고 사용자가 확인했을 때만",
        "이전 `검토:` 줄은 `변경 이력`으로 옮긴다",
        "상태를 그대로 둔 채 이유를 알린다",
        "이미 적혀 있으면 바꾸지 않고 알린다",
        "앞서 받은 허락은 이어 쓰지 않는다",
        "현재 브랜치로 push하지 않고",
    )
    assert "`accepted`이고 `검토:` 줄이 있으면 spec으로" in step(8)
    assert "지금 파일이 같을 때만" in README


def test_unresolved_conflicts_block_the_draft_shortcut() -> None:
    # Given / When / Then: conflicting material is asked about even without another open question.
    assert "해당 항목도 풀리지 않은 자료 충돌도 없으면 질문 없이 초안으로 간다" in step(3)
    assert "없으면 그것만 묻는다" in step(3)


def test_save_checks_target_before_writing_and_limits_git_to_repository() -> None:
    # Given / When / Then: the target is checked before the write, and git runs only inside the repository.
    assert "처음 정한 경로" in step(2)
    assert_in_order(step(7), "신규 파일과 같은 경로", "파일 쓰기", "저장 실패")
    assert "ROOT 밖의 파일에는 git 검사를 하지 않는다" in step(7)
    assert 'mkdir -p "$ROOT/$(dirname "$F")"' not in step(7)
    assert "확인받은 표기를 그대로 둔다" in step(7)
    assert "갱신 모드에서 고치는 문서는 이미 있는 것이 당연하므로 이 규칙의 대상이 아니다" in step(7)
    assert "이 확인을 하지 않는다" not in step(7)
    assert "저장소 안의 파일이면 위 `check-ignore`·`status` 검사를 다시 한다" in step(7)


def test_save_block_leaves_an_existing_file_untouched(tmp_path: Path) -> None:
    # Given: the save block from step 7, with the write replaced by a visible command.
    bash = find_bash()
    if bash is None:
        pytest.skip("bash not available; the save block cannot be executed")
    block = re.search(r"^```bash\n(T=.*?)^```$", step(7), re.DOTALL | re.MULTILINE)
    assert block is not None, "save block not found"
    # The folder is made first: a missing folder in a path with `..` would hide an existing file from the check.
    assert_in_order(block.group(1), 'mkdir -p "$(dirname "$T")"', '[ -e "$T" ] || [ -L "$T" ]', "<파일 쓰기>")
    script = block.group(1).replace('T="<쓰기 대상의 절대경로>"', 'T="$1"').replace("<파일 쓰기>", 'echo new > "$T"')
    assert 'T="$1"' in script and 'echo new > "$T"' in script, script
    existing = tmp_path / "docs" / "intent" / "2026-01-02-a-b-intent.md"
    existing.parent.mkdir(parents=True)
    existing.write_text("old\n", encoding="utf-8")
    fresh = tmp_path / "새 폴더" / "2026-01-02-c-d-intent.md"
    detour = f"{tmp_path.as_posix()}/docs/new/../intent/{existing.name}"

    def save(target: Path | str) -> str:
        result = subprocess.run(
            [bash, "--noprofile", "--norc", "-c", script + '\necho "SAVED=$SAVED"', "save", Path(target).as_posix() if isinstance(target, Path) else target],
            env=shell_environment(bash),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        return result.stdout

    # When / Then: an existing file keeps its bytes, and a missing one is written into a new folder.
    assert "SAVED=exists" in save(existing)
    assert "SAVED=exists" in save(detour)
    assert existing.read_text(encoding="utf-8") == "old\n"
    assert "SAVED=0" in save(fresh)
    assert fresh.read_text(encoding="utf-8").strip() == "new"


def test_chosen_folder_is_listed_and_review_record_stays_inside_the_repository() -> None:
    # Given / When / Then: ignored intents in the chosen folder are found, and a file outside gets no git step.
    assert "직접 나열해" in step(2)
    assert "절대경로는 그대로" in step(2)
    assert "위 검색 결과와 정한 폴더에서 찾은 문서 전체에서" in step(2)
    assert "저장할 폴더의 실제 위치가 ROOT 밖이면 만들기 전에 한 번 되묻는다" in step(7)
    assert "대상이 심볼릭 링크면 수락을 적지 않는다" in step(8)
    assert_in_order(
        step(8),
        "대상이 저장소 안이면",
        "ROOT 기준 상대경로를 `F`로 다시 둔다",
        "수락은 검토한 버전을 확인할 수 없으므로 적지 않고",
        "거절은 적되 커밋·push는 묻지 않는다",
        "저장소 안의 문서는 적은 뒤 7단계의 커밋·push만 묻는다",
    )


def test_example_claims_have_sources_in_the_user_turns() -> None:
    # Given: the example dialogue and its result file.
    example = SKILL.split("## 예시\n", 1)[1]
    _, document = intent_documents()
    turns = dict(re.findall(r'^([468])\. (?:답|교정): "([^"]+)"', example, re.MULTILINE))
    rounds = dict(re.findall(r"^([35])\. 질문 \d라운드: (.+)$", example, re.MULTILINE))
    incident = re.search(r"^(\d{4}-\d{2}-\d{2}) 운영에 DEBUG", document, re.MULTILINE)

    # When / Then: the date, the expected result, and the affected people all come from a user turn.
    assert incident is not None and incident.group(1) in turns["8"]
    for number, phrase in (("4", "환경만 지정하면"), ("6", "주문 서비스 운영·배포 담당")):
        assert phrase in turns[number] and phrase in document, phrase
    assert "파일을 손으로 고칠 필요" in turns["4"]
    assert "그 설정도 같은 파일에" in turns["4"]
    assert "같은 문제인지" in turns["6"] and "같은 문제인지" in document
    assert "같은 구조인지" not in example
    assert "(담당: 미정)" not in document

    # And: the questions that draw those answers are asked, two to four at a time.
    assert "끝났을 때 배포가 어떻게 되길 바라는지" in rounds["3"]
    assert "영향받는 담당자" in rounds["5"]
    for questions in rounds.values():
        assert 2 <= len(questions.split(" / ")) <= 4, questions

    # And: the closing line names where each of them came from.
    assert "사고 날짜는 교정8" in example
    assert "기대 결과 2줄 ← 답4" in example
    assert "영향 범위 ← 답6" in example


def test_example_is_introduced_as_one_flow() -> None:
    # Given: the lines that introduce the single worked example.
    opening = SKILL.split("## 예시\n", 1)[1].split("**입력**", 1)[0]

    # When / Then: it is marked as one flow, and the rules above decide everything else.
    assert "한 가지 흐름을 보여 주는 예시다" in opening
    assert "이 예시가 아니라 실제 대화와 위 규칙을 따른다" in opening
    assert "결과 파일의 모든 확정 문장은 아래 동작의 입력·답변·교정 중 하나에서 나온다" in opening


def test_shared_instructions_name_the_agent_not_a_product() -> None:
    # Given / When / Then: only the product name "Claude Code" remains in the skill body.
    assert re.findall(r"Claude(?! Code)", SKILL) == []


def test_step7_explains_an_approval_given_at_step6() -> None:
    # Given / When / Then: "승인" at step 6 only saves, and step 7 says so before its question.
    assert_in_order(
        step(7),
        '6단계에서 "승인"이라고 답했으면 질문 앞에 "앞의 답은 저장 허용으로 처리했습니다"',
        "저장했습니다: `<경로>`",
    )


def test_stated_wording_fix_is_saved_without_another_confirmation() -> None:
    # Given: the closing lines of step 6, which cover update mode, and the README usage note.
    closing = step(6).rsplit("| 보류 |", 1)[1]

    # When / Then: changed parts are confirmed, except a wording fix the user spelled out.
    assert_in_order(
        closing,
        "갱신 모드에서는 바뀐 부분만 보여주고 같은 방식으로 확인받는다.",
        "다만 사용자가 바꿀 내용을 직접 말한 오타·표현 수정은 확인 없이 반영해 저장하고, 바뀐 줄을 저장 보고에 보여 준다.",
        "목표·범위·제약이 달라지는 수정은 내용을 말했어도 확인받는다.",
    )

    # And: README tells the reader which update requests are saved right away.
    assert "오타나 표현만 고치는 요청은 확인 없이 저장하고 바뀐 줄을 보여 준다" in README
    assert "범위처럼 뜻이 달라지는 수정은 바뀐 부분을 보여 주고 확인받는다" in README


def test_quick_start_explains_save_and_finish_separately() -> None:
    # Given: the part of README a first-time reader sees before the install section.
    assert_in_order(README, "## 빠른 시작", "## 설치")
    intro = README.split("## 설치", 1)[0]

    # When / Then: it shows both calls, a save, a plain finish, and what short answers do.
    for token in (
        "$capture-intent",
        "/capture-intent",
        "저장해",
        "아무것도 하지 마",
        "draft",
        "승인",
        "응",
        "intent만 커밋",
        "skills/capture-intent/SKILL.md#예시",
    ):
        assert token in intro, token

    # And: each short answer is paired with what it does, as steps 6 and 7 define it.
    for row in (
        '| 초안 교정 | "저장해" 또는 "승인" | 파일을 저장한다. 새 문서는 `draft`이고',
        "| 초안 교정 | 제안 판정만 답함 | 판정을 반영해 저장한다 |",
        '| 저장 뒤 승인·커밋·push를 함께 물음 | "응" | intent만 커밋한다. 상태는 그대로이고 push하지 않는다 |',
        '| 저장 뒤 본인 승인만 물음 | "응" | `accepted`로 바꾼다. 다른 확인이 함께 있으면 "응"만으로는 승인하지 않는다 |',
        '| 저장 뒤 | "아무것도 하지 마" | 승인·커밋·push 없이 끝낸다 |',
    ):
        assert row in intro, row


def test_readme_tells_how_to_update_and_remove() -> None:
    # Given / When / Then: the commands that were run against the CLI in a scratch project.
    for command in ("npx skills check", "npx skills update capture-intent", "npx skills remove capture-intent"):
        assert command in README, command


def test_readme_describes_the_fixed_format() -> None:
    # Given / When / Then: README lists the same sections, statuses, and file name.
    assert "·".join(f"`{section}`" for section in SECTIONS) in README
    for marker in ("`draft`", "`accepted`", "`docs/intent/`", "`YYYY-MM-DD-<slug>-intent.md`"):
        assert marker in README, marker


def test_agent_prompt_invokes_the_skill() -> None:
    # Given / When / Then: the Codex prompt calls the skill by its name.
    assert 'display_name: "Capture Intent"' in AGENT_CONFIG
    assert "$capture-intent" in AGENT_CONFIG
