"""8주차 실습: 나의 경험, AI를 만나 비즈니스가 되다 — 경험 → 비즈니스 모델 → 랜딩페이지.

파이프라인 (각 단계 결과가 다음 단계의 입력이 됩니다):
  ① 경험 자산화: STAR 경험 → 역량·문제·대상 고객을 뽑고, 비즈니스 아이디어 3개를 평가표와 함께 제안
  ② 아이디어 선택: 점수 합계가 가장 높은 아이디어를 코드가 고릅니다 (``--idea`` 로 직접 지정 가능)
  ③ 비즈니스 설계: 린 캔버스 + MVP + 가격 + 검증 계획 + 랜딩페이지 카피 (구조화 출력)
  ④ 피치 & 로드맵: 1분 피치와 90일 실행 계획 (마크다운)
  ⑤ ``src/front/week08/business-landing.html`` 템플릿에 채워 사전신청 랜딩페이지 완성

실행 (src/back 폴더에서):
    python -m week08.experience_to_business --demo
    python -m week08.experience_to_business --input data/my_experience.json --idea 2
"""

from __future__ import annotations

import argparse
import json
from typing import Any

from common.llm_client import (
    DATA_DIR,
    LLMClient,
    LLMError,
    is_demo_default,
    load_json,
    print_step,
    render_front_template,
    save_json,
    save_text,
)

SCORE_KEYS = ("expertise_fit", "market_pain", "time_feasibility", "low_cost_start")

SYSTEM_PROMPT = """당신은 직장인의 경험을 작은 비즈니스로 전환하도록 돕는 린 스타트업 코치입니다.
원칙:
- 수강생의 실제 경험에서 출발하고, 근거 없는 시장 규모·매출 수치를 만들어내지 않습니다.
- 숫자가 필요한 곳은 '가정'임을 밝히고 검증 방법을 함께 제시합니다.
- 재직 중인 직장인의 시간·예산 제약을 존중하고, 겸업·세무 사항은 '확인 필요'로 안내합니다.
- 실존 기업·인물을 사칭하거나 허위 후기를 넣지 않습니다.
- 한국어로 답합니다."""

IDEA_PROMPT = """다음 경험 자료를 분석해 주세요.

<experience>
{experience}
</experience>

1. experience_assets: 경험별로 '해결한 문제', '전이 가능한 역량', '같은 문제를 가진 사람'을 정리
2. ideas: 비즈니스 아이디어 정확히 3개. 서비스형·상품형·콘텐츠형이 섞이게 해 주세요.
   각 아이디어의 scores는 1~5 정수: expertise_fit(내 경험과의 적합도), market_pain(고객 문제의 절실함),
   time_feasibility(주 {hours}시간으로 가능한가), low_cost_start(초기 예산 {budget:,}원 내 시작 가능한가)
   score_reason에는 점수 근거를 한 문장으로."""

PLAN_PROMPT = """선택된 아이디어로 비즈니스 설계안을 만들어 주세요.

<selected_idea>
{idea}
</selected_idea>

<context>
{context}
</context>

요구사항:
- lean_canvas: 린 캔버스 9칸. 각 칸은 2~3개 항목의 리스트
- mvp: 2주 안에 만들 수 있는 최소 버전. tools에는 노코드·AI 도구 위주
- pricing_tiers: 정확히 3개(입문/표준/프리미엄). price_krw는 정수, 가정임을 note에 명시
- validation_plan: 실험 3개. 각각 가설·방법·성공 기준(수치)·기간(일)
- landing: 사전신청(waitlist) 랜딩페이지 카피. benefits 3개, faq 3개, 허위 후기·과장 문구 금지
- risks: 직장인 부업 관점의 리스크와 대응 3개 (겸업 규정, 시간 부족, 기밀 유출 등)"""

PITCH_PROMPT = """다음 비즈니스 설계안으로 두 가지를 마크다운으로 작성해 주세요.

<plan>
{plan}
</plan>

1. `## 1분 엘리베이터 피치` — 문제 → 해결책 → 왜 나인가 → 요청(call to action), 소리 내어 60초 분량
2. `## 90일 실행 로드맵` — 1~30일 / 31~60일 / 61~90일, 주 {hours}시간 기준의 주간 단위 할 일 표
3. `## 이번 주 할 일 3가지` — 오늘 바로 시작할 수 있는 크기로"""


# ---------------------------------------------------------------------- #
# 스키마
# ---------------------------------------------------------------------- #
def _obj(properties: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


STR = {"type": "string"}
INT = {"type": "integer"}
STR_LIST = {"type": "array", "items": STR}

IDEA_SCHEMA = _obj(
    {
        "experience_assets": {
            "type": "array",
            "items": _obj({"problem_solved": STR, "transferable_skills": STR_LIST, "who_has_this_problem": STR}),
        },
        "ideas": {
            "type": "array",
            "items": _obj(
                {
                    "title": STR,
                    "type": {"type": "string", "enum": ["서비스형", "상품형", "콘텐츠형"]},
                    "one_liner": STR,
                    "target_customer": STR,
                    "scores": _obj({k: INT for k in SCORE_KEYS}),
                    "score_reason": STR,
                }
            ),
        },
    }
)

PLAN_SCHEMA = _obj(
    {
        "business_name": STR,
        "lean_canvas": _obj(
            {
                "problem": STR_LIST,
                "customer_segments": STR_LIST,
                "unique_value_proposition": STR_LIST,
                "solution": STR_LIST,
                "channels": STR_LIST,
                "revenue_streams": STR_LIST,
                "cost_structure": STR_LIST,
                "key_metrics": STR_LIST,
                "unfair_advantage": STR_LIST,
            }
        ),
        "mvp": _obj({"description": STR, "tools": STR_LIST, "build_steps": STR_LIST}),
        "pricing_tiers": {
            "type": "array",
            "items": _obj({"name": STR, "price_krw": INT, "includes": STR_LIST, "note": STR}),
        },
        "validation_plan": {
            "type": "array",
            "items": _obj({"hypothesis": STR, "method": STR, "success_criteria": STR, "duration_days": INT}),
        },
        "landing": _obj(
            {
                "headline": STR,
                "subheadline": STR,
                "benefits": {"type": "array", "items": _obj({"title": STR, "description": STR})},
                "how_it_works": STR_LIST,
                "faq": {"type": "array", "items": _obj({"question": STR, "answer": STR})},
                "cta_label": STR,
            }
        ),
        "risks": {"type": "array", "items": _obj({"risk": STR, "mitigation": STR})},
    }
)

# ---------------------------------------------------------------------- #
# 데모 모드 샘플 응답
# ---------------------------------------------------------------------- #
DEMO_IDEAS: dict[str, Any] = {
    "experience_assets": [
        {"problem_solved": "전시회 리드의 느린 분류와 후속 연락 지연", "transferable_skills": ["분류 체계 설계", "AI 프롬프트 설계", "B2B 영업 프로세스 이해"], "who_has_this_problem": "전시회·세미나로 리드를 모으는 중소 B2B 기업 마케터"},
        {"problem_solved": "보안 우려로 인한 사내 AI 도입 정체", "transferable_skills": ["사용 가이드 문서화", "교육 설계", "부서 간 설득"], "who_has_this_problem": "AI 도입을 맡았지만 기준이 없는 팀장·실무 리더"},
        {"problem_solved": "다국어 콘텐츠 제작의 비용·일정 부담", "transferable_skills": ["AI+사람 검수 워크플로 설계", "협업 조율"], "who_has_this_problem": "수출을 시작한 중소 제조기업 마케팅 담당자"},
    ],
    "ideas": [
        {"title": "B2B 마케터용 AI 프롬프트 키트", "type": "상품형", "one_liner": "전시회·리드관리·제안서 업무를 위한 검증된 프롬프트 템플릿 묶음", "target_customer": "중소 B2B 기업 마케터", "scores": {"expertise_fit": 5, "market_pain": 3, "time_feasibility": 5, "low_cost_start": 5}, "score_reason": "이미 만든 프롬프트를 정리하면 되어 시작 부담이 작지만, 무료 자료가 많아 차별화가 필요합니다."},
        {"title": "팀 맞춤 AI 업무 가이드 워크숍", "type": "서비스형", "one_liner": "팀의 반복 업무를 진단해 사용 규칙과 프롬프트 라이브러리를 함께 만드는 2시간 워크숍", "target_customer": "AI 도입을 맡은 중소·중견 기업 팀장", "scores": {"expertise_fit": 5, "market_pain": 5, "time_feasibility": 3, "low_cost_start": 5}, "score_reason": "사내에서 실제로 해본 경험이 가장 강한 근거이며, 도입 기준이 없는 팀의 고민이 절실합니다."},
        {"title": "현업 AI 루틴 뉴스레터", "type": "콘텐츠형", "one_liner": "격주로 B2B 업무에 바로 쓰는 AI 루틴 1개를 보내는 뉴스레터", "target_customer": "생성형 AI를 업무에 쓰고 싶은 B2B 실무자", "scores": {"expertise_fit": 4, "market_pain": 2, "time_feasibility": 4, "low_cost_start": 5}, "score_reason": "브랜드 신뢰를 쌓는 데 좋지만 단독 수익화까지는 시간이 걸립니다."},
    ],
}

DEMO_PLAN: dict[str, Any] = {
    "business_name": "현업AI 워크숍",
    "lean_canvas": {
        "problem": ["AI를 쓰라는데 무엇부터 해야 할지 모름", "보안 기준이 없어 팀원들이 사용을 망설임", "외부 교육은 일반론이라 우리 업무에 안 맞음"],
        "customer_segments": ["AI 도입을 맡은 중소·중견 B2B 기업 팀장", "얼리어답터: 이미 개인적으로 AI를 쓰는 실무 리더"],
        "unique_value_proposition": ["우리 팀 업무로 2시간 만에 만드는 AI 사용 규칙과 프롬프트 10개"],
        "solution": ["사전 업무 진단 설문", "현장 워크숍(규칙 + 프롬프트 공동 제작)", "2주 후 사용 점검 콜"],
        "channels": ["LinkedIn 콘텐츠", "뉴스레터", "지인 추천", "지역 상공회의소·협회 세미나"],
        "revenue_streams": ["워크숍 1회 이용료", "후속 점검 패키지", "프롬프트 키트 판매"],
        "cost_structure": ["노코드 도구 구독료", "결제 수수료", "광고 테스트 비용", "본인 시간"],
        "key_metrics": ["사전신청 수", "상담 → 계약 전환율", "워크숍 2주 후 팀 사용률"],
        "unfair_advantage": ["B2B 현업 9년 경험과 실제 사내 가이드 제작·교육 경험"],
    },
    "mvp": {
        "description": "랜딩페이지 + 사전 진단 설문 + 무료 30분 온라인 미니 워크숍 2회로 수요와 만족도를 검증합니다.",
        "tools": ["노코드 웹사이트 빌더 또는 이 실습의 HTML 페이지", "온라인 설문 도구", "화상회의 도구", "생성형 AI(진단 결과 요약)"],
        "build_steps": ["1~3일: 랜딩페이지 게시와 사전신청 폼 연결", "4~7일: 업무 진단 설문 10문항 제작", "8~10일: 미니 워크숍 자료 제작", "11~14일: 지인·LinkedIn으로 모집 후 2회 진행"],
    },
    "pricing_tiers": [
        {"name": "입문", "price_krw": 290000, "includes": ["온라인 90분 워크숍", "프롬프트 템플릿 10개"], "note": "가정 가격 — 사전신청자 인터뷰로 지불 의향 검증 필요"},
        {"name": "표준", "price_krw": 690000, "includes": ["사전 업무 진단", "현장 2시간 워크숍", "팀 사용 규칙 문서", "2주 후 점검 콜"], "note": "가정 가격 — 주력 상품"},
        {"name": "프리미엄", "price_krw": 1290000, "includes": ["표준 구성 전체", "부서별 맞춤 프롬프트 라이브러리", "1개월 Q&A 채널"], "note": "가정 가격 — 표준 고객 중 수요 확인 후 출시"},
    ],
    "validation_plan": [
        {"hypothesis": "AI 도입 담당 팀장은 맞춤 워크숍에 관심이 있다", "method": "LinkedIn 게시물 3회 + 랜딩페이지 사전신청 유도", "success_criteria": "2주 내 사전신청 20명 이상", "duration_days": 14},
        {"hypothesis": "사전신청자는 유료 결제 의향이 있다", "method": "사전신청자 5명 15분 인터뷰, 가격 제시 후 반응 기록", "success_criteria": "5명 중 2명 이상이 표준 가격대에 긍정", "duration_days": 10},
        {"hypothesis": "워크숍 후 팀이 실제로 AI를 계속 쓴다", "method": "무료 미니 워크숍 참가자에게 2주 후 사용 여부 설문", "success_criteria": "응답자 60% 이상이 주 1회 이상 사용", "duration_days": 21},
    ],
    "landing": {
        "headline": "우리 팀 업무로 만드는 AI 사용 규칙, 2시간이면 충분합니다",
        "subheadline": "B2B 현업 9년 마케터가 팀의 반복 업무를 함께 진단하고, 바로 쓸 프롬프트와 보안 기준을 만들어 드립니다.",
        "benefits": [
            {"title": "우리 업무에 맞춘 프롬프트", "description": "일반론이 아니라 팀이 실제로 하는 업무로 프롬프트 10개를 함께 만듭니다."},
            {"title": "보안팀도 납득하는 사용 기준", "description": "넣으면 안 되는 정보, 검토 절차를 한 장짜리 규칙으로 정리합니다."},
            {"title": "2주 후 사용 점검", "description": "워크숍 후 실제로 쓰이고 있는지 함께 점검하고 보완합니다."},
        ],
        "how_it_works": ["사전신청 후 10분 업무 진단 설문 작성", "진단 결과를 바탕으로 워크숍 일정 상담", "2시간 워크숍 진행 + 결과 문서 전달", "2주 후 사용 점검 콜"],
        "faq": [
            {"question": "AI를 전혀 안 써본 팀도 참여할 수 있나요?", "answer": "네. 진단 설문으로 수준을 파악해 입문 단계부터 맞춰 진행합니다."},
            {"question": "회사 기밀이 공유되지 않을까 걱정됩니다.", "answer": "실제 데이터 대신 가상 예시로 실습하며, 사내 보안 정책을 먼저 확인한 뒤 진행합니다."},
            {"question": "사전신청하면 바로 결제되나요?", "answer": "아니요. 사전신청은 무료이며, 정식 오픈 시 안내와 사전신청자 혜택을 먼저 보내드립니다."},
        ],
        "cta_label": "무료 사전신청하기",
    },
    "risks": [
        {"risk": "회사 취업규칙의 겸업 제한", "mitigation": "시작 전 취업규칙·인사팀 확인, 재직 회사의 고객·경쟁사와 거래하지 않기"},
        {"risk": "주 6시간으로 납기 부족", "mitigation": "월 최대 2건으로 상한을 두고 자료를 템플릿화"},
        {"risk": "재직 회사 정보의 무의식적 노출", "mitigation": "모든 사례를 가상화하고 발행 전 체크리스트로 점검"},
    ],
}

DEMO_PITCH_MD = """## 1분 엘리베이터 피치

"AI를 쓰라는데, 무엇부터 해야 할지 모르겠다." 요즘 B2B 기업 팀장님들께 가장 많이 듣는 말입니다.
외부 교육은 일반론이고, 보안 기준이 없으니 팀원들은 쓰기를 망설입니다.
현업AI 워크숍은 팀이 실제로 하는 업무를 사전 진단해, 단 2시간 만에 우리 팀만의 AI 사용 규칙과
바로 쓸 프롬프트 10개를 함께 만듭니다. 그리고 2주 뒤, 실제로 쓰이고 있는지 점검까지 합니다.
저는 B2B 마케팅 현업에서 9년간 일하며 사내 AI 가이드를 직접 만들고 동료들을 교육했습니다.
지금 무료 사전신청을 받고 있습니다. 주변에 AI 도입을 맡은 팀장님이 계시다면 소개해 주세요.

## 90일 실행 로드맵

| 기간 | 주차 | 할 일 (주 6시간) |
|---|---|---|
| 1~30일 | 1주 | 취업규칙 겸업 조항 확인, 랜딩페이지 게시 |
| | 2주 | LinkedIn 게시물 2개, 사전신청 폼 연결 |
| | 3주 | 사전신청자 인터뷰 5명 |
| | 4주 | 인터뷰 정리, 가격·구성 수정 |
| 31~60일 | 5~6주 | 무료 미니 워크숍 2회 진행 |
| | 7주 | 참가자 피드백 반영, 워크숍 자료 v2 |
| | 8주 | 2주 후 사용률 설문, 사례(익명) 정리 |
| 61~90일 | 9~10주 | 첫 유료 워크숍 1건 진행 |
| | 11주 | 프롬프트 키트 상품화 |
| | 12주 | 90일 회고, 다음 분기 목표 설정 |

## 이번 주 할 일 3가지

1. 회사 취업규칙에서 겸업·외부강의 관련 조항 찾아 읽기 (30분)
2. `output/week08_landing.html` 내용을 내 말투로 고쳐 쓰기 (1시간)
3. 사전신청을 부탁할 지인 10명 명단 적기 (20분)
"""


# ---------------------------------------------------------------------- #
# 파이프라인
# ---------------------------------------------------------------------- #
def total_score(idea: dict[str, Any]) -> int:
    """평가 항목 4개의 점수 합계 (최대 20점)."""
    return sum(int(idea["scores"][k]) for k in SCORE_KEYS)


def select_idea(ideas: list[dict[str, Any]], choice: int | None) -> dict[str, Any]:
    """아이디어를 고릅니다. choice(1부터 시작)가 없으면 점수 합계 1위를 선택합니다.

    동점이면 '고객 문제의 절실함(market_pain)'이 높은 쪽을 고릅니다.
    내가 만들기 쉬운 것보다 고객이 돈을 내고서라도 풀고 싶은 문제가 우선이기 때문입니다.
    """
    if not ideas:
        raise LLMError("아이디어가 생성되지 않았습니다.")
    if choice is not None:
        if not 1 <= choice <= len(ideas):
            raise LLMError(f"--idea 는 1~{len(ideas)} 사이로 지정하세요.")
        return ideas[choice - 1]
    return max(ideas, key=lambda d: (total_score(d), int(d["scores"]["market_pain"])))


def ideas_table(ideas: list[dict[str, Any]]) -> str:
    """아이디어 평가표를 마크다운 표로 만듭니다."""
    header = "| # | 아이디어 | 유형 | 적합도 | 절실함 | 시간 | 저비용 | 합계 |\n|---|---|---|---|---|---|---|---|"
    rows = [
        f"| {i} | {d['title']} | {d['type']} | "
        + " | ".join(str(d["scores"][k]) for k in SCORE_KEYS)
        + f" | **{total_score(d)}** |"
        for i, d in enumerate(ideas, start=1)
    ]
    return "\n".join([header, *rows])


def run(input_path: str, demo: bool, idea_choice: int | None = None) -> dict[str, str]:
    llm = LLMClient(demo=demo, effort="high")
    experience = load_json(input_path)
    constraints = experience.get("constraints", {})
    hours = constraints.get("weekly_hours", 5)
    budget = constraints.get("initial_budget_krw", 0)

    print_step("① 경험 자산화 & 아이디어 3개 평가")
    ideas_result = llm.generate_json(
        SYSTEM_PROMPT,
        IDEA_PROMPT.format(experience=json.dumps(experience, ensure_ascii=False, indent=2), hours=hours, budget=budget),
        IDEA_SCHEMA,
        DEMO_IDEAS,
    )
    print(ideas_table(ideas_result["ideas"]))

    print_step("② 아이디어 선택 (합계 1위, 동점이면 '절실함' 우선)")
    idea = select_idea(ideas_result["ideas"], idea_choice)
    print(f"  선택: {idea['title']} ({total_score(idea)}점)")

    print_step("③ 린 캔버스 · MVP · 가격 · 검증 계획 · 랜딩 카피 설계")
    context = {"name": experience.get("name"), "positioning": experience.get("positioning_statement"), "constraints": constraints}
    plan = llm.generate_json(
        SYSTEM_PROMPT,
        PLAN_PROMPT.format(idea=json.dumps(idea, ensure_ascii=False, indent=2), context=json.dumps(context, ensure_ascii=False, indent=2)),
        PLAN_SCHEMA,
        DEMO_PLAN,
    )

    print_step("④ 1분 피치 & 90일 로드맵 작성")
    pitch_md = llm.generate_text(
        SYSTEM_PROMPT,
        PITCH_PROMPT.format(plan=json.dumps(plan, ensure_ascii=False, indent=2), hours=hours),
        DEMO_PITCH_MD,
    )

    print_step("⑤ 랜딩페이지 렌더링")
    page_data = {"founder": experience.get("name", ""), "selected_idea": idea, **plan}
    html = render_front_template("week08/business-landing.html", page_data)

    report = "\n\n".join(
        [
            f"# {plan['business_name']} — 비즈니스 설계 리포트",
            "## 아이디어 평가표",
            ideas_table(ideas_result["ideas"]),
            f"선택한 아이디어: **{idea['title']}** — {idea['one_liner']}",
            pitch_md,
        ]
    )

    outputs = {
        "ideas": str(save_json("week08_ideas.json", ideas_result)),
        "plan": str(save_json("week08_business_plan.json", plan)),
        "report": str(save_text("week08_business_report.md", report)),
        "landing": str(save_text("week08_landing.html", html)),
    }
    print_step("완료! 생성된 파일:")
    for label, path in outputs.items():
        print(f"  - {label:8s} {path}")
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="8주차: 경험 → 비즈니스 모델 → 랜딩페이지")
    parser.add_argument("--input", default=str(DATA_DIR / "week08_experience_sample.json"), help="경험 JSON 경로")
    parser.add_argument("--idea", type=int, default=None, help="직접 고를 아이디어 번호(1~3). 생략 시 점수 1위")
    parser.add_argument("--demo", action="store_true", default=is_demo_default(), help="API 호출 없이 샘플 응답으로 실행")
    args = parser.parse_args()
    try:
        run(args.input, args.demo, args.idea)
    except LLMError as exc:
        raise SystemExit(f"\n[오류] {exc}")


if __name__ == "__main__":
    main()
