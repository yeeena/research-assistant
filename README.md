# Research Paper Assistant

학술 논문 검색, 다운로드, 분석을 한 곳에서 할 수 있는 웹 애플리케이션입니다.

- **MCP 기반 아키텍처**: 실제 논문 데이터를 외부 API(arXiv, Crossref, Semantic Scholar)에서 조회
- **LLM 분석**: Claude를 통한 한국어 논문 분석
- **합법적 다운로드**: Open Access PDF만 지원

## 아키텍처

```
┌─────────────────┐
│  Next.js 앱     │
│   (Port 3000)   │
└────────┬────────┘
         │ HTTP
┌────────▼────────┐
│  API Routes     │
│  (프록시)       │
└────────┬────────┘
         │ HTTP
┌────────▼────────────────┐
│  FastAPI MCP Server     │
│  (Port 8000)            │
├─────────────────────────┤
│ ├─ arXiv 검색          │
│ ├─ Crossref 검색       │
│ ├─ Semantic Scholar    │
│ ├─ PDF 다운로드        │
│ ├─ PDF 텍스트 추출     │
│ └─ Claude 분석        │
└─────────────────────────┘
```

## 시작하기

### 요구사항

- Python 3.11+
- Node.js 20+
- Claude API 키 (Anthropic)

### 로컬 개발 (권장)

#### 1. 저장소 복제

```bash
cd research_assistant
```

#### 2. `.env` 파일 생성

```bash
cp .env.example .env
```

그리고 `ANTHROPIC_API_KEY`를 입력하세요.

#### 3. MCP Server 시작

```bash
cd mcp_server
python -m pip install -r requirements.txt
uvicorn server:app --reload --port 8000
```

Health check:
```bash
curl http://localhost:8000/health
```

#### 4. Frontend 시작 (새 터미널)

```bash
cd frontend
npm install
npm run dev
```

브라우저에서 `http://localhost:3000` 열기

---

### Docker로 실행

```bash
# .env 파일 준비
cp .env.example .env
# (ANTHROPIC_API_KEY 입력)

# 컨테이너 시작
docker-compose up --build

# 접속
# Frontend: http://localhost:3000
# API: http://localhost:8000/health
```

---

## 사용법

### 1. 논문 검색

- **검색어 입력**: 연구 주제를 자연어로 입력
- **필터 설정**:
  - 검색 개수 (5/10/20)
  - 연도 범위
  - 출처 선택 (arXiv, Crossref, Semantic Scholar)
- **검색 클릭**: 결과 확인

### 2. PDF 다운로드

- 논문 카드의 **"PDF 가져오기"** 버튼 클릭
- arXiv 논문은 자동 다운로드
- Crossref/S2는 Open Access PDF만 다운로드 가능

### 3. 논문 분석

- PDF를 다운로드한 논문의 **"분석"** 버튼 클릭
- 프리셋 질문 또는 직접 질문 입력
- Claude가 한국어로 분석 결과 제공 (5~30초 소요)

### 4. 저장된 논문 관리

- 상단 "저장된 논문" 탭에서 다운로드한 PDF 목록 확인
- 재분석, 삭제 가능

---

## API 엔드포인트

### MCP Server (http://localhost:8000)

```
POST /tools/search_papers
  입력: { query, limit, year_from, year_to, sources }
  출력: { papers, total }

POST /tools/fetch_pdf
  입력: { paper_id, doi, pdf_url }
  출력: { success, file_path, size, reason }

POST /tools/extract_text
  입력: { file_path, max_chars }
  출력: { text, truncated, char_count, page_count }

POST /tools/analyze_paper
  입력: { text, question }
  출력: { answer }

GET /tools/list_papers
  출력: { papers }

DELETE /tools/delete_paper/{filename}
```

### Next.js API Routes (http://localhost:3000/api)

```
/api/search      - POST
/api/papers      - GET, DELETE
/api/fetch-pdf   - POST
/api/extract     - POST
/api/analyze     - POST (120s timeout)
```

---

## 폴더 구조

```
research-paper-assistant/
├── mcp_server/
│   ├── server.py              # FastAPI 앱
│   ├── config.py              # 설정
│   ├── models.py              # Pydantic 모델
│   ├── tools/
│   │   ├── search_papers.py
│   │   ├── get_paper_details.py
│   │   ├── fetch_pdf.py
│   │   ├── extract_text.py
│   │   ├── analyze_paper.py
│   │   └── providers/
│   │       ├── arxiv.py
│   │       ├── crossref.py
│   │       └── semantic_scholar.py
│   ├── services/
│   │   ├── normalize.py
│   │   ├── dedupe.py
│   │   └── storage.py
│   ├── storage/
│   │   ├── papers/        # 다운로드된 PDF
│   │   └── cache/         # 검색 캐시
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── app/
│   │   ├── page.tsx           # 메인 페이지
│   │   ├── layout.tsx
│   │   ├── globals.css
│   │   └── api/               # Next.js API Routes
│   ├── components/
│   │   ├── search-form.tsx
│   │   ├── paper-card.tsx
│   │   ├── analysis-panel.tsx
│   │   └── stored-papers-list.tsx
│   ├── lib/
│   │   ├── types.ts           # TypeScript 타입
│   │   └── mcp-client.ts      # API 클라이언트
│   ├── package.json
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   ├── Dockerfile
│   └── postcss.config.js
│
├── .env.example
├── docker-compose.yml
└── README.md (이 파일)
```

---

## 환경변수

| 변수 | 설정 위치 | 설명 |
|------|---------|------|
| `ANTHROPIC_API_KEY` | `.env` | Claude API 키 |
| `MCP_SERVER_PORT` | `.env` | MCP 서버 포트 (기본: 8000) |
| `STORAGE_BASE_PATH` | `.env` | PDF 저장 경로 |
| `MCP_SERVER_URL` | `.env` | 프론트에서 MCP 서버 위치 |
| `CLAUDE_MODEL` | `.env` | 사용할 Claude 모델 (기본: claude-opus-4-5) |

---

## 성능 및 한계

### 성능

- **검색**: 3~10초 (3개 출처 병렬 호출)
- **다운로드**: 1~5초 (PDF 크기에 따라)
- **텍스트 추출**: 2~10초 (PDF 페이지 수에 따라)
- **분석**: 5~30초 (Claude API 응답 시간)
- **캐싱**: 검색 결과는 1시간 캐싱

### 알려진 한계

| 한계 | 대책 |
|------|------|
| 인증 미지원 | 로컬/팀 개발용으로만 사용 |
| 로컬 저장소만 | 클라우드 동기화 필요 시 업그레이드 필요 |
| SQLite 없음 | 논문 메타데이터는 JSON 기반 |
| Semantic Scholar 제한 | ~100 req/5min (캐싱으로 회피 가능) |
| PDF만 지원 | 스캔본 또는 이미지 기반 논문 미지원 |

---

## 다음 개선 사항

- [ ] 사용자 인증 (로그인/회원가입)
- [ ] 클라우드 저장소 (AWS S3, Google Cloud Storage)
- [ ] 데이터베이스 통합 (PostgreSQL)
- [ ] 논문 추천 시스템
- [ ] 검색 히스토리 / 북마크
- [ ] 협업 기능 (공유, 코멘트)
- [ ] OCR 지원 (스캔본 논문)
- [ ] 다국어 지원
- [ ] Mobile 앱

---

## 개발

### 로깅

MCP Server는 INFO 레벨로 로그를 출력합니다.

```bash
# 상세 로그 보기
LOGLEVEL=DEBUG uvicorn server:app --reload
```

### 테스트

```bash
# Python 테스트
cd mcp_server
pytest

# TypeScript 린트
cd frontend
npm run lint
```

---

## 안전성

- ✅ Claude API 키는 백엔드에서만 관리 (프론트에 노출 안 함)
- ✅ Sci-Hub/불법 미러 차단
- ✅ 경로 traversal 방지
- ✅ PDF 크기 제한 (기본 50MB)
- ✅ HTTPS 검증
- ✅ 타입 안전성 (TypeScript strict + Pydantic)

---

## 라이선스

MIT

---

## 문의

이 프로젝트는 교육 및 연구 목적으로 만들어졌습니다.
