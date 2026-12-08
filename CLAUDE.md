# myAIEdu — 직장인을 위한 8주 생성형 AI 커리큘럼

이 저장소는 직장인 대상 8주 과정 「생성형 AI로 나를 브랜딩하고 비즈니스로 연결하기」의
강의록·실습 가이드·예시 코드를 관리한다.

## 폴더 구조

```
docs/curriculum/            # 강의 문서 (마크다운)
  overview.md               # 8주 전체 로드맵
  weekNN/lecture.md         # 주차별 강의록
  weekNN/lab-guide.md       # 주차별 실습 가이드
src/back/                   # Python 실습 코드 (작업 디렉터리 기준: src/back)
  common/llm_client.py      # Claude API 공통 래퍼 (데모 모드 포함)
  weekNN/*.py               # 주차별 실습 스크립트
  data/                     # 실습용 샘플 입력 데이터
  tests/                    # unittest 기반 스모크 테스트
src/front/                  # 정적 HTML 실습 결과물 템플릿
  weekNN/*.html
.claude/rules/              # 콘텐츠·코드·Git 작성 규칙
.claude/skills/             # 주차별 콘텐츠 생성 스킬
```

## 자주 쓰는 명령

```bash
cd src/back
pip install -r requirements.txt          # anthropic SDK 설치
python -m week07.brand_builder --demo    # API 키 없이 데모 실행
python -m week08.experience_to_business --demo
python -m week08.revenue_simulator
python -m unittest discover -s tests -v  # 스모크 테스트 (API 호출 없음)
```

## 작업 원칙

- 새 주차를 만들 때는 `.claude/skills/weekly-lesson-builder/SKILL.md` 절차를 따른다.
- 문서 규칙은 `.claude/rules/curriculum-content.md`, 코드 규칙은
  `.claude/rules/python-code.md`, `.claude/rules/frontend-code.md`를 따른다.
- 모든 실습 코드는 `--demo` 모드로 API 키 없이 끝까지 실행되어야 한다.
- 커밋 규칙은 `.claude/rules/git-workflow.md`를 따른다.
