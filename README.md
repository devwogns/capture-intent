# capture-intent 스킬

spec·plan 같은 상세 설계에 들어가기 전에, 하려는 일의 의도(무엇을·왜·어떤 제약 아래서)를 짧은 인터뷰로 정리해 `intent.md` 파일로 남기는 스킬이다. Anthropic AI-Native SDLC 플레이북의 "Capture as intent.md" 단계를 따르며, 템플릿·파일명·질문 방식은 이 스킬의 운영 규칙이다. [skills.sh의 CLI](https://skills.sh/docs/cli)로 다른 프로젝트나 사용자 전역 위치에 설치할 수 있다.

## 빠른 시작

Codex에서는 `$capture-intent`, Claude Code에서는 `/capture-intent`로 시작하고, 하려는 일을 평소 말로 설명한다.

> **사용자** 주문 서비스 로그 설정 좀 정리해야 하는데. 운영이랑 개발 로그 레벨이 한 파일에 섞여 있어서 배포할 때마다 수동으로 바꾸고 있어.
>
> **에이전트** 배포는 얼마나 자주 하고 수동 변경으로 문제가 생긴 적이 있나요? 환경은 운영과 개발 둘뿐인가요? 끝났을 때 배포가 어떻게 되길 바라나요?
>
> **사용자** (답한다. 범위와 제약을 묻는 질문이 한 번 더 이어진다.)
>
> **에이전트** 초안 전문을 보여 주고, 의도와 맞는지와 저장해도 되는지를 묻는다.
>
> **사용자** 저장해
>
> **에이전트** `docs/intent/2026-01-15-order-logback-env-intent.md`에 저장했다고 알리고, 본인 승인·커밋·push 중 무엇을 할지 묻는다.
>
> **사용자** 아무것도 하지 마

여기서 끝내면 문서는 `draft` 상태로 저장만 되고 커밋되지 않는다. 경로와 파일명은 예시다. 질문 내용과 결과 파일 전체는 [SKILL.md의 예시](skills/capture-intent/SKILL.md#예시)에 있다.

답에 따라 달라지는 것은 다음과 같다.

| 시점 | 답 | 결과 |
|---|---|---|
| 초안 교정 | "저장해" 또는 "승인" | 파일을 저장한다. 새 문서는 `draft`이고, 언급하지 않은 제안은 보류로 남는다 |
| 초안 교정 | 제안 판정만 답함 | 판정을 반영해 저장한다 |
| 저장 뒤 승인·커밋·push를 함께 물음 | "응" | intent만 커밋한다. 상태는 그대로이고 push하지 않는다 |
| 저장 뒤 본인 승인만 물음 | "응" | `accepted`로 바꾼다. 다른 확인이 함께 있으면 "응"만으로는 승인하지 않는다 |
| 저장 뒤 | "아무것도 하지 마" | 승인·커밋·push 없이 끝낸다 |

교정에서 말한 "승인"은 저장 허용이다. 문서를 `accepted`로 바꾸려면 저장 뒤 질문에서 따로 답한다.

## 설치

설치에는 Node.js와 npm(`npx`), Git이 필요하다. 스킬 실행에는 별도 런타임이 필요하지 않으며, 커밋까지 하려면 Git이 있어야 한다.

설치 원본은 GitHub 저장소 <https://github.com/devwogns/capture-intent>다.

### 다른 프로젝트에 설치

**설치할 대상 프로젝트 루트에서** 실행한다. 아래 명령은 Codex와 Claude Code에 `capture-intent` 하나만 설치한다. 한 에이전트만 사용한다면 `--agent codex` 또는 `--agent claude-code`로 바꾼다.

```text
npx skills add https://github.com/devwogns/capture-intent --skill capture-intent --agent codex claude-code --yes
```

여러 프로젝트에서 공통으로 사용하려면 같은 명령에 `--global`을 추가한다.

```text
npx skills add https://github.com/devwogns/capture-intent --skill capture-intent --agent codex claude-code --global --yes
```

저장소가 비공개인 동안에는 설치하는 계정에 이 저장소의 읽기 권한이 있어야 하며, clone할 수 있도록 Git 인증을 먼저 설정한다. 원격 명령은 GitHub의 main에 반영된 최신 내용을 설치한다. 아직 반영하지 않은 변경은 아래 로컬 설치로 확인한다.

### 특정 버전 설치

배포한 버전은 `vX.Y.Z` 태그로 남는다(변경 내용은 `CHANGELOG.md`). 저장소 주소 대신 태그를 가리키는 주소를 넘기면 그 버전을 설치한다. `--global` 등 나머지 옵션은 위와 같다.

```text
npx skills add https://github.com/devwogns/capture-intent/tree/v0.1.3 --skill capture-intent --agent codex claude-code --yes
```

### 로컬 원본에서 설치

대상 프로젝트 루트에서 실행한다. `<repository>`를 이 저장소를 clone한 폴더의 절대 경로로 바꾼다.

```text
npx skills add "<repository>/skills/capture-intent" --skill capture-intent --agent codex claude-code --yes
```

로컬 설치는 Git에서 제외한 파일도 복사할 수 있으므로, 스킬 폴더에 아래 [저장소 구성](#저장소-구성)의 배포 파일만 있는지 먼저 확인한다. 로컬 설치는 복사한 시점의 내용이며, 원본 변경 후에는 설치 명령을 다시 실행한다.

### 설치 확인

```text
npx skills list
```

전역 설치는 `npx skills list --global`로 확인한다. 설치된 버전은 목록에 나온 설치 폴더의 `SKILL.md` 맨 위 `metadata.version`에서 본다. 실행 중인 에이전트에서 보이지 않으면 새 세션에서 스킬을 호출한다. Windows 등에서 심볼릭 링크를 사용할 수 없으면 설치 명령에 `--copy`를 추가한다. 명령 옵션과 설치 범위는 [공식 CLI 문서](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#skills-add)를 따른다.

### 갱신과 제거

```text
npx skills check
npx skills update capture-intent
npx skills remove capture-intent
```

`check`는 새 버전이 있는지 알려 주고 `update`가 그 버전으로 바꾼다. `vX.Y.Z` 태그 주소로 설치한 스킬은 그 버전에 고정되어 `check`와 `update`가 최신이라고 답한다. 다른 버전으로 바꾸려면 원하는 태그 주소로 설치 명령을 다시 실행한다. 전역 설치에는 `update`와 `remove`에 `--global`을 붙인다.

## 사용 방법

Codex에서는 `$capture-intent`, Claude Code에서는 `/capture-intent`로 호출한다. "intent 남겨줘", "의도 정리해줘", "spec 들어가기 전에 정리하자"처럼 말해도 된다.

| 순서 | 하는 일 |
|---|---|
| 1 | intent를 만들지, 기존 문서를 참조할지, 생략할지 판단 |
| 2 | 저장소의 기존 방식에 맞춰 저장 경로를 정하고 기존 intent 확인 |
| 3 | 문제·기대 결과·범위·영향·제약을 한 번에 2~4개씩 질문. 작업 범위를 바꾸는 항목은 초안 전에 확인 |
| 4~5 | 파일명·작성자 후보를 정하고 초안 작성 |
| 6 | 초안 전문과 제안별 이유·권장을 보여 주고, 제안 판정과 저장 허용을 받음 |
| 7 | 저장한 뒤 본인 승인·커밋 범위·push를 한 번에 묻고, 말한 것만 실행 |
| 8 | 한 일·남은 것·다음 단계를 한 번 보고 |

이미 있는 문서를 고칠 때는 경로와 바꿀 내용을 함께 말한다. 예: "`docs/intent/2026-01-15-order-logback-env-intent.md`의 범위에 결제 서비스를 넣어서 intent 갱신해줘". 오타나 표현만 고치는 요청은 확인 없이 저장하고 바뀐 줄을 보여 준다. 범위처럼 뜻이 달라지는 수정은 바뀐 부분을 보여 주고 확인받는다. 검토가 끝난 문서는 다음 단계에 경로로 넘긴다. 예: "`docs/intent/2026-01-15-order-logback-env-intent.md`를 읽고 spec을 써 줘".

진행 중인 장애의 즉시 복구, 이미 intent가 있고 spec·plan을 쓰는 요청에는 사용하지 않는다.

## 생성 결과

저장 경로는 사용자가 지정한 곳, 저장소의 기존 intent가 있는 방식, 이번 작업의 작업 폴더, 기본 경로 `docs/intent/` 순으로 정한다. 파일명은 `YYYY-MM-DD-<slug>-intent.md`이고, slug는 `order-logback-env`처럼 소문자 ASCII kebab-case 2~4단어다.

문서는 `문제`·`기대 결과`·`범위`·`영향 범위`·`제약조건`·`열린 질문`·`참조` 7개 소제목으로 구성하고, 기존 문서를 갱신할 때만 `변경 이력`을 더한다. 상태는 `draft`로 시작한다. 작성자가 본인 승인을 선택하면 `accepted`로 바꾸고 `검토:` 줄에 작성자 자기 승인임을 남긴다. 다른 검토자가 있으면 그 검토자의 수락을 확인하고 검토한 커밋의 파일과 지금 파일이 같을 때만 커밋 해시와 함께 옮겨 적는다. 확인되지 않은 값은 `미확인`, 에이전트가 만든 문장은 `제안:`으로 표시한다. 전체 규칙은 [SKILL.md](skills/capture-intent/SKILL.md)에 있다.

## 플레이북과 다른 점

[AI-Native SDLC 플레이북](https://academy.claude.com/ko/courses/ai-native-sdlc-playbook/capture-intent)에서는 발안자가 자기 말로 설명하고, Claude가 질문해 `intent.md`를 쓰고, 발안자가 고친 뒤 공유 저장소에 커밋하면 제품 책임자가 검토한다. 수락과 거절은 병합되거나 닫힌 리뷰로 남는다. 아래는 이 스킬이 더한 운영 규칙이다.

- 소제목 `범위`·`참조`, 파일명 규칙, 저장 경로 결정 순서, `제안:` 표기
- 기본 경로 `docs/intent/`. 플레이북은 단일 제품이면 제품 저장소의 `intent/` 폴더가 가장 간단하다고 한다
- 상태값 `draft`·`accepted`와 `검토:` 줄. 리뷰 결과를 파일에서도 알 수 있게 옮겨 적은 것이다
- 다른 검토자나 요청자가 정해져 있지 않을 때의 작성자 본인 승인
- 저장 뒤의 커밋 범위와 push 선택

## 저장소 구성

```text
<repository>/
├── AGENTS.md                관리 저장소 기여 지침(설치되지 않음)
├── CLAUDE.md
├── README.md
├── CHANGELOG.md
├── .gitignore
├── skills/capture-intent/   배포되는 스킬 폴더
└── tests/
```

설치 CLI는 `SKILL.md`가 들어 있는 폴더를 통째로 설치한다. 그래서 배포 파일은 `skills/capture-intent/`에만 두고, 저장소 루트의 지침·README·CHANGELOG·테스트는 설치되지 않는 관리용 파일로 둔다. 배포 파일은 다음과 같으며, 스킬 폴더에 파일을 추가하거나 제거할 때 함께 갱신한다.

- `skills/capture-intent/SKILL.md`
- `skills/capture-intent/agents/openai.yaml`

저장소는 비공개로 운영하며 공개 여부는 별도로 결정한다. 공개 전에는 배포할 파일과 라이선스를 확인한다.

## 버전 관리

스킬 버전은 `skills/capture-intent/SKILL.md` frontmatter의 `metadata.version` 값 하나를 기준으로 하며, 설치된 스킬에서도 같은 값을 확인할 수 있다. 버전은 [유의적 버전](https://semver.org/lang/ko/)(`MAJOR.MINOR.PATCH`)을 따르고 변경 내용은 `CHANGELOG.md`에 기록한다. main의 각 배포 커밋에는 같은 번호의 주석 태그 `vX.Y.Z`를 붙인다.

| 올릴 자리 | 기준 |
|---|---|
| MAJOR | 스킬이나 생성 문서를 쓰는 쪽이 바뀌어야 하는 변경 — 기본 경로, 파일명 규칙, 소제목, 상태값, 필수 확인 지점을 제거하거나 호환되지 않게 바꿈 |
| MINOR | 기존 사용법을 유지한 기능 추가 |
| PATCH | 버그 수정, 문구 정리, 동작이 같은 내부 변경 |

1.0.0 전에는 호환을 깨는 변경도 MINOR로 올릴 수 있으며, 이 경우 `CHANGELOG.md`에 `변경` 항목으로 밝힌다. `skills/capture-intent/` 밖만 바뀌는 변경(관리 저장소의 `AGENTS.md`·`CLAUDE.md`, `README.md`·`CHANGELOG.md` 설명, 테스트 등)은 버전을 올리지 않는다. 설명 변경은 `[Unreleased]`에 적어 두고 다음 배포 버전에 포함한다.

배포 절차는 다음과 같다.

1. 작업 브랜치에서 변경할 때마다 `CHANGELOG.md`의 `[Unreleased]` 아래에 `추가`·`변경`·`수정`·`제거` 항목으로 적는다.
2. main에 반영하기 전에 작업 브랜치에서 `metadata.version`을 올리고, `[Unreleased]` 항목을 `## [X.Y.Z] - YYYY-MM-DD`(KST) 절로 옮긴다. `[Unreleased]` 제목은 빈 채로 남긴다.
3. main에 반영한 뒤 그 커밋에 `git tag -a vX.Y.Z -m "capture-intent X.Y.Z"`로 태그를 붙이고, main과 태그를 함께 push한다.
4. push한 태그는 옮기거나 지우지 않는다. 배포 뒤 문제를 찾으면 새 PATCH 버전으로 고친다.

## 검증

관리 저장소 루트에서 실행한다.

```text
uv run --with pytest pytest tests -q
npx skills add . --list
```

두 번째 명령이 표시하는 이름은 `capture-intent`여야 한다. 배포 구성을 바꾸면 별도 임시 Git 저장소에 로컬 설치해 배포 파일만 들어갔는지도 확인한다. 테스트는 배포 파일 목록, 버전과 변경 기록의 일치, 스킬이 고정한 문서 형식을 검사한다. 기준 위치를 정하는 명령은 Bash로 실제 실행해 검사하며, Bash가 없으면 그 검사만 건너뛴다. 트리거 정확도나 질문 횟수 같은 실제 에이전트 동작은 검사하지 않는다.

비공개 배포 준비나 로컬 설치 검증에서는 [CLI 문서](https://skills.sh/docs/cli#telemetry)에 따라 `DISABLE_TELEMETRY=1`을 설정한다. PowerShell에서는 실행 전에 `$env:DISABLE_TELEMETRY = '1'`을 사용한다.
