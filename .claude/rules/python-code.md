# Python 실습 코드 규칙

적용 대상: `src/back/**/*.py`

- Python 3.10+ 문법. 표준 라이브러리 + `anthropic` SDK만 사용 (수강생 설치 부담 최소화)
- Claude 호출은 반드시 `common/llm_client.py`를 거친다. 스크립트에서 SDK를 직접 import하지 않는다.
  - 기본 모델: `claude-opus-5-5`, `output_config.effort` 명시
  - 서버 측 거절 폴백(`fallbacks: "default"`) 활성화, `stop_reason == "refusal"` 처리
  - 구조화 출력이 필요하면 `output_config.format`(JSON Schema) 사용
- 모든 스크립트는 `--demo` 플래그로 API 키 없이 끝까지 실행되어야 한다 (샘플 응답 사용).
- 실행 방법은 `cd src/back && python -m weekNN.script_name` 으로 통일.
- 결과물은 `src/back/output/` 에 저장 (git 무시 대상).
- API 키를 코드·문서에 하드코딩하지 않는다. `.env.example`만 커밋한다.
- 수강생이 읽는 코드이므로 함수마다 한국어 docstring, 단계별 주석을 단다.
- 새 스크립트를 추가하면 `tests/`에 데모 모드 스모크 테스트를 추가한다.
