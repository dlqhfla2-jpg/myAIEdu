"""8주차 실습: 부업 수익 시뮬레이터 (AI 호출 없음).

AI가 제안한 가격·전환율은 '가정'일 뿐입니다. 이 스크립트는 그 가정을 숫자로 펼쳐
보수/기본/낙관 3가지 시나리오의 12개월 흐름을 보여 주고,
"내 시간당 순수익이 얼마인가", "월 판매 상한(시간 제약)에 언제 닿는가"를 확인하게 합니다.

실행 (src/back 폴더에서):
    python -m week08.revenue_simulator
    python -m week08.revenue_simulator --price 490000      # 가격만 바꿔 비교
    python -m week08.revenue_simulator --assumptions data/my_assumptions.json

※ 세금(종합소득세·부가가치세 등)과 겸업 가능 여부는 개인 상황에 따라 다르므로 반영하지 않았습니다.
   실제 사업 시작 전 세무 전문가와 회사 취업규칙을 확인하세요.
"""

from __future__ import annotations

import argparse
import csv
import io
from dataclasses import dataclass
from typing import Any

from common.llm_client import DATA_DIR, load_json, print_step, save_text


@dataclass
class MonthResult:
    month: int
    leads: float
    sales: float
    revenue: float
    net_profit: float
    hours: float
    cumulative_profit: float
    capped: bool  # 월 판매 상한(시간 제약)에 걸렸는지


def simulate(assumptions: dict[str, Any], scenario: dict[str, float]) -> list[MonthResult]:
    """한 시나리오의 월별 결과를 계산합니다.

    판매 수 = min(리드 × 전환율, 월 판매 상한) — 기대값이므로 소수가 나올 수 있습니다.
    순이익 = 매출 × (1 − 변동비율) − 월 고정비
    """
    product = assumptions["product"]
    price = product["price_krw"]
    var_rate = product["variable_cost_rate"]
    fixed = assumptions["fixed_monthly_cost_krw"]
    cap = assumptions["max_sales_per_month"]

    results: list[MonthResult] = []
    leads = scenario["monthly_leads"]
    cumulative = 0.0
    for month in range(1, assumptions["months"] + 1):
        expected_sales = leads * scenario["conversion_rate"]
        sales = min(expected_sales, cap)
        revenue = sales * price
        net = revenue * (1 - var_rate) - fixed
        cumulative += net
        results.append(
            MonthResult(
                month=month,
                leads=leads,
                sales=sales,
                revenue=revenue,
                net_profit=net,
                hours=sales * product["hours_per_sale"],
                cumulative_profit=cumulative,
                capped=expected_sales >= cap,
            )
        )
        leads *= 1 + scenario["lead_growth_rate"]
    return results


def summarize(results: list[MonthResult]) -> dict[str, Any]:
    """시나리오 요약 지표를 계산합니다."""
    total_net = results[-1].cumulative_profit
    total_hours = sum(r.hours for r in results)
    breakeven = next((r.month for r in results if r.cumulative_profit > 0), None)
    first_capped = next((r.month for r in results if r.capped), None)
    return {
        "total_revenue": sum(r.revenue for r in results),
        "total_net": total_net,
        "total_sales": sum(r.sales for r in results),
        "hourly_net": total_net / total_hours if total_hours else 0.0,
        "breakeven_month": breakeven,
        "first_capped_month": first_capped,
    }


def won(value: float) -> str:
    return f"{value:,.0f}원"


def build_report(assumptions: dict[str, Any], all_results: dict[str, list[MonthResult]]) -> str:
    """마크다운 리포트를 만듭니다."""
    product = assumptions["product"]
    lines = [
        f"# 수익 시뮬레이션 — {product['name']}",
        "",
        f"- 가격: {won(product['price_krw'])} / 건당 소요 {product['hours_per_sale']}시간 / 변동비 {product['variable_cost_rate']:.0%}",
        f"- 월 고정비: {won(assumptions['fixed_monthly_cost_krw'])} / 월 판매 상한: {assumptions['max_sales_per_month']}건 (시간 제약)",
        "- ※ 모든 수치는 가정이며, 세금·겸업 규정은 반영하지 않았습니다.",
        "",
        "| 시나리오 | 12개월 판매(기대값) | 누적 매출 | 누적 순이익 | 시간당 순이익 | 흑자 전환 | 상한 도달 |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, results in all_results.items():
        s = summarize(results)
        lines.append(
            f"| {name} | {s['total_sales']:.1f}건 | {won(s['total_revenue'])} | {won(s['total_net'])} | "
            f"{won(s['hourly_net'])} | {str(s['breakeven_month']) + '개월차' if s['breakeven_month'] else '없음'} | "
            f"{str(s['first_capped_month']) + '개월차' if s['first_capped_month'] else '미도달'} |"
        )
    lines += [
        "",
        "## 해석 질문",
        "1. 기본 시나리오의 시간당 순이익은 내 시간의 가치(본업 시급, 휴식)와 비교해 충분한가?",
        "2. 상한에 일찍 닿는다면 → 가격 인상, 온라인화, 디지털 상품(키트)으로 시간 제약을 풀 수 있는가?",
        "3. 보수 시나리오에서도 버틸 수 있는가? 전환율 가정을 검증할 실험은 무엇인가?",
    ]
    return "\n".join(lines)


def results_to_csv(all_results: dict[str, list[MonthResult]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["scenario", "month", "leads", "sales", "revenue", "net_profit", "hours", "cumulative_profit", "capped"])
    for name, results in all_results.items():
        for r in results:
            writer.writerow([name, r.month, round(r.leads, 1), round(r.sales, 2), round(r.revenue), round(r.net_profit), round(r.hours, 1), round(r.cumulative_profit), r.capped])
    return "﻿" + buffer.getvalue()


def run(assumptions_path: str, price: int | None = None) -> dict[str, str]:
    assumptions = load_json(assumptions_path)
    if price is not None:
        assumptions["product"]["price_krw"] = price

    print_step("시나리오별 12개월 시뮬레이션")
    all_results = {name: simulate(assumptions, sc) for name, sc in assumptions["scenarios"].items()}
    report = build_report(assumptions, all_results)
    print(report)

    outputs = {
        "report": str(save_text("week08_revenue_report.md", report)),
        "csv": str(save_text("week08_revenue_monthly.csv", results_to_csv(all_results))),
    }
    print_step("완료! 생성된 파일:")
    for label, path in outputs.items():
        print(f"  - {label:7s} {path}")
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="8주차: 부업 수익 시뮬레이터")
    parser.add_argument("--assumptions", default=str(DATA_DIR / "week08_revenue_assumptions.json"))
    parser.add_argument("--price", type=int, default=None, help="가격(원)만 바꿔서 실행")
    args = parser.parse_args()
    run(args.assumptions, args.price)


if __name__ == "__main__":
    main()
