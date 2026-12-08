# Git 작업 규칙

- 커밋 메시지: `<type>(<scope>): <요약>` — type은 feat / docs / fix / chore / test
  - 예: `feat(week07): 퍼스널 브랜딩 실습 코드 추가`
- 한 커밋 = 한 주차 또는 한 관심사. 환경 설정(.claude)과 콘텐츠는 분리 커밋 권장
- 커밋 전 확인: `cd src/back && python -m unittest discover -s tests` 통과
- 커밋 금지: `.env`, `src/back/output/`, API 키, 수강생 개인정보가 담긴 파일
- 강제 푸시(`--force`) 금지
