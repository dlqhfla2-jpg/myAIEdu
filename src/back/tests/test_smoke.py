"""스모크 테스트: API 호출 없이 모든 실습 스크립트가 끝까지 동작하는지 확인합니다.

실행: cd src/back && python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from common import llm_client
from common.llm_client import DATA_DIR, LLMClient, LLMError, render_front_template


class _TempOutputMixin:
    """테스트 결과물을 임시 폴더에 저장해 실제 output/ 을 건드리지 않습니다."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        patcher = mock.patch.object(llm_client, "OUTPUT_DIR", Path(self._tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self._tmp.cleanup)


def _extract_page_data(html: str) -> dict:
    start_tag = '<script id="page-data" type="application/json">'
    start = html.index(start_tag) + len(start_tag)
    end = html.index("</script>", start)
    return json.loads(html[start:end].replace("<\\/", "</"))


class TemplateRenderTest(unittest.TestCase):
    def test_script_tag_in_data_is_escaped(self):
        html = render_front_template("week07/brand-portfolio.html", {"name": "</script><b>x</b>"})
        self.assertNotIn("</script><b>", html)
        self.assertEqual(_extract_page_data(html)["name"], "</script><b>x</b>")


class Week07Test(_TempOutputMixin, unittest.TestCase):
    def test_demo_pipeline(self):
        from week07 import brand_builder

        outputs = brand_builder.run(str(DATA_DIR / "week07_profile_sample.json"), demo=True)
        for path in outputs.values():
            self.assertTrue(Path(path).exists(), path)
        data = _extract_page_data(Path(outputs["portfolio"]).read_text(encoding="utf-8"))
        self.assertEqual(data["name"], "김하늘")
        self.assertEqual(len(data["core_keywords"]), 3)

    def test_demo_kit_matches_schema_required_fields(self):
        from week07 import brand_builder

        required = set(brand_builder.BRAND_KIT_SCHEMA["required"])
        self.assertEqual(required, set(brand_builder.DEMO_BRAND_KIT))


class Week08Test(_TempOutputMixin, unittest.TestCase):
    def test_demo_pipeline_selects_by_score_then_pain(self):
        from week08 import experience_to_business as etb

        outputs = etb.run(str(DATA_DIR / "week08_experience_sample.json"), demo=True)
        data = _extract_page_data(Path(outputs["landing"]).read_text(encoding="utf-8"))
        self.assertEqual(data["selected_idea"]["title"], "팀 맞춤 AI 업무 가이드 워크숍")
        self.assertEqual(len(data["pricing_tiers"]), 3)

    def test_manual_idea_choice_validation(self):
        from week08 import experience_to_business as etb

        ideas = etb.DEMO_IDEAS["ideas"]
        self.assertEqual(etb.select_idea(ideas, 3)["type"], "콘텐츠형")
        with self.assertRaises(LLMError):
            etb.select_idea(ideas, 9)

    def test_revenue_simulator_cap_and_breakeven(self):
        from week08 import revenue_simulator as rs

        assumptions = llm_client.load_json(DATA_DIR / "week08_revenue_assumptions.json")
        results = rs.simulate(assumptions, {"monthly_leads": 100, "lead_growth_rate": 0, "conversion_rate": 0.5})
        self.assertTrue(all(r.sales == assumptions["max_sales_per_month"] for r in results))
        zero = rs.simulate(assumptions, {"monthly_leads": 0, "lead_growth_rate": 0, "conversion_rate": 0})
        self.assertIsNone(rs.summarize(zero)["breakeven_month"])
        outputs = rs.run(str(DATA_DIR / "week08_revenue_assumptions.json"), price=490000)
        self.assertIn("490,000원", Path(outputs["report"]).read_text(encoding="utf-8"))


class RealModeRequestTest(unittest.TestCase):
    """anthropic SDK가 설치된 경우에만: 실제 모드의 요청 파라미터와 응답 처리 검증 (네트워크 없음)."""

    def setUp(self):
        try:
            import anthropic  # noqa: F401
        except ImportError:
            self.skipTest("anthropic 미설치")

    def _client_with_response(self, response):
        llm = LLMClient(demo=False, effort="high")
        stream_ctx = mock.MagicMock()
        stream_ctx.__enter__.return_value.get_final_message.return_value = response
        llm._client = mock.MagicMock()
        llm._client.beta.messages.stream.return_value = stream_ctx
        return llm

    def test_json_request_shape(self):
        response = SimpleNamespace(
            stop_reason="end_turn",
            stop_details=None,
            content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text='{"a": 1}')],
        )
        llm = self._client_with_response(response)
        schema = {"type": "object", "properties": {"a": {"type": "integer"}}, "required": ["a"], "additionalProperties": False}
        self.assertEqual(llm.generate_json("sys", "hi", schema, {}), {"a": 1})

        kwargs = llm._client.beta.messages.stream.call_args.kwargs
        self.assertEqual(kwargs["model"], "claude-opus-5-5")
        self.assertEqual(kwargs["fallbacks"], "default")
        self.assertEqual(kwargs["output_config"]["effort"], "high")
        self.assertEqual(kwargs["output_config"]["format"]["schema"], schema)

    def test_refusal_raises(self):
        response = SimpleNamespace(
            stop_reason="refusal",
            stop_details=SimpleNamespace(explanation="policy"),
            content=[],
        )
        llm = self._client_with_response(response)
        with self.assertRaises(LLMError):
            llm.generate_text("sys", "hi", "")


if __name__ == "__main__":
    unittest.main()
