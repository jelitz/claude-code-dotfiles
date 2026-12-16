---
name: kiroto-migrate
description: writing-sdd-blueprints 형식으로 쓴 docs/specs 문서(FR-·R- 번호, "### Task N … ✅", implemented.md, spec.json 없음)를 kiroto 형식으로 옮긴다. 사용자가 옛 스펙을 kiroto로 옮겨 달라고 하거나, 옛 스펙에 kiroto 명령을 실행하려는데 spec.json이 없을 때 쓴다. 새 스펙을 쓰거나 이미 spec.json이 있는 스펙을 고칠 때는 쓰지 않는다.
argument-hint: "[기능 이름] [등록|전환]"
allowed-tools: Read(~/.claude/plugins/cache/kiroto/**), Bash(python -X utf8 *spec_migrate.py*)
---

# 옛 스펙을 kiroto 형식으로 옮기기

현재 저장소의 `docs/specs/<기능>/` 하나를 kiroto 명령이 읽을 수 있게 만든다. 요청: `$ARGUMENTS`

## 지킬 것

- **내용을 바꾸지 않는다.** 형식과 번호만 옮긴다. 원본에 없는 요구사항·설계·작업을 만들지 않는다. 형식을 채우려고 추론한 내용에는 `[제안]`을 붙인다.
- **원본을 되찾을 수 있어야 한다.** 폴더가 git에 커밋돼 있고 변경이 없으면 그 폴더를 마지막으로 바꾼 커밋을 기록한다(`git log -1 --format=%H -- docs/specs/<기능>`). 커밋되지 않은 변경이 있거나 git이 저장소를 읽지 못하면(소유자 오류 포함) 원본 `requirements.md`, `design.md`, `tasks.md`를 먼저 `_blueprint/`에 복사한다. git 설정은 바꾸지 않는다.
- **옛 번호를 남긴다.** 코드 주석과 다른 문서가 `FR-S2.1`이나 `design §4.2`처럼 옛 번호를 인용한다. 옮긴 줄 끝에 `[FR-S2.1]`을 붙여 검색되게 하고, design.md의 원래 제목과 절 번호는 그대로 둔다. 코드는 고치지 않는다.
- **승인을 대신하지 않는다.** 원본에 승인 기록이 있는 단계만 승인으로 옮긴다. 전환한 tasks.md는 작업 구성이 달라졌으므로 사용자가 새로 승인하기 전까지 `false`다.
- **사람이 해야 할 일을 체크박스로 만들지 않는다.** `/kiroto-impl`은 남은 체크박스를 묻지 않고 실행한다. 배포, 운영 데이터 변경, 운영 확인, 외부 요청, 사용자 승인 게이트는 `## Manual Follow-ups`에 체크박스 없이 적는다.

## 1. 조사

```bash
python -X utf8 "${CLAUDE_SKILL_DIR}/scripts/spec_migrate.py" scan docs/specs
```

첫 줄의 kiroto 설치 위치 아래 `templates/specs/`와 `skills/kiroto-spec-*/rules/`가 형식의 기준이다. 이 문서와 다르면 그쪽을 따른다.

표는 추정이다. 대상 스펙의 문서를 모두 읽고 실제 상태를 정한다. `implemented.md`가 `tasks.md`보다 최신인 경우가 많으므로, 둘이 다르면 코드에서 확인한다. 남은 작업은 나중에 쓴 스펙이나 `docs/BACKLOG.md`, `docs/CHANGELOG.md`에서 이미 처리했거나 전제가 바뀌었는지도 확인한다.

기능 이름이 없으면 표를 요약해 보이고 어느 스펙을 옮길지 묻는다. 한 번에 하나씩 옮긴다. 완료된 스펙을 모두 등록해 달라는 요청은 한꺼번에 해도 된다.

## 2. 수준 정하기

| 상태 | 수준 | 하는 일 |
|---|---|---|
| 코드 작업이 모두 끝났다(배포나 운영 확인만 남은 경우 포함) | 등록 | `spec.json`만 만든다. 본문은 그대로 둔다 |
| 코드 작업이 남았거나, 이 스펙에 새 요구사항을 더할 예정이다 | 전환 | 문서 세 개를 옮기고 `spec.json`과 `migration.md`를 만든다 |
| `tasks.md`나 `design.md`가 아직 없다 | 전환 | 있는 문서까지만 옮긴다. 이미 구현됐다면 등록한다 |
| `roadmap.md`만 있다 | 로드맵 | 4절 |

사용자가 수준을 지정했으면 따른다. 전환이면 쓰기 전에 남은 작업, 수동 작업으로 뺄 항목, 판단이 필요한 점을 짧게 보인다. 원본끼리 어긋나 남은 작업이 달라지는 경우에만 답을 기다린다.

`requirements-phase2.md`처럼 단계별 파일이 따로 있으면 한 스펙으로 합칠지 별도 스펙으로 나눌지 먼저 묻는다.

## 3. 옮기기

### spec.json

```json
{
  "feature_name": "<폴더 이름>",
  "created_at": "<원본 작성일, ISO 8601>",
  "updated_at": "<지금>",
  "language": "ko",
  "phase": "tasks-generated",
  "approvals": {
    "requirements": { "generated": true, "approved": true },
    "design": { "generated": true, "approved": true },
    "tasks": { "generated": true, "approved": false }
  },
  "ready_for_implementation": false,
  "migrated_from": {
    "format": "writing-sdd-blueprints",
    "level": "converted",
    "source_commit": "<커밋 해시. _blueprint/에 복사했으면 null>"
  }
}
```

- `phase`는 있는 문서 중 마지막 단계다: `requirements-generated`, `design-generated`, `tasks-generated`.
- 등록이면 `level`은 `registered`다. 원본에 작업 목록 승인 기록이 있으면 `tasks.approved`도 `true`로 옮긴다. `note`도 적는다. kiroto 명령이 `spec.json`을 읽으므로 이 문장이 안내가 된다. 예: `"note": "구현 완료(2026-01-15 배포). 본문은 옛 형식이다. 요구사항을 더하기 전에 /kiroto-migrate <기능> 전환을 먼저 실행한다."`

### requirements.md

- 옛 요구사항 묶음 하나를 `### Requirement N: 이름` 하나로 옮긴다. 순서를 지키면 `FR-S2.1`이 2.1이 되어 찾기 쉽다.
- 번호 있는 항목 하나가 승인 기준 하나다. 한 항목에 조건이 여럿이면 나누고 같은 옛 번호를 붙인다. 묶음에만 번호가 있고 항목에 없으면 묶음 번호를 붙인다.
- EARS의 고정 표현은 영어로, 나머지는 원본 언어로 쓴다.

  ```markdown
  1. When CSV 경로가 없는 파일을 가리키면, the 합계 도구 shall 경로를 담은 오류를 한 번 보여 준다 [FR-S2.1]
  ```

- 비기능 요구사항도 Requirement로 옮긴다. 파일 이름이나 상수처럼 구현 방법만 정한 항목은 design.md로 옮기고 `migration.md`에 적는다.
- 범위 밖은 `## Boundary Context`의 Out of scope로 옮긴다. 배경, 사용자 결정, 가정, 효과 확인, 검증 계획, 변경 이력은 원래 제목으로 `## Requirements` 뒤에 남긴다.
- `[미확정: …]`은 문구 그대로 남긴다.

### design.md

본문과 제목을 그대로 두고 아래 세 절을 뒤에 더한다. 제목 수준은 `##`다.

- `## Boundary Commitments`: `This Spec Owns`, `Out of Boundary`, `Allowed Dependencies`, `Revalidation Triggers`. 원본의 범위와 제약에서 가져온다.
- `## File Structure Plan`: 옛 작업의 Files 목록을 모은다. 이미 만든 파일은 실제 경로를 확인한다.
- `## Requirements Traceability`: 새 요구사항 번호마다 담당 구성 요소와 설계 절을 적는다.

구현이 설계와 달라진 곳은 해당 절에 한 줄로 적고 `implemented.md`의 절을 가리킨다.

### tasks.md

```markdown
# Implementation Plan

- [x] 1. 파일 읽기
- [x] 1.1 CSV 읽기와 형식 검사 [Task 1]
  - _Requirements: 2.1, 2.2_

- [ ] 2. 합계 계산
- [ ] 2.1 분류별 합계를 계산한다 [Task 2]
  - 금액이 숫자가 아닌 행은 건너뛰고 그 개수를 센다
  - 건너뛸 행이 있는 파일과 없는 파일의 시험이 통과한다
  - _Requirements: 3.1_

## Manual Follow-ups

- 운영 배포와 결과 확인. 2.1이 끝난 뒤 사용자 승인을 받는다 [Task 7]

## Implementation Notes

- 금액은 Decimal로만 계산한다
```

- 완료한 작업은 옛 작업 하나당 `[x]` 한 줄과 `_Requirements:_`만 남긴다. 자세한 기록은 `implemented.md`에 있다.
- 남은 작업은 반드시 `2.1`처럼 하위 번호로 쓴다. `/kiroto-impl`은 하위 번호만 실행한다. 설명은 결과 중심으로 쓰고, 끝났는지 확인할 수 있는 조건을 한 줄 이상 넣는다. 파일 경로와 함수 이름은 design.md로 옮긴다.
- "실패하는 시험 쓰기 → 구현 → 커밋" 같은 절차 단계는 옮기지 않는다. `/kiroto-impl`이 같은 절차를 따른다. 단계에 적힌 시험 조건은 완료 조건으로 남긴다.
- 일부만 끝난 작업은 끝난 부분과 남은 부분으로 나누고 둘 다 같은 옛 번호를 붙인다.
- 다른 묶음의 작업에 의존하면 `_Depends: 1.2_`를 적는다. 병렬 표시 `(P)`는 원본이 병렬이라고 적었고 파일도 겹치지 않을 때만 `_Boundary:_`와 함께 붙인다.
- 수동 작업이나 답이 없는 `[미확정]`을 기다리는 작업에는 `_Blocked: <기다리는 것>_`을 붙인다.
- 취소하거나 폐기한 작업은 옮기지 않고 `migration.md`에 적는다. 문서 갱신 작업은 `## Manual Follow-ups`로 옮긴다.
- 모든 작업에 걸린 제약과, 남은 작업에 필요한 `implemented.md`의 교훈은 `## Implementation Notes`에 적는다.

### migration.md

전환할 때만 만든다. 원본 커밋, 승인 기록의 위치와 문구, 옮기지 않은 옛 번호와 이유, `[제안]`으로 채운 내용, 그대로 둔 파일을 적는다.

`implemented.md`와 `reviews/`, `external-requests/` 같은 나머지 파일은 그대로 둔다.

## 4. 로드맵

`docs/specs/<묶음>/roadmap.md`는 끝나지 않은 조각이 있을 때만 `docs/steering/roadmap.md`로 옮긴다. 형식은 `kiroto-discovery`의 roadmap.md 구조를 따르고, 조각 상태는 `- [x]`와 `- [ ]`로 쓴다. 파일이 이미 있으면 기존 항목을 지우지 않고 더한다. 원본 파일은 남긴다. 모두 끝났으면 옮기지 않는다고 보고한다.

## 5. 검사

```bash
python -X utf8 "${CLAUDE_SKILL_DIR}/scripts/spec_migrate.py" check docs/specs/<기능>
```

오류가 없을 때까지 고친다. 경고는 하나씩 판단해 고치거나 이유를 보고에 적는다. 검사는 형식과 번호만 본다. 남은 작업과 조건이 달린 요구사항은 원본과 나란히 읽어 뜻이 같은지 직접 확인한다.

## 6. 보고

수준, 요구사항과 작업 수(완료, 남음, 수동), 옮긴 승인과 근거, 옮기지 않은 항목, `[제안]`으로 채운 내용, 남은 경고를 보고한다.

전환이면 tasks.md 검토와 승인을 요청한다. 사용자가 승인한 뒤에만 `approvals.tasks.approved`를 `true`로 바꾸고 `/kiroto-impl <기능>`을 안내한다.

프로젝트 `CLAUDE.md`의 문서 규칙이 kiroto 형식과 어긋나면 고칠 문구를 제안만 한다. 커밋은 요청받았을 때만 한다.
