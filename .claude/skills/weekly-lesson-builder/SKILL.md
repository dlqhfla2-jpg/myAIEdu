---
name: weekly-lesson-builder
description: myAIEdu 8주 커리큘럼의 특정 주차 강의록·실습 가이드·Python/HTML 예시 코드를 규칙에 맞게 생성하고 검증한다. "N주차 자료 만들어줘", "강의록 생성", "실습 코드 추가" 요청 시 사용.
---

# 주차별 강의 콘텐츠 생성 스킬

## 입력

- 주차 번호(NN)와 주제명 — `docs/curriculum/overview.md`의 로드맵 표에서 확인

## 절차

1. **맥락 파악**
   - `docs/curriculum/overview.md`에서 해당 주차의 목표와 앞뒤 주차 연결을 읽는다.
   - 직전 주차 `lecture.md`의 "다음 주 예고"와 과제를 확인해 이어지게 만든다.
2. **강의록 작성** — `docs/curriculum/weekNN/lecture.md`
   - `templates/lecture-template.md` 골격과 `.claude/rules/curriculum-content.md` 필수 섹션을 따른다.
3. **실습 코드 작성**
   - Python: `src/back/weekNN/<기능>.py` — `common/llm_client.py`의 `LLMClient`만 사용,
     `--demo` 모드용 샘플 응답을 함께 정의한다.
   - HTML: `src/front/weekNN/<결과물>.html` — `page-data` JSON 블록 방식.
   - 샘플 입력: `src/back/data/weekNN_*.json`
4. **실습 가이드 작성** — `docs/curriculum/weekNN/lab-guide.md`
   - 실제 작성한 코드의 실행 명령과 출력 경로를 그대로 적는다 (가정한 경로 금지).
5. **검증**
   ```bash
   cd src/back
   python -m weekNN.<script> --demo          # 데모 실행 성공 확인
   python -m unittest discover -s tests -v   # 스모크 테스트 추가 후 실행
   ```
   - 생성된 HTML이 `output/`에 저장되었는지, JSON 블록이 올바르게 치환되었는지 확인
6. **목차 갱신** — `docs/curriculum/overview.md`의 해당 주차 행에 문서 링크 추가
7. **커밋** — `.claude/rules/git-workflow.md` 형식으로 커밋

## 완료 기준

- [ ] 강의록·실습 가이드가 규칙의 필수 섹션을 모두 포함
- [ ] 모든 스크립트가 `--demo`로 실행 성공
- [ ] 스모크 테스트 통과
- [ ] 문서에 적힌 명령/경로가 실제 파일과 일치
