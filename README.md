# myAIEdu

**직장인을 위한 생성형 AI 8주 과정** — 강의록, 실습 가이드, 실습 코드(Python · HTML)

> 업무 생산성(1~3주) → 나의 브랜드(4~7주) → 경험의 비즈니스화(8주)

## 구성

| 경로 | 내용 |
|---|---|
| [`docs/curriculum/overview.md`](docs/curriculum/overview.md) | 8주 전체 로드맵 |
| [`docs/curriculum/week07/`](docs/curriculum/week07/) | 7주차 · 퍼스널 브랜딩 완성형 — [강의록](docs/curriculum/week07/lecture.md), [실습](docs/curriculum/week07/lab-guide.md) |
| [`docs/curriculum/week08/`](docs/curriculum/week08/) | 8주차 · 나의 경험, AI를 만나 비즈니스가 되다 — [강의록](docs/curriculum/week08/lecture.md), [실습](docs/curriculum/week08/lab-guide.md) |
| `src/back/` | Python 실습 코드 (Claude API, 데모 모드 지원) |
| `src/front/` | 실습 결과물 HTML 템플릿 (포트폴리오, 랜딩페이지) |
| `.claude/` | AI 에이전트용 작성 규칙(rules)과 주차 콘텐츠 생성 스킬(skills) |

## 빠른 시작

```bash
cd src/back

# 1) API 키 없이 바로 체험 (데모 모드)
python -m week07.brand_builder --demo
python -m week08.experience_to_business --demo
python -m week08.revenue_simulator

# 2) 실제 Claude API 사용
pip install -r requirements.txt
ant auth login            # 또는 ANTHROPIC_API_KEY 환경변수 설정
python -m week07.brand_builder --profile data/my_profile.json
```

결과물은 `src/back/output/`에 저장됩니다 (git 추적 제외). HTML 파일은 브라우저로 바로 열 수 있습니다.

## 테스트

```bash
cd src/back
python -m unittest discover -s tests -v
```

## 실습 코드 개요

| 스크립트 | 하는 일 | 결과물 |
|---|---|---|
| `week07/brand_builder.py` | 프로필 → 브랜드 키트 → 게시물 초안 → 포트폴리오 | JSON, MD, CSV, HTML |
| `week08/experience_to_business.py` | 경험 → 아이디어 평가 → 린 캔버스·MVP·가격·검증 → 랜딩페이지 | JSON, MD, HTML |
| `week08/revenue_simulator.py` | 가격·전환율 가정 → 3개 시나리오 12개월 시뮬레이션 (AI 미사용) | MD, CSV |

모델: Claude Opus 5.5 (`claude-opus-5-5`), 구조화 출력(JSON Schema), 서버 측 거절 폴백 사용.
