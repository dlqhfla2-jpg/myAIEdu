"""7주차 실습: 퍼스널 브랜딩 완성형 — AI 브랜드 키트 & 포트폴리오 생성기.

1~6주차에 만든 자기 분석 자료(프로필 JSON)를 넣으면 Claude가
  ① 브랜드 키트(포지셔닝·태그라인·톤앤매너·컬러·채널 소개·콘텐츠 필러·4주 캘린더)를 구조화 데이터로,
  ② 채널별 소개글과 첫 게시물 초안을 마크다운으로 만들고,
  ③ ``src/front/week07/brand-portfolio.html`` 템플릿에 채워 개인 포트폴리오 페이지를 완성합니다.

실행 (src/back 폴더에서):
    python -m week07.brand_builder --demo                       # API 키 없이 체험
    python -m week07.brand_builder --profile data/my_profile.json
"""

from __future__ import annotations

import argparse
import csv
import io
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

# ---------------------------------------------------------------------- #
# 1. 프롬프트 설계
# ---------------------------------------------------------------------- #
SYSTEM_PROMPT = """당신은 직장인의 퍼스널 브랜딩을 돕는 브랜드 전략가입니다.
원칙:
- 수강생이 제공한 사실(경력·강점)만 근거로 사용하고, 없는 성과·수치·자격을 지어내지 않습니다.
- 재직 중인 회사의 기밀이나 고객사 실명을 노출하지 않도록 일반화된 표현을 씁니다.
- 한국어로, 과장 없이 신뢰감 있는 문장으로 씁니다."""

BRAND_KIT_PROMPT = """아래 프로필을 바탕으로 '퍼스널 브랜드 키트'를 만들어 주세요.

<profile>
{profile}
</profile>

요구사항:
- positioning_statement: "나는 [대상]이 [문제]를 [방법]으로 해결하도록 돕는 [정체성]입니다" 형식 1문장
- tagline: 15자 내외 한 줄
- core_keywords: 정확히 3개
- brand_story: 3~4문장 (계기 → 전환점 → 지금 하는 일 → 지향점)
- tone_and_manner: do 3개, dont 3개
- color_palette: 3개 (primary / secondary / accent), hex는 #RRGGBB 형식
- channel_bios: preferred_channels 각각에 맞춘 소개 문구 (채널 글자수 관행 고려)
- signature_offers: 내가 제공할 수 있는 도움 2~3개 (8주차 비즈니스 모델의 씨앗)
- content_pillars: 3개, 각 example_topics 3개
- content_calendar: 4주 × 주 2회 = 8개 항목, week는 1~4
- consistency_checklist: 발행 전 셀프 점검 항목 5개"""

CONTENT_PROMPT = """다음 브랜드 키트를 사용해 실제 게시 가능한 초안을 마크다운으로 작성해 주세요.

<brand_kit>
{brand_kit}
</brand_kit>

작성할 것:
1. `## About` — 포트폴리오/LinkedIn 'About' 섹션용 소개글 (400자 내외)
2. `## 첫 게시물 초안` — content_calendar의 1주차 항목 2개를 각각 완성된 게시물로 (훅 → 본문 → 행동 유도)
3. `## 해시태그 & 키워드` — 채널별 추천 5개씩
각 게시물 아래에 `> 셀프 점검:` 으로 consistency_checklist 중 가장 주의할 1가지를 적어 주세요."""

# ---------------------------------------------------------------------- #
# 2. 구조화 출력 스키마 (JSON Schema)
# ---------------------------------------------------------------------- #
def _obj(properties: dict[str, Any]) -> dict[str, Any]:
    """모든 필드를 필수로 하는 object 스키마를 만듭니다."""
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


STR = {"type": "string"}
STR_LIST = {"type": "array", "items": STR}

BRAND_KIT_SCHEMA = _obj(
    {
        "positioning_statement": STR,
        "tagline": STR,
        "core_keywords": STR_LIST,
        "brand_story": STR,
        "tone_and_manner": _obj({"do": STR_LIST, "dont": STR_LIST}),
        "color_palette": {
            "type": "array",
            "items": _obj({"role": STR, "name": STR, "hex": STR, "usage": STR}),
        },
        "channel_bios": {"type": "array", "items": _obj({"channel": STR, "bio": STR})},
        "signature_offers": {
            "type": "array",
            "items": _obj({"title": STR, "description": STR}),
        },
        "content_pillars": {
            "type": "array",
            "items": _obj({"pillar": STR, "description": STR, "example_topics": STR_LIST}),
        },
        "content_calendar": {
            "type": "array",
            "items": _obj(
                {"week": {"type": "integer"}, "channel": STR, "format": STR, "topic": STR, "hook": STR}
            ),
        },
        "consistency_checklist": STR_LIST,
    }
)

# ---------------------------------------------------------------------- #
# 3. 데모 모드 샘플 응답 (API 키 없이 실습 흐름 체험용)
# ---------------------------------------------------------------------- #
DEMO_BRAND_KIT: dict[str, Any] = {
    "positioning_statement": "나는 생성형 AI 도입을 고민하는 B2B 실무자가 막막함을 실행 가능한 업무 루틴으로 바꾸도록 돕는 '현업형 AI 마케팅 코치'입니다.",
    "tagline": "현업의 언어로 푸는 AI",
    "core_keywords": ["현업형 AI", "B2B 마케팅", "쉬운 설명"],
    "brand_story": "전시회 리드를 엑셀로 관리하던 시절, 반복 업무에 지친 팀을 보며 자동화를 고민하기 시작했습니다. 생성형 AI로 사내 가이드를 만들고 동료들을 교육하면서 '도구보다 업무 맥락이 먼저'라는 것을 배웠습니다. 지금은 B2B 실무자가 바로 따라 할 수 있는 AI 활용법을 정리해 나누고 있습니다. 앞으로 중소·중견 기업의 첫 AI 도입을 함께 설계하는 파트너가 되고자 합니다.",
    "tone_and_manner": {
        "do": ["실제 업무 장면으로 시작하기", "전문용어는 한 줄 설명 붙이기", "따라 할 수 있는 단계로 끝맺기"],
        "dont": ["근거 없는 효율 수치 단정", "특정 툴 과대 홍보", "회사·고객사 실명 노출"],
    },
    "color_palette": [
        {"role": "primary", "name": "딥 네이비", "hex": "#1F3A5F", "usage": "제목, 핵심 버튼"},
        {"role": "secondary", "name": "클라우드 그레이", "hex": "#F2F4F7", "usage": "배경, 카드"},
        {"role": "accent", "name": "선라이즈 오렌지", "hex": "#E8772E", "usage": "강조, 링크"},
    ],
    "channel_bios": [
        {"channel": "LinkedIn", "bio": "B2B 마케터 9년차 | 현업의 언어로 생성형 AI를 풉니다 | 사내 AI 가이드 제작·교육 경험 | 매주 화·목 실무 AI 팁"},
        {"channel": "블로그", "bio": "B2B 실무자를 위한 생성형 AI 활용 노트. 바로 복사해 쓰는 프롬프트와 업무 루틴을 기록합니다."},
        {"channel": "뉴스레터", "bio": "격주 금요일, 이번 주 업무에 바로 적용할 AI 루틴 1개를 보내드립니다."},
    ],
    "signature_offers": [
        {"title": "팀 맞춤 AI 업무 가이드 워크숍", "description": "팀의 반복 업무를 진단해 프롬프트 라이브러리와 사용 규칙을 함께 만드는 2시간 워크숍"},
        {"title": "B2B 마케팅 프롬프트 키트", "description": "전시회·리드관리·제안서 작성용 프롬프트 템플릿 모음 (디지털 상품)"},
        {"title": "1:1 AI 도입 상담", "description": "AI 도입 첫 단계를 고민하는 실무자를 위한 60분 상담"},
    ],
    "content_pillars": [
        {"pillar": "현업 AI 루틴", "description": "B2B 업무 장면별 AI 활용 방법", "example_topics": ["전시회 후 리드 분류 자동화", "제안서 초안 30분 만에 쓰기", "회의록 → 액션아이템 변환"]},
        {"pillar": "도입의 현실", "description": "사내 AI 도입 시 마주치는 벽과 해법", "example_topics": ["보안팀을 설득한 사용 가이드", "AI 교육 후 실제 사용률 높이기", "도구보다 업무 정의가 먼저인 이유"]},
        {"pillar": "성장 기록", "description": "직장인으로서 브랜드를 만드는 과정 공유", "example_topics": ["8주 AI 과정 회고", "첫 외부 강의 준비기", "퇴근 후 1시간 콘텐츠 루틴"]},
    ],
    "content_calendar": [
        {"week": 1, "channel": "LinkedIn", "format": "텍스트 포스트", "topic": "전시회 후 리드 분류 자동화", "hook": "전시회 끝나고 명함 300장, 아직도 엑셀에 손으로 옮기시나요?"},
        {"week": 1, "channel": "블로그", "format": "튜토리얼", "topic": "제안서 초안 30분 만에 쓰기", "hook": "제안서 첫 문장 앞에서 30분째 멈춰 있다면"},
        {"week": 2, "channel": "LinkedIn", "format": "캐러셀", "topic": "보안팀을 설득한 사용 가이드", "hook": "'AI 쓰면 안 돼요?'에 대한 우리 팀의 답"},
        {"week": 2, "channel": "뉴스레터", "format": "루틴 1개", "topic": "회의록 → 액션아이템 변환", "hook": "회의는 끝났는데 할 일은 왜 정리가 안 될까"},
        {"week": 3, "channel": "LinkedIn", "format": "텍스트 포스트", "topic": "도구보다 업무 정의가 먼저인 이유", "hook": "새 AI 툴을 5개 써보고 깨달은 한 가지"},
        {"week": 3, "channel": "블로그", "format": "회고", "topic": "8주 AI 과정 회고", "hook": "8주 전의 나에게 알려주고 싶은 것"},
        {"week": 4, "channel": "LinkedIn", "format": "질문형 포스트", "topic": "AI 교육 후 실제 사용률 높이기", "hook": "교육은 했는데 아무도 안 쓴다면?"},
        {"week": 4, "channel": "뉴스레터", "format": "루틴 1개", "topic": "퇴근 후 1시간 콘텐츠 루틴", "hook": "주 2회 발행을 지키게 해준 타이머 하나"},
    ],
    "consistency_checklist": [
        "첫 문장이 실제 업무 장면으로 시작하는가?",
        "핵심 키워드 3개 중 1개 이상이 자연스럽게 들어갔는가?",
        "회사·고객사 실명이나 내부 수치가 없는가?",
        "독자가 오늘 바로 해볼 행동이 1개 있는가?",
        "AI가 쓴 문장을 내 말투로 다시 읽고 고쳤는가?",
    ],
}

DEMO_CONTENT_MD = """## About

B2B 제조기업에서 9년째 마케팅을 하고 있습니다. 전시회 리드 관리, 다국어 카탈로그 제작 같은
손이 많이 가는 일을 하며 '반복은 줄이고 고객과의 대화는 늘리는 방법'을 늘 고민해 왔습니다.
최근에는 사내 생성형 AI 활용 가이드를 만들고 동료들과 함께 배우며, 도구보다 업무 맥락이
먼저라는 것을 확인했습니다. 이곳에서는 B2B 실무자가 내일 바로 써먹을 수 있는 AI 루틴을
현업의 언어로 정리해 나눕니다.

## 첫 게시물 초안

### 1) LinkedIn — 전시회 후 리드 분류 자동화

전시회 끝나고 명함 300장, 아직도 엑셀에 손으로 옮기시나요?

저도 그랬습니다. 그런데 정말 시간이 드는 일은 '입력'보다 '분류'였습니다.
요즘은 이렇게 합니다.
1. 명함 정보와 상담 메모를 한 줄씩 정리한다 (개인정보는 사내 승인된 도구에서만)
2. AI에게 "관심 제품 / 도입 시기 / 후속 조치" 3가지 기준으로 분류를 요청한다
3. 결과를 그대로 쓰지 않고, 상위 20%만 직접 다시 읽는다

다음 주에는 제가 쓰는 분류 프롬프트를 공유하겠습니다.
여러분은 전시회 후 가장 오래 걸리는 일이 무엇인가요?

> 셀프 점검: 회사·고객사 실명이나 내부 수치가 없는가?

### 2) 블로그 — 제안서 초안 30분 만에 쓰기

제안서 첫 문장 앞에서 30분째 멈춰 있다면, 빈 문서부터 여는 순서를 바꿔 보세요.
'고객의 문제 → 우리가 본 원인 → 제안 → 기대 효과' 네 칸을 먼저 채우게 하고,
AI에게는 각 칸의 질문을 던지게 합니다. 초안은 AI가, 판단은 내가 합니다.

> 셀프 점검: 독자가 오늘 바로 해볼 행동이 1개 있는가?

## 해시태그 & 키워드

- LinkedIn: #B2B마케팅 #생성형AI #업무자동화 #마케팅실무 #AI도입
- 블로그: B2B 제안서, AI 프롬프트, 리드 관리, 마케팅 자동화, 업무 효율
- 뉴스레터: 이번 주 AI 루틴, 실무 팁, 퇴근 후 성장, 프롬프트, 체크리스트
"""


# ---------------------------------------------------------------------- #
# 4. 파이프라인
# ---------------------------------------------------------------------- #
def build_brand_kit(llm: LLMClient, profile: dict[str, Any]) -> dict[str, Any]:
    """프로필 → 브랜드 키트(JSON)."""
    prompt = BRAND_KIT_PROMPT.format(profile=json.dumps(profile, ensure_ascii=False, indent=2))
    return llm.generate_json(SYSTEM_PROMPT, prompt, BRAND_KIT_SCHEMA, DEMO_BRAND_KIT)


def write_content_drafts(llm: LLMClient, brand_kit: dict[str, Any]) -> str:
    """브랜드 키트 → 소개글·게시물 초안(마크다운)."""
    prompt = CONTENT_PROMPT.format(brand_kit=json.dumps(brand_kit, ensure_ascii=False, indent=2))
    return llm.generate_text(SYSTEM_PROMPT, prompt, DEMO_CONTENT_MD)


def calendar_to_csv(calendar: list[dict[str, Any]]) -> str:
    """콘텐츠 캘린더를 스프레드시트에서 열 수 있는 CSV로 변환합니다."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=["week", "channel", "format", "topic", "hook"])
    writer.writeheader()
    writer.writerows(sorted(calendar, key=lambda row: row["week"]))
    return "﻿" + buffer.getvalue()  # BOM: 엑셀에서 한글 깨짐 방지


def build_page_data(profile: dict[str, Any], brand_kit: dict[str, Any]) -> dict[str, Any]:
    """포트폴리오 HTML 템플릿에 넣을 데이터를 조립합니다."""
    return {
        "name": profile["name"],
        "role": profile["current_role"],
        "highlights": profile["career_highlights"],
        **brand_kit,
    }


def run(profile_path: str, demo: bool) -> dict[str, str]:
    """전체 파이프라인을 실행하고 생성된 파일 경로를 반환합니다."""
    llm = LLMClient(demo=demo, effort="medium")

    print_step(f"프로필 불러오기: {profile_path}")
    profile = load_json(profile_path)

    print_step("① 브랜드 키트 생성 중 (Claude 구조화 출력)")
    brand_kit = build_brand_kit(llm, profile)

    print_step("② 소개글·게시물 초안 작성 중")
    content_md = write_content_drafts(llm, brand_kit)

    print_step("③ 포트폴리오 페이지 렌더링")
    html = render_front_template("week07/brand-portfolio.html", build_page_data(profile, brand_kit))

    outputs = {
        "brand_kit": str(save_json("week07_brand_kit.json", brand_kit)),
        "content": str(save_text("week07_content_drafts.md", content_md)),
        "calendar": str(save_text("week07_content_calendar.csv", calendar_to_csv(brand_kit["content_calendar"]))),
        "portfolio": str(save_text("week07_portfolio.html", html)),
    }
    print_step("완료! 생성된 파일:")
    for label, path in outputs.items():
        print(f"  - {label:10s} {path}")
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="7주차: AI 브랜드 키트 & 포트폴리오 생성기")
    parser.add_argument("--profile", default=str(DATA_DIR / "week07_profile_sample.json"), help="프로필 JSON 경로")
    parser.add_argument("--demo", action="store_true", default=is_demo_default(), help="API 호출 없이 샘플 응답으로 실행")
    args = parser.parse_args()
    try:
        run(args.profile, args.demo)
    except LLMError as exc:
        raise SystemExit(f"\n[오류] {exc}")


if __name__ == "__main__":
    main()
