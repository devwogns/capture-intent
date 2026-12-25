# 저장소 지침

## 프로젝트 구조와 구성

배포되는 스킬은 `skills/capture-intent/`(`SKILL.md`·`agents/`)에만 둔다. 설치 CLI는 `SKILL.md`가 있는 폴더를 통째로 설치하므로, 저장소 루트의 이 문서·`CLAUDE.md`·`README.md`·`CHANGELOG.md`·`tests/`는 설치되지 않는 관리용 파일이다. 스킬 폴더에 `AGENTS.md`·`CLAUDE.md`를 두지 말고, 저장소 루트에 `SKILL.md`를 두지 않는다. intent 문서 템플릿과 예시는 별도 파일이 아니라 `SKILL.md` 본문에 있다. `.remember/`는 로컬 인계 기록을 보관하며 배포에서 제외한다.

## 테스트·개발 명령

Git과 `uv`를 사용하며, 스킬 설치에는 Node.js/npm도 필요하다.

```text
uv run --with pytest pytest tests -q
npx skills add . --list
```

위 명령은 순서대로 전체 테스트 실행, 스킬 검색 확인을 수행한다. 저장소 루트에서 실행한다. 비공개 설치 검증에서는 `DISABLE_TELEMETRY=1`을 설정한다. PowerShell에서는 `$env:DISABLE_TELEMETRY = '1'`을 사용한다.

## 문서 스타일과 이름 규칙

파일 인코딩은 UTF-8을 사용한다. 스킬 본문과 관리 문서는 한국어로 작성하고 변경 기록의 날짜는 KST를 사용한다. 스킬 메타데이터와 문서에서 이름·호출·표시명을 `capture-intent`, `$capture-intent`(Claude Code에서는 `/capture-intent`), `Capture Intent`로 일관되게 사용한다.

`SKILL.md`의 기본 경로·파일명 규칙·소제목·상태값을 바꿀 때는 본문의 템플릿(5단계), 예시와 README, 관련 테스트를 함께 갱신한다. 소제목과 상태값은 후속 도구가 참조하는 계약이다.

스킬 본문·예시·테스트·커밋 메시지에는 실제 사람 이름, 조직·시스템·프로젝트 이름, 실제 장애 날짜처럼 대상을 특정할 수 있는 정보를 쓰지 않는다. 예시는 `홍길동`, `주문 서비스`처럼 가상의 값으로 작성한다.

## 테스트 지침

pytest를 사용하고 테스트 이름은 `test_<behavior>` 형식으로 작성한다. `tests/test_distribution.py`는 배포 파일 목록·버전·설치 주소를, `tests/test_skill_contract.py`는 스킬이 고정한 문서 형식과 확인 지점을, `tests/test_root_resolution.py`는 기준 위치를 정하는 명령을 Bash로 실행한 결과를 검사한다(Bash가 없으면 건너뛴다). 테스트는 지시문의 일관성만 확인하며, 트리거 정확도나 질문 횟수 같은 실제 에이전트 동작은 검증하지 않는다. 배포 구성을 바꾸면 임시 Git 저장소에 설치해 배포 파일만 들어가는지 확인한다.

## 커밋과 풀 리퀘스트 지침

후속 명시적 지시 없이 커밋·푸시·원격 저장소 생성·공개를 수행하지 않는다. 커밋이 허용되면 제목을 간결한 명령형으로 작성한다. 풀 리퀘스트에는 문제, 변경 내용, 검증 결과, 설치나 문서 형식에 미치는 영향을 설명하고 관련 이슈를 연결한다.

## 버전 관리

스킬 버전의 기준은 `skills/capture-intent/SKILL.md` frontmatter의 `metadata.version` 하나이며 유의적 버전(`MAJOR.MINOR.PATCH`)을 따른다. 올릴 자리의 기준과 배포 절차는 README의 「버전 관리」를 따른다. `skills/capture-intent/` 밖만 바뀌는 변경은 버전을 올리지 않고, 설명 변경은 `CHANGELOG.md`의 `[Unreleased]`에 남겨 다음 배포 버전에 포함한다.

작업 브랜치에서는 변경마다 `[Unreleased]`에 항목을 추가하고, main 반영 전에 `metadata.version`과 배포 절을 함께 갱신한다. 태그 생성·push도 커밋·푸시와 같이 사용자 지시가 있을 때만 수행한다. push한 태그는 옮기거나 지우지 않으며, 배포 후 결함은 새 PATCH 버전으로 고친다.
