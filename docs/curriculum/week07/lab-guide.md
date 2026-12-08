# 7주차 실습 가이드 — AI 브랜드 키트 & 포트폴리오 만들기

> 소요 시간: 실습 ① 30분 + 실습 ② 40분
> 결과물: 브랜드 키트(JSON), 게시물 초안(MD), 4주 캘린더(CSV), 포트폴리오 페이지(HTML)

## 0. 준비물·사전 설정

| 항목 | 내용 |
|---|---|
| 필수 | Python 3.10 이상, 웹 브라우저 |
| 선택 | Claude API 사용 권한 (없으면 **데모 모드**로 진행) |
| 입력 자료 | 6주차 페르소나·핵심 메시지, 경력 하이라이트 3개 |

```bash
# 저장소 루트에서
cd src/back
pip install -r requirements.txt   # 실제 API를 쓸 때만 필요
```

**API 인증 (실제 모드만)**
- 권장: 터미널에서 `ant auth login` 실행 후 브라우저에서 로그인 (Claude Console 계정)
- 또는: 환경변수 `ANTHROPIC_API_KEY` 설정 (`.env.example` 참고, 키는 절대 커밋 금지)

> **API 키가 없어도 괜찮습니다.** 모든 명령 뒤에 `--demo`를 붙이면 미리 준비된 샘플 응답으로 전체 흐름을 그대로 체험할 수 있습니다.
> 이 경우 실습 ①의 '프롬프트 직접 실행' 방식(Step 2-B)으로 내 결과물을 만드세요.

## 1. 실습 흐름 한눈에 보기

```
내 프로필 JSON ──▶ ① 브랜드 키트 (구조화 출력)
                    │
                    ├─▶ ② 소개글·게시물 초안 (마크다운)
                    ├─▶ ③ 4주 콘텐츠 캘린더 (CSV)
                    └─▶ ④ 포트폴리오 페이지 (src/front 템플릿 + 데이터)
```

## 2. 실습 ① — 브랜드 키트 생성

### Step 1. 데모로 흐름 익히기 (5분)

**목표**: 어떤 결과물이 나오는지 먼저 확인합니다.

```bash
python -m week07.brand_builder --demo
```

**확인 포인트**: `src/back/output/` 폴더에 다음 4개 파일이 생겼는지 확인합니다.

| 파일 | 열어 보는 방법 |
|---|---|
| `week07_brand_kit.json` | 에디터 |
| `week07_content_drafts.md` | 에디터 / 마크다운 미리보기 |
| `week07_content_calendar.csv` | 엑셀·구글 시트 (한글 깨짐 방지 처리됨) |
| `week07_portfolio.html` | 브라우저로 더블클릭 |

### Step 2-A. 내 프로필로 실행 (실제 API, 15분)

**목표**: 내 정보로 브랜드 키트를 생성합니다.

1. 샘플을 복사해 내 파일을 만듭니다.
   ```bash
   cp data/week07_profile_sample.json data/my_profile.json
   ```
2. `data/my_profile.json`을 열어 값을 바꿉니다.

   | 필드 | 쓰는 법 |
   |---|---|
   | `current_role` | 회사명 대신 "중견 제조기업"처럼 일반화 |
   | `career_highlights` | 4주차 STAR 카드의 결과 위주 3개. **수치는 공개 가능한 것만** |
   | `strengths` | 5주차 강점 키워드 |
   | `target_audience` | 6주차 페르소나를 한 줄로 |
   | `preferred_channels` | 실제로 운영할 채널 2~3개 |

3. 실행합니다.
   ```bash
   python -m week07.brand_builder --profile data/my_profile.json
   ```

**확인 포인트**
- 포지셔닝 문장이 "나는 [대상]이 [문제]를 [방법]으로…" 형식인가?
- 내가 쓰지 않은 성과·수치가 들어가 있지 않은가? (있다면 삭제)

### Step 2-B. 코드 없이 프롬프트로 실행 (데모 모드 사용자)

Claude 등 사용 중인 AI 채팅 도구에 아래 프롬프트를 붙여넣습니다. (코드 안의 `BRAND_KIT_PROMPT`와 같은 내용입니다.)

```text
당신은 직장인의 퍼스널 브랜딩을 돕는 브랜드 전략가입니다.
수강생이 제공한 사실만 근거로 사용하고, 없는 성과·수치·자격을 지어내지 마세요.
회사 기밀이나 고객사 실명이 드러나지 않게 일반화하세요.

아래 프로필로 '퍼스널 브랜드 키트'를 만들어 주세요.
[내 프로필 붙여넣기]

항목: 포지셔닝 스테이트먼트(1문장), 태그라인(15자 내외), 핵심 키워드 3개,
브랜드 스토리(4문장), 톤앤매너(Do 3 / Don't 3), 컬러 3개(#RRGGBB),
채널별 소개 문구, 시그니처 오퍼 2~3개, 콘텐츠 필러 3개(예시 주제 각 3개),
4주 × 주 2회 콘텐츠 캘린더(채널·형식·주제·첫 문장), 발행 전 셀프 점검 항목 5개
```

결과를 받은 뒤 `output/week07_brand_kit.json`의 형식에 맞춰 직접 옮겨 적으면 포트폴리오 페이지에도 반영할 수 있습니다 (Step 4 참고).

## 3. 실습 ② — 게시물 완성과 포트폴리오 다듬기

### Step 3. 게시물 초안 편집 (20분)

**목표**: `week07_content_drafts.md`의 게시물 2개를 '내 목소리'로 바꿉니다.

강의록 4.4의 편집 4단계를 적용하세요.

| 단계 | 할 일 | 체크 |
|---|---|---|
| 사실 확인 | AI가 덧붙인 수치·사례 표시 후 삭제/확인 | ☐ |
| 경험 주입 | 문단마다 실제 장면 1문장 | ☐ |
| 말투 교정 | 소리 내어 읽고 어색한 단어 교체 | ☐ |
| 체크리스트 | `consistency_checklist` 5개 통과 | ☐ |

> 과제 제출 시 **AI 원문과 수정본을 나란히** 제출합니다 (편집 품질 평가).

### Step 4. 포트폴리오 페이지 수정 (15분)

**목표**: 페이지가 나를 정확히 보여 주도록 다듬습니다.

- 방법 1 (권장): `output/week07_brand_kit.json`을 직접 고친 뒤 페이지만 다시 만들기
  ```bash
  python -c "
  import json
  from common.llm_client import load_json, render_front_template, save_text
  from week07.brand_builder import build_page_data
  profile = load_json('data/my_profile.json')
  kit = load_json('output/week07_brand_kit.json')
  print(save_text('week07_portfolio.html', render_front_template('week07/brand-portfolio.html', build_page_data(profile, kit))))
  "
  ```
- 방법 2: `src/front/week07/brand-portfolio.html`을 복사해 `page-data` JSON 블록을 직접 편집하고 브라우저로 열기

**확인 포인트**
- 모바일 화면(브라우저 개발자도구 → 기기 모드)에서도 읽기 편한가?
- 컬러를 바꿨다면 글자와 배경의 대비가 충분한가?
- 공개용이라면 톤앤매너·캘린더·컬러 섹션을 지웠는가?

### Step 5. 피어 리뷰 (20분)

짝과 페이지를 바꿔 보고 아래 질문에 답해 줍니다.
1. 30초 본 뒤, 이 사람은 **누구에게 어떤 도움**을 주는 사람인가요?
2. 가장 믿음이 가는 근거는 무엇인가요? 부족한 근거는?
3. 다음 주에 비즈니스로 연결된다면, 어떤 시그니처 오퍼에 돈을 낼 것 같나요?

## 4. 예시 입력 / 출력

**입력** (`data/week07_profile_sample.json` 일부)
```json
{
  "current_role": "중견 제조기업 마케팅팀 9년차 과장",
  "strengths": ["복잡한 기술을 쉬운 말로 설명", "데이터 기반 의사결정", "교육·퍼실리테이션"],
  "target_audience": "생성형 AI를 업무에 도입하려는 중소·중견 B2B 기업 실무자"
}
```

**출력** (`output/week07_brand_kit.json` 일부)
```json
{
  "positioning_statement": "나는 생성형 AI 도입을 고민하는 B2B 실무자가 막막함을 실행 가능한 업무 루틴으로 바꾸도록 돕는 '현업형 AI 마케팅 코치'입니다.",
  "tagline": "현업의 언어로 푸는 AI",
  "core_keywords": ["현업형 AI", "B2B 마케팅", "쉬운 설명"]
}
```

## 5. 자주 막히는 지점

| 증상 | 원인 / 해결 |
|---|---|
| `anthropic 패키지가 없습니다` | `pip install -r requirements.txt` 실행, 또는 `--demo`로 진행 |
| `API 크레딧이 부족합니다` | Console 조직에 크레딧이 없음. platform.claude.com → Settings → Billing에서 충전 (거절된 요청은 청구되지 않음), 또는 `--demo`로 진행 |
| `인증에 실패했습니다` | `ant auth login` 또는 `ANTHROPIC_API_KEY` 설정 확인 |
| `ModuleNotFoundError: common` | 반드시 `src/back` 폴더에서 `python -m week07.brand_builder` 형식으로 실행 |
| CSV가 엑셀에서 깨짐 | 파일은 UTF-8 BOM으로 저장됩니다. 구글 시트에서는 '가져오기' 사용 |
| 페이지 색이 안 바뀜 | `hex`가 `#RRGGBB` 6자리 형식이 아니면 기본 색이 유지됩니다 |
| 결과가 너무 무난함 | 프로필의 `career_highlights`를 구체적인 장면으로 다시 쓰고 재실행 |

## 6. 확장 미션 (선택)

1. **채널 추가**: `preferred_channels`에 "인스타그램"을 추가하고, 캐러셀 10장 구성안을 받아 보세요.
2. **톤 비교 실험**: `brand_tone_keywords`만 바꿔 두 번 실행하고, 결과의 차이를 표로 정리해 보세요.
3. **프롬프트 개선**: `week07/brand_builder.py`의 `CONTENT_PROMPT`에 "내 과거 게시물 1개를 문체 예시로 제공"하는 부분을 추가해 보세요.
4. **공개 배포**: 완성한 HTML을 GitHub Pages 등 정적 호스팅에 올려 보세요 (개인정보 재확인 필수).
