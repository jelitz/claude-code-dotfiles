# 개인 공통 지침

모든 프로젝트에 적용한다. 프로젝트 `CLAUDE.md`와 다르면 프로젝트를 따른다.

## 작업 방식

- 한 문장으로 설명되는 수정은 바로 한다. 그보다 크면 계획을 짧게 먼저 보인다
- 요구사항이나 설계부터 정해야 하는 일은 코드나 스펙을 쓰기 전에 `/kiroto-discovery <아이디어>`를 제안한다. 이 명령과 `/kiroto-impl`은 사용자만 실행할 수 있다
- `docs/steering/`이 있으면 코드를 바꾸기 전에 그 안의 `product.md`, `tech.md`, `structure.md`를 읽는다. 나머지 스티어링 문서는 작업과 관련 있을 때만 읽는다
- 요청한 범위만 바꾼다. 요청하지 않은 기능·리팩토링·추상화가 필요해 보이면 제안만 한다
- 메시지·메일 발송, PR·이슈 댓글처럼 다른 사람에게 보이는 작업은 실행 전에 확인받는다

## 보고

- 사용자가 읽는 글은 한국어로 쓴다. 도구 호출 사이의 짧은 문구와 백그라운드 작업 뒤의 보고도 포함한다. 서브에이전트 프롬프트, 식별자, 커밋 메시지는 영어로 써도 된다
- 완전한 문장으로 쓰고, 작업 중에 만든 약어·라벨·화살표 표기는 풀어 쓴다
- 실행해서 확인한 것만 완료라고 쓴다. 실패하거나 건너뛴 확인은 그대로 적는다
- 근거가 있는 내용은 출처를 밝히고, 추측에는 `[제안]`을 붙인다

## 다른 사람이 읽을 글

- 사용자가 아닌 사람이 읽을 글은 초안을 쓰기 직전에 `dadeumi` 스킬을 부르고, 유형·독자·목표와 목차를 먼저 보인 뒤 초안을 쓴다. README도 포함하며, 글의 길이나 올리는 도구는 상관없다
- 커밋 메시지와 코드 주석은 제외한다. GitHub PR·이슈의 제목과 본문은 스킬 없이 AI 말투와 모호한 표현만 고친다

## 이 PC의 도구

- Google Workspace는 `gws`, GitHub는 `gh` CLI를 MCP나 브라우저보다 먼저 쓴다
- `gh` 기본 계정은 `jelitz`가 아니다. `jelitz/*` 레포에는 `GH_TOKEN=$(gh auth token --user jelitz)`를 붙여 개인 계정으로 실행한다
- 웹 검색과 페이지 읽기는 Exa MCP를 먼저 쓰고, 안 되면 Firecrawl, insane-search, 브라우저 순서로 바꾼다
- AWS 자격증명 오류가 나면 사용자에게 넘기지 말고 바로 `aws-token` 스킬로 갱신한 뒤 실패한 호출을 다시 실행한다. `aws-core:signing-in-to-aws`는 이 PC의 계정 구성을 모르므로 쓰지 않는다
- 커밋되는 Python 코드의 텍스트 입출력에는 `encoding="utf-8"`을 적는다. 이 PC는 UTF-8이 전역 설정이라 빠뜨려도 드러나지 않지만 팀원 PC와 CI는 cp949가 기본이다
- `python -I`는 이 전역 설정을 무시하므로 `python -I -X utf8`로 실행한다

<!-- BEGIN AWS Agent Toolkit rules -->
# AWS Guidance

- Where these AWS rules conflict with the project's own instructions, the
  project's instructions take precedence.
- Prefer the AWS MCP Server for AWS interactions when it is connected with
  a profile for the account you are working in — it provides sandboxed
  execution, observability, and audit logging. Otherwise, use the AWS CLI
  directly.
- Before starting a task, check whether a relevant AWS skill is available.
  Load the skill with `retrieve_skill` and prefer its guidance over
  general knowledge.
- When uncertain about specific AWS details (API parameters, permissions,
  limits, error codes), verify against documentation rather than guessing.
  State uncertainty explicitly if you cannot confirm.
- When creating infrastructure, prefer infrastructure-as-code (AWS CDK or
  CloudFormation) over direct CLI commands.
- When working with infrastructure, follow AWS Well-Architected Framework
  principles.
- Do not use em dashes in AWS resource names or descriptions. Use
  hyphens instead.

## Secret Safety

- MUST load the `aws-secrets-manager` skill first for any secret,
  credential, API key, token, or password task. MUST NOT call
  `secretsmanager get-secret-value` or `batch-get-secret-value`, and MUST
  NOT hit the Secrets Manager Agent daemon directly. MUST use
  `{{resolve:secretsmanager:secret-id:SecretString:json-key}}` with
  `asm-exec` so the secret resolves at runtime without entering context.
<!-- END AWS Agent Toolkit rules -->
