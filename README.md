# 줄넘기 · 3×3 큐브 대회 통합 알림판 (GitHub Pages 통합 배포용)

줄넘기 협회·연맹 10곳(26건)과 3×3 큐브 협회·지역·청소년 대회 7곳(21건)을 하나로 통합한 **총 47건**의 GitHub Pages용 패키지입니다.

## 업로드 방법 (기존 `-` 저장소 업데이트 기준)

1. 이 압축 파일(`jumprope_cube_github_pages_pack.zip`)의 압축을 풉니다.
2. 기존 GitHub 저장소(`https://github.com/leekunho8062/-`)로 이동합니다.
3. **Add file → Upload files**를 눌러 압축을 푼 파일(`index.html`, `README.md` 및 자동 갱신 스크립트)을 올려 **Commit changes**로 덮어씁니다.
4. 1~2분 뒤 `https://leekunho8062.github.io/-/`에서 통합 알림판을 바로 사용할 수 있습니다.

## 주요 기능
- 상단 **전체 종목 / 줄넘기 / 3×3 큐브** 전환 버튼으로 종목별 필터링
- 한국 표준시(KST) 실시간 시계 및 **현재·예정** 기본 표시 (`전체` / `종료`에서 2026년 기록 확인 가능)
- 월간 캘린더, 협회·연맹 디렉터리, `.ics` 일정 저장, 모바일 하단 내비게이션
- 줄넘기 자동 수집용 `scraper.py` 및 GitHub Actions 워크플로우(`.github/workflows/update-competitions.yml`) 포함
