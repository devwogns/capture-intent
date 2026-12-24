# 변경 기록

`capture-intent` 스킬의 버전별 변경을 기록한다. 버전은 [유의적 버전](https://semver.org/lang/ko/)을 따르고, 형식은 [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/)를 참고한다. 날짜는 KST다. 버전 규칙과 배포 절차는 README의 [버전 관리](README.md#버전-관리)를 따른다.

## [Unreleased]

## [0.1.0] - 2026-12-24

### 추가

- 작업 의도를 짧은 인터뷰로 정리해 `docs/intent/YYYY-MM-DD-<slug>-intent.md`로 남기는 `capture-intent` 스킬을 저장소에서 관리하기 시작했다. 개인 스킬 폴더에서 쓰던 본문을 옮기면서 `metadata.version`을 추가하고, 예시를 가상의 이름·시스템·날짜로 바꿨다. 동작 규칙은 같다.
- Codex 표시 정보 `agents/openai.yaml`을 추가했다.
