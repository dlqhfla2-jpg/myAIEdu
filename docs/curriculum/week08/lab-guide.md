# 8주차 실습 가이드 — 경험을 비즈니스로: 설계안 · 랜딩페이지 · 수익 시뮬레이션

> 소요 시간: 실습 ① 30분 + 실습 ② 35분
> 결과물: 아이디어 평가표, 비즈니스 설계안(JSON), 설계 리포트(MD), 사전신청 랜딩페이지(HTML), 수익 시뮬레이션(MD/CSV)

## 0. 준비물·사전 설정

| 항목 | 내용 |
|---|---|
| 필수 | Python 3.10 이상, 웹 브라우저, 7주차 결과물(포지셔닝, 시그니처 오퍼) |
| 입력 자료 | 4주차 STAR 경험 카드 중 대표 3개, 주당 가용 시간, 초기 예산 |
| 선택 | Claude API 사용 권한 (없으면 `--demo`) |

```bash
cd src/back
pip install -r requirements.txt   # 실제 API를 쓸 때만
# 인증: `ant auth login` (권장) 또는 ANTHROPIC_API_KEY 환경변수
```

## 1. 실습 흐름 한눈에 보기

```
경험 JSON ─▶ ① 경험 자산화 + 아이디어 3개 점수화 (구조화 출력)
               ▼
            ② 아이디어 선택 (합계 1위, 동점이면 '절실함' 우선 / --idea 로 직접 지정)
               ▼
            ③ 린 캔버스 · MVP · 가격 3단 · 검증 실험 · 랜딩 카피 (구조화 출력)
               ▼
            ④ 1분 피치 + 90일 로드맵 (마크다운)
               ▼
            ⑤ 랜딩페이지 (src/front/week08/business-landing.html + 데이터)

가격·전환율 가정 JSON ─▶ revenue_simulator.py ─▶ 보수/기본/낙관 12개월 시뮬레이션
```

## 2. 실습 ① — 경험에서 비즈니스 설계안까지

### Step 1. 데모로 흐름 익히기 (5분)

```bash
python -m week08.experience_to_business --demo
```

**확인 포인트**: 터미널에 아이디어 평가표가 출력되고, `output/`에 4개 파일이 생깁니다.

| 파일 | 내용 |
|---|---|
| `week08_ideas.json` | 경험 자산 분해 + 아이디어 3개와 점수 |
| `week08_business_plan.json` | 린 캔버스·MVP·가격·검증 실험·랜딩 카피·리스크 |
| `week08_business_report.md` | 평가표 + 1분 피치 + 90일 로드맵 + 이번 주 할 일 |
| `week08_landing.html` | 사전신청 랜딩페이지 (브라우저로 열기) |

### Step 2. 내 경험 입력 파일 만들기 (10분)

```bash
cp data/week08_experience_sample.json data/my_experience.json
```

| 필드 | 쓰는 법 |
|---|---|
| `positioning_statement` | 7주차 확정본 그대로 |
| `experiences[]` | STAR 카드 3개. `situation`/`action`/`result`는 **회사명·고객명·내부 수치 없이** |
| `experiences[].skills` | 그 경험에서 쓴 역량 2~3개 |
| `constraints.weekly_hours` | 현실적인 주당 시간 (과대평가 금지!) |
| `constraints.initial_budget_krw` | 첫 3개월에 쓸 수 있는 돈 |
| `signature_offers_from_week07` | 7주차 브랜드 키트의 시그니처 오퍼 |

### Step 3. 실행하고 아이디어 고르기 (10분)

```bash
python -m week08.experience_to_business --input data/my_experience.json
```

평가표를 보고 점수에 동의하지 않는다면, 원하는 번호로 다시 실행합니다.

```bash
python -m week08.experience_to_business --input data/my_experience.json --idea 2
```

**확인 포인트**
- 점수의 근거(`score_reason`)에 동의하는가? AI 점수는 **토론의 출발점**일 뿐입니다.
- 선택한 아이디어의 고객이 "실제로 이름을 떠올릴 수 있는 사람 3명"이 있는가?

> **코드 없이 진행하는 경우**: 강의록 4.2의 프롬프트 템플릿 ①로 아이디어를 받고,
> 이어서 아래 프롬프트로 설계안을 받으세요.
> ```text
> 선택한 아이디어: [ ]
> 이 아이디어로 ① 린 캔버스 9칸(각 2~3개 항목) ② 2주 안에 만들 MVP와 도구
> ③ 입문/표준/프리미엄 가격(가정임을 명시) ④ 검증 실험 3개(가설·방법·숫자 성공 기준·기간)
> ⑤ 사전신청 랜딩페이지 카피(헤드라인, 서브헤드, 혜택 3, 진행 방식, FAQ 3, 버튼 문구)
> ⑥ 직장인 부업 관점 리스크 3개와 대응을 작성해 주세요. 허위 후기·성과 보장 문구는 금지합니다.
> ```

### Step 4. 설계안 검토 (5분)

`week08_business_plan.json`을 열고 아래를 점검합니다.

| 점검 | 질문 |
|---|---|
| 일관성 | 린 캔버스의 '문제'와 랜딩페이지 '혜택'이 서로 대응하는가? |
| 검증 가능성 | 검증 실험의 성공 기준이 숫자인가? 기간 안에 할 수 있는가? |
| 정직성 | 랜딩 카피에 과장·보장 표현, 지어낸 후기가 없는가? |
| 리스크 | 겸업 규정 확인이 리스크 목록과 90일 로드맵 1주차에 있는가? |

## 3. 실습 ② — 숫자로 점검하고 랜딩페이지 다듬기

### Step 5. 수익 시뮬레이션 (10분)

```bash
python -m week08.revenue_simulator
```

1. `data/week08_revenue_assumptions.json`을 복사해 `data/my_assumptions.json`을 만들고,
   `product.price_krw`에는 설계안의 **표준** 가격, `hours_per_sale`에는 준비~사후관리까지 포함한 실제 시간을 넣습니다.
2. `max_sales_per_month`는 `주당 가용 시간 × 4 ÷ 건당 시간`을 넘지 않게 정합니다.
3. 실행합니다.
   ```bash
   python -m week08.revenue_simulator --assumptions data/my_assumptions.json
   python -m week08.revenue_simulator --assumptions data/my_assumptions.json --price 490000   # 가격 비교
   ```

**읽는 법** (`output/week08_revenue_report.md`)

| 지표 | 의미 | 생각해 볼 질문 |
|---|---|---|
| 시간당 순이익 | 누적 순이익 ÷ 투입 시간 | 내 휴식·본업 시급과 비교해 가치가 있는가? |
| 흑자 전환 | 누적 순이익이 0을 넘는 달 | 보수 시나리오에서도 전환되는가? |
| 상한 도달 | 수요가 내 시간 한계를 넘는 달 | 일찍 닿으면 → 가격 인상·온라인화·상품형 전환 |

> ※ 시뮬레이터는 세금과 겸업 규정을 반영하지 않습니다. 판매 수는 기대값이라 소수가 나올 수 있습니다.
> 월별 상세는 `output/week08_revenue_monthly.csv`를 스프레드시트로 열어 그래프로 그려 보세요.

### Step 6. 랜딩페이지 다듬기 (15분)

`output/week08_landing.html`을 브라우저로 열고:

1. 헤드라인을 **고객이 쓰는 말**로 바꿨는가? (동료에게 5초 보여 주고 무엇을 파는지 맞히게 해 보기)
2. 가격 카드의 '가정 가격' 표시는 검증 전까지 유지합니다.
3. **실습용 폼은 아무 데이터도 전송하지 않습니다.** 실제로 공개하려면 사용 중인 설문/폼 도구의 임베드 코드로 교체하고,
   개인정보 수집·이용 동의 문구를 추가하세요.
4. 페이지 데이터를 고친 뒤 다시 만들려면 `week08_business_plan.json`을 수정하고 아래를 실행합니다.
   ```bash
   python -c "
   from common.llm_client import load_json, render_front_template, save_text
   plan = load_json('output/week08_business_plan.json')
   ideas = load_json('output/week08_ideas.json')
   from week08.experience_to_business import select_idea
   data = {'founder': '[내 이름]', 'selected_idea': select_idea(ideas['ideas'], None), **plan}
   print(save_text('week08_landing.html', render_front_template('week08/business-landing.html', data)))
   "
   ```

### Step 7. 1분 피치 리허설 (10분)

`week08_business_report.md`의 피치를 내 말로 고친 뒤 **타이머를 켜고 소리 내어** 연습합니다.

| 체크 | ☐ |
|---|---|
| 첫 10초 안에 고객의 문제가 나오는가 | ☐ |
| "왜 나인가"에 실제 경험 1개가 들어가는가 | ☐ |
| 마지막에 듣는 사람이 할 행동 1개를 요청하는가 | ☐ |
| 60초 이내인가 | ☐ |

## 4. 예시 입력 / 출력

**입력** (`data/week08_experience_sample.json` 일부)
```json
{
  "situation": "팀원들이 생성형 AI를 쓰고 싶어 했지만 보안 우려로 사용을 망설임",
  "action": "보안팀과 협의해 '넣으면 안 되는 정보' 기준과 사용 가이드를 작성, 팀 교육 3회 진행",
  "result": "가이드가 다른 부서에도 공유됨",
  "skills": ["교육 설계", "이해관계자 설득", "문서화"]
}
```

**출력** (터미널 평가표)
```
| # | 아이디어 | 유형 | 적합도 | 절실함 | 시간 | 저비용 | 합계 |
| 1 | B2B 마케터용 AI 프롬프트 키트 | 상품형 | 5 | 3 | 5 | 5 | **18** |
| 2 | 팀 맞춤 AI 업무 가이드 워크숍 | 서비스형 | 5 | 5 | 3 | 5 | **18** |
| 3 | 현업 AI 루틴 뉴스레터 | 콘텐츠형 | 4 | 2 | 4 | 5 | **15** |
  선택: 팀 맞춤 AI 업무 가이드 워크숍 (18점)   ← 동점 → 절실함 5 > 3
```

## 5. 자주 막히는 지점

| 증상 | 원인 / 해결 |
|---|---|
| `API 크레딧이 부족합니다` | Console 조직에 크레딧이 없음. platform.claude.com → Settings → Billing에서 충전 (거절된 요청은 청구되지 않음), 또는 `--demo`로 진행 |
| `--idea 는 1~3 사이로 지정하세요` | 아이디어 번호는 평가표의 `#` 열 (1부터 시작) |
| 아이디어가 너무 거창함 | `constraints.weekly_hours`와 예산을 현실적으로 다시 적고, `notes`에 "주말 하루만 가능" 같은 조건 추가 |
| 시뮬레이션 결과가 지나치게 낙관적 | 전환율 가정을 낮추고, `hours_per_sale`에 준비·이동·사후관리 시간을 포함 |
| `요청이 거절되었습니다` | 입력에 민감한 내용이 있는지 확인하고 표현을 일반화해 재시도 |
| `ModuleNotFoundError` | `src/back` 폴더에서 `python -m week08.<스크립트>` 형식으로 실행 |

## 6. 확장 미션 (선택)

1. **두 번째 아이디어 비교**: `--idea`로 다른 아이디어의 설계안도 만들어 린 캔버스를 나란히 비교해 보세요.
2. **인터뷰 질문지 생성**: 설계안의 검증 실험 2번을 위한 15분 고객 인터뷰 질문지(유도 질문 없이)를 AI로 만들어 보세요.
3. **상품형 전환 시뮬레이션**: 서비스형(워크숍)과 상품형(키트, `hours_per_sale` 작게, `max_sales_per_month` 크게) 가정 파일을 각각 만들어 시간당 순이익을 비교해 보세요.
4. **코드 확장**: `revenue_simulator.py`에 '월 이탈률(구독형)' 항목을 추가해 뉴스레터 유료 구독 모델을 시뮬레이션해 보세요.
