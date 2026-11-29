# ArborAI — Tree Service AI OS

해외(영어권·유럽·아시아) 수목관리(Tree Service) 업체를 위한 AI 견적·업무관리 SaaS입니다. 업체(고용주)와 소속 현장 기술자(작업자)가 한 워크스페이스에서 고객·작업·일정·견적을 관리하고, 현장 정보를 입력하면 **AI가 위험 요소를 분석해 견적 초안을 미리** 만들어 줍니다.

| 항목 | 내용 |
|---|---|
| 기간 | 2026.06 – 2026.09 (1인 개발) |
| 구성 | FastAPI 백엔드 · Next.js 웹 · Expo 기술자 앱 |
| 규모 | 코드 약 18,500줄, API 73개, 웹 페이지 32개, DB 테이블 21개 |
| 지역화 | 14개 locale(언어 10종, 아랍어 RTL), 지역별 통화·단가 |
| 테스트 | pytest 36개, Playwright E2E 15개 × 3 브라우저 |

## 무엇을 하나

| 사용자 | 할 수 있는 일 |
|---|---|
| 업체 Owner / Admin | 워크스페이스 생성, 직원 초대, 구독 결제, 지역·통화 설정, 보안 사고 대응 |
| Manager | 고객(CRM) 관리, AI 견적, 작업 생성·일정 배치, 견적 PDF |
| Technician (현장 기술자) | 모바일 앱에서 배정 작업 확인, 상태·체크리스트 갱신, 현장 사진 촬영 (오프라인에서도 기록) |

## AI 견적 미리보기

```mermaid
flowchart LR
    IN[현장 설명 · 수종 · 위치<br/>사진 URL · 점검 PDF] --> LLM[Gemini 1.5 Flash<br/>사실만 추출]
    LLM --> V{필수 28개 항목<br/>검증}
    V -->|누락| LLM
    V -->|통과| R[값 범위 보정]
    R --> P[가격 엔진 V3<br/>지역 단가·할증·마진]
    P --> FX[환율 변환<br/>현지 통화]
    FX --> Q[견적 초안<br/>항목별 금액 + 근거]
    R -->|신뢰도 낮음| H[사람 검토 필요 표시]
```

- **LLM은 사실만, 가격은 계산으로.** Gemini에 ISA 수목전문가 역할을 주고 수고, 흉고직경, 건강도, 기울기, 전선·건물 거리, 크레인·버킷트럭 필요 여부, 인원, 시간, 위험도 등 28개 항목만 JSON으로 뽑게 합니다. 가격은 출력하지 못하게 해서 환각 가격을 막습니다.
- **검증과 재시도.** 필수 항목이 빠지면 피드백을 붙여 최대 3회 다시 묻고, 값 범위를 자동 보정합니다.
- **사람 검토 라우팅.** 신뢰도 0.95 미만이면 검토 필요로 표시하고, 0.80 미만이면 승인할 수 없습니다.
- **결정론적 가격 엔진.** 지역 프로필 14개(인건비 단가, 출장·연료·폐기물·허가비, 장비 단가, 마진 22 – 24%, 보험 5%)로 계산합니다.
  - 인건비 = 인원 × 시간 × 단가
  - 위험 할증 = 인건비 × (위험도 / 10) × 0.45 × 난이도 계수
  - 응급·크레인·교통통제 할증, 보험, 목표 마진을 더해 항목별 금액과 설명을 만듭니다.
- **감사 스냅샷.** 적용 환율과 시각, 지역 프로필, 입력값, 비용 내역을 견적에 함께 저장해 나중에 금액이 왜 나왔는지 재현할 수 있습니다.
- **한 번에 작업 생성.** 분석 결과로 작업(Job)과 견적(Quote)을 함께 만들고 감사 로그를 남깁니다.

## 주요 기능

- **CRM·작업·견적**: 고객 관리와 메모, 작업 CRUD와 캘린더 일정, 견적 작성·수정과 작업 전환, WeasyPrint 견적 PDF
- **멀티테넌트**: 업체 1곳 = 테넌트 1개. 저장소 계층이 모든 쿼리에 tenant_id 필터를 걸고, PostgreSQL RLS가 같은 규칙을 DB에서 한 번 더 강제합니다. 앱은 RLS가 적용되는 제한된 DB 계정(`DATABASE_URL`)으로 접속하고, 스키마 소유 계정(`MIGRATION_DATABASE_URL`)은 마이그레이션에만 씁니다. 요청마다 트랜잭션에 테넌트를 지정하며, `/ready`의 `rls_enforced`로 적용 여부를 확인할 수 있습니다. 교차 테넌트 접근 차단 테스트가 있습니다.
- **RBAC**: Owner · Admin · Manager · Technician 4개 역할. 기술자는 작업 상태와 체크리스트만 수정할 수 있습니다.
- **인증·보안**: JWT(15분) + HttpOnly 쿠키 refresh 토큰 회전, TOTP 2단계 인증과 백업 코드, 12자 이상 비밀번호와 최근 3개 재사용 금지, 5회 실패 시 15분 잠금, 세션 강제 로그아웃, 로그인·가입 속도 제한
- **결제(Stripe)**: Checkout, 고객 포털, 플랜 변경·해지, 서명 검증과 이벤트 ID 기반 멱등 웹훅 처리
- **파일 업로드(Supabase Storage)**: 테넌트별 경로, 1시간 Signed URL, 20MB 제한, 확장자·MIME·매직넘버·이미지 손상 검사
- **이메일(Resend)**: 가입 환영, 이메일 인증, 비밀번호 재설정, 초대, 구독·청구서·체험 종료 안내 템플릿
- **지역화**: next-intl 14개 locale, 아랍어 RTL, 지역별 숫자·날짜 형식, Frankfurter 환율 24시간 캐시와 11개 통화 폴백, 구독 요금 현지 통화 표시
- **기술자 모바일 앱(Expo)**: 작업 목록·상세, 카메라 촬영, SecureStore 토큰 저장, 오프라인 변경 큐(AsyncStorage + NetInfo)
- **운영**: 구조화 JSON 로깅, `/metrics`(요청 수·지연·로그인 실패·속도 제한), Sentry, `/health`·`/ready`, 유지보수 모드·전체 세션 폐기·JWT 시크릿 교체 같은 사고 대응 API, DB 백업·복원 스크립트와 재해복구 계획

## 아키텍처

```mermaid
flowchart TB
    WEB[Next.js 15 웹<br/>:3000] -->|쿠키 인증| API
    APP[Expo 기술자 앱] -->|Bearer 토큰| API
    subgraph API[FastAPI :4000 /api/v1]
        MW[미들웨어<br/>로깅·보안 헤더·CORS·속도 제한·테넌트 판별]
        RT[도메인별 라우터<br/>API 73개] --> REPO[Repository<br/>tenant_id 필터 + RLS]
    end
    REPO --> DB[(PostgreSQL 15)]
    API --> GEM[Gemini API]
    API --> STR[Stripe]
    API --> SUP[Supabase Storage]
    API --> RES[Resend]
    API --> FXR[Frankfurter 환율]
```

- 로컬은 `docker-compose.yml`로 DB·API·웹 3개 서비스를 띄웁니다. API 컨테이너는 읽기 전용 파일시스템, 모든 권한 제거, CPU·메모리 제한으로 실행합니다.
- GitHub Actions에서 Bandit(SAST), pip-audit, pytest, `next build`를 돌리고, main 브랜치는 Docker 이미지를 AWS ECR에 올립니다.

## 기술 스택

| 분류 | 사용 기술 |
|---|---|
| 백엔드 | Python 3.11, FastAPI 0.111, SQLAlchemy 2.0, Alembic, Pydantic Settings, PyJWT, passlib(bcrypt), pyotp, slowapi, structlog |
| AI | Google Gemini 1.5 Flash (REST, httpx) |
| 웹 | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, next-intl, TanStack Query, axios |
| 모바일 | Expo 51, React Native 0.74, React Navigation, expo-image-picker, expo-secure-store |
| DB·스토리지 | PostgreSQL 15 (RLS), Supabase Storage |
| 외부 서비스 | Stripe, Resend, Frankfurter, Sentry |
| 문서 생성 | WeasyPrint, Pillow |
| 테스트 | pytest, Playwright (Chromium · Firefox · WebKit) |
| 인프라 | Docker, docker-compose, GitHub Actions, AWS ECR |

## 실행

```bash
cp .env.example .env
```

`.env`에 Gemini, Stripe, Supabase, Resend 키를 채웁니다. Gemini 키가 없으면 AI 분석은 입력값에서 결정적으로 만든 데모 응답을 돌려줍니다.

```bash
docker compose up --build
```

- 웹: http://localhost:3000
- API 문서(개발 모드): http://localhost:4000/docs

백엔드 테스트:

```bash
cd apps/api && pytest -q
```

웹 E2E 테스트:

```bash
cd apps/web && npx playwright test
```

## 폴더

| 경로 | 내용 |
|---|---|
| `apps/api/app/api/endpoints/` | API 라우터 (auth, users, customers, jobs, quotes, ai, billing, storage, incident 등) |
| `apps/api/app/services/` | AI 분석, 가격 엔진, 환율, 결제, 이메일, PDF, 스토리지 |
| `apps/api/app/repositories/` | 테넌트 격리 저장소 계층 |
| `apps/api/migrations/`, `alembic/` | DB 스키마와 RLS 정책 |
| `apps/web/` | Next.js 웹 앱, 14개 locale 메시지, E2E 테스트 |
| `apps/technician/` | Expo 기술자 모바일 앱 |
| `security/` | 자동 보안 점검 스크립트 (API 퍼징, 업로드 퍼징, 시크릿·의존성 스캔) |
| `operations/` | 백업·복원, 모니터링, 재해복구 계획, 컴플라이언스 문서 |

## 현재 상태와 한계

프로토타입 단계이며 실제 운영 배포는 하지 않았습니다.

- 사진은 URL을 프롬프트에 텍스트로 넣는 방식이라, 이미지 자체를 비전 모델로 분석하지는 않습니다.
- 견적 PDF는 생성까지만 하고 스토리지 업로드는 아직 연결하지 않았습니다.
- 아웃바운드 웹훅·API 키는 등록 기능만 있고, 플랜별 사용량 제한은 아직 적용하지 않았습니다.
- 기술자 앱은 백엔드 API 계약에 맞춰 연결했지만, 실기기(Expo)에서의 동작은 아직 확인하지 않았습니다. 현장 사진은 업로드한 파일 ID를 작업의 `checklists.photos`에 기록해 작업과 연결합니다.
- 보안 점검 스크립트는 OWASP ZAP 방식을 흉내 낸 자체 점검이며, ZAP 엔진을 직접 돌리지는 않습니다.
- 운영 전에 CORS 허용 범위를 실제 도메인으로 좁혀야 합니다.
