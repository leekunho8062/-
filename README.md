# 줄넘기 대회 통합 알림판 (자동 갱신 패키지)

이 패키지를 **GitHub Pages(무료)**에 올리면 **GitHub Actions**가 6시간마다 자동으로 협회 게시판을 확인해 `competitions.json`을 갱신하고, 휴대폰·PC에서 **갱신** 버튼을 누를 때마다 새 공지를 자동으로 불러옵니다.

## 설치 방법 (3분 완료)
1. [GitHub](https://github.com)에 로그인한 뒤 새 저장소(Repository, `Public`)를 만듭니다.
2. 이 압축을 푼 폴더 안의 파일(`index.html`, `competitions.json`, `scraper.py`, `requirements.txt`, `.github/workflows/update-competitions.yml`)을 저장소에 업로드합니다.
3. 저장소의 **Settings → Pages → Build and deployment → Source: `Deploy from a branch` (`main` / `/ (root)`)**로 설정하고 저장합니다.
4. 몇 분 뒤 생성된 `https://<아이디>.github.io/<저장소이름>/` 주소를 카카오톡에 공유하거나 휴대폰 브라우저에서 **홈 화면에 추가**해 사용합니다.

## 자동 수집 수동 테스트
- 저장소 상단 **Actions** 탭 → **Update Jump Rope Competitions** → **Run workflow** 버튼을 누르면 즉시 협회 사이트를 확인해 `competitions.json`을 갱신합니다.
