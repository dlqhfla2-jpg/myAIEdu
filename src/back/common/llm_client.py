"""Claude API 공통 래퍼.

수강생 실습 스크립트는 모두 이 모듈의 ``LLMClient``를 통해서만 Claude를 호출합니다.

- 실제 모드: ``anthropic`` SDK로 Claude Opus 5.5를 호출합니다.
  인증은 ``ant auth login`` 로그인 또는 환경변수 ``ANTHROPIC_API_KEY``로 처리됩니다.
- 데모 모드(``demo=True``): API를 호출하지 않고 스크립트가 넘겨준 샘플 응답을 돌려줍니다.
  API 키가 없어도 실습 흐름 전체를 체험할 수 있습니다.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

MODEL = "claude-opus-5-5"
# 서버 측 거절 폴백: 안전 분류기가 요청을 거절하면 API가 자동으로 다른 모델로 재시도합니다.
FALLBACK_BETA = "server-side-fallback-2026-07-01"

BACK_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BACK_DIR / "output"
DATA_DIR = BACK_DIR / "data"
FRONT_DIR = BACK_DIR.parent / "front"


class LLMError(RuntimeError):
    """Claude 호출이 실패했거나 거절되었을 때 발생하는 예외."""


class LLMClient:
    """Claude 호출을 단순화한 실습용 클라이언트."""

    def __init__(self, demo: bool = False, effort: str = "medium") -> None:
        self.demo = demo
        self.effort = effort
        self._client = None
        if not demo:
            try:
                import anthropic  # 데모 모드에서는 SDK 설치가 필요 없도록 지연 import
            except ImportError as exc:
                raise LLMError(
                    "anthropic 패키지가 없습니다. `pip install -r requirements.txt` 실행 후 "
                    "다시 시도하거나 --demo 옵션으로 실행하세요."
                ) from exc
            self._anthropic = anthropic
            self._client = anthropic.Anthropic()

    # ------------------------------------------------------------------ #
    # 공개 메서드
    # ------------------------------------------------------------------ #
    def generate_text(self, system: str, prompt: str, demo_response: str) -> str:
        """자유 형식 텍스트(마크다운)를 생성합니다."""
        if self.demo:
            return demo_response
        response = self._call(system=system, prompt=prompt)
        return _first_text(response)

    def generate_json(
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any],
        demo_response: dict[str, Any],
    ) -> dict[str, Any]:
        """JSON Schema에 맞는 구조화 데이터를 생성합니다 (structured outputs)."""
        if self.demo:
            return demo_response
        response = self._call(
            system=system,
            prompt=prompt,
            output_format={"type": "json_schema", "schema": schema},
        )
        return json.loads(_first_text(response))

    # ------------------------------------------------------------------ #
    # 내부 구현
    # ------------------------------------------------------------------ #
    def _call(self, system: str, prompt: str, output_format: dict | None = None):
        anthropic = self._anthropic
        output_config: dict[str, Any] = {"effort": self.effort}
        if output_format:
            output_config["format"] = output_format
        try:
            # 응답이 길 수 있으므로 스트리밍으로 받은 뒤 최종 메시지만 사용합니다.
            with self._client.beta.messages.stream(
                model=MODEL,
                max_tokens=32000,
                system=system,
                messages=[{"role": "user", "content": prompt}],
                output_config=output_config,
                betas=[FALLBACK_BETA],
                fallbacks="default",
            ) as stream:
                response = stream.get_final_message()
        except anthropic.APIStatusError as exc:
            raise LLMError(_korean_status_error(exc)) from exc
        except anthropic.APITimeoutError as exc:
            raise LLMError("응답 대기 시간이 초과되었습니다. 잠시 후 다시 시도하세요.") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMError("Claude API 서버에 연결할 수 없습니다. 인터넷 연결을 확인하세요.") from exc

        if response.stop_reason == "refusal":
            reason = getattr(response.stop_details, "explanation", None) if response.stop_details else None
            raise LLMError(f"요청이 거절되었습니다. 입력 내용을 점검하세요. ({reason or '사유 미제공'})")
        if response.stop_reason == "max_tokens":
            raise LLMError("응답이 길이 제한에 걸려 잘렸습니다. 입력을 줄여 다시 시도하세요.")
        return response


DEMO_HINT = "API 없이 체험하려면 명령 끝에 --demo 를 붙여 실행하세요."


def _korean_status_error(exc) -> str:
    """API가 돌려준 HTTP 오류를 수강생이 이해할 수 있는 한국어 안내로 바꿉니다.

    원문 메시지 대신 '무엇이 문제이고 무엇을 하면 되는지'를 알려 주고,
    문의할 때 쓸 수 있도록 요청 ID를 덧붙입니다.
    """
    status = exc.status_code
    detail = str(exc.message or "")
    lowered = detail.lower()

    if "credit balance" in lowered:
        message = (
            "API 크레딧이 부족합니다. platform.claude.com 의 Settings → Billing 에서 크레딧을 충전한 뒤 "
            "다시 실행하세요. (거절된 요청에는 요금이 청구되지 않습니다.) " + DEMO_HINT
        )
    elif status == 401:
        message = (
            "인증에 실패했습니다. 터미널에서 `ant auth login` 으로 다시 로그인하거나 "
            "ANTHROPIC_API_KEY 값을 확인하세요. " + DEMO_HINT
        )
    elif status == 403:
        message = "이 계정(또는 워크스페이스)에는 해당 기능을 사용할 권한이 없습니다. 조직 관리자에게 문의하세요."
    elif status == 404:
        message = f"요청한 모델({MODEL})이나 기능을 찾을 수 없습니다. SDK를 최신 버전으로 업데이트해 보세요."
    elif status == 413:
        message = "입력 내용이 너무 깁니다. 입력 파일의 내용을 줄여서 다시 시도하세요."
    elif status == 429:
        message = "짧은 시간에 요청이 너무 많았습니다. 1~2분 뒤에 다시 시도하세요."
    elif status >= 500:
        message = "Claude API 서버가 일시적으로 혼잡하거나 오류가 발생했습니다. 잠시 후 다시 시도하세요."
    elif status == 400:
        message = f"요청 형식에 문제가 있습니다. 입력 파일과 코드를 확인하세요. (원문: {detail})"
    else:
        message = f"API 오류가 발생했습니다. (원문: {detail})"

    request_id = getattr(exc, "request_id", None)
    suffix = f" [HTTP {status}" + (f" · 요청 ID {request_id}]" if request_id else "]")
    return message + suffix


def _first_text(response) -> str:
    """응답 콘텐츠 중 첫 번째 text 블록을 꺼냅니다 (thinking 블록은 건너뜀)."""
    for block in response.content:
        if block.type == "text":
            return block.text
    raise LLMError("응답에 텍스트가 없습니다.")


# ---------------------------------------------------------------------- #
# 파일 입출력 헬퍼
# ---------------------------------------------------------------------- #
def load_json(path: str | Path) -> dict[str, Any]:
    """JSON 파일을 읽어 dict로 반환합니다."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_text(filename: str, content: str) -> Path:
    """``output/`` 폴더에 텍스트 파일을 저장하고 경로를 반환합니다."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / filename
    path.write_text(content, encoding="utf-8")
    return path


def save_json(filename: str, data: dict[str, Any]) -> Path:
    """``output/`` 폴더에 JSON 파일을 저장합니다."""
    return save_text(filename, json.dumps(data, ensure_ascii=False, indent=2))


def render_front_template(template_relpath: str, data: dict[str, Any]) -> str:
    """``src/front``의 HTML 템플릿에서 ``page-data`` JSON 블록만 교체합니다.

    HTML 템플릿은 다음 블록을 정확히 하나 포함해야 합니다::

        <script id="page-data" type="application/json"> ... </script>
    """
    html = (FRONT_DIR / template_relpath).read_text(encoding="utf-8")
    start_tag = '<script id="page-data" type="application/json">'
    start = html.index(start_tag) + len(start_tag)
    end = html.index("</script>", start)
    # "</" 를 이스케이프해 JSON 안의 문자열이 script 태그를 닫지 못하게 합니다.
    payload = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return html[:start] + "\n" + payload + "\n" + html[end:]


def print_step(message: str) -> None:
    """실습 진행 상황을 보기 좋게 출력합니다."""
    print(f"\n▶ {message}", flush=True)


def is_demo_default() -> bool:
    """환경변수 MYAIEDU_DEMO=1 이면 기본값을 데모 모드로 합니다."""
    return os.environ.get("MYAIEDU_DEMO") == "1"
