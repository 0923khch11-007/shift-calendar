# 작업 원본 (dev/)

이 폴더는 교대근무 달력을 **고치고 배포할 때 쓰는 원본과 도구**입니다.
저장소 루트의 `index.html`·`sw.js`·`manifest.webmanifest`·아이콘은 여기서 만들어진 **배포본**이므로 직접 고치지 않습니다.

## 파일

| 파일 | 역할 |
|---|---|
| `교대근무.html` | **원본** (claude.ai 공유 링크판). 모든 수정은 이 파일에서 |
| `build_pwa.py` | 원본 → 저장소 루트 앱판(index.html, manifest.webmanifest, sw.js, .nojekyll) 생성. sw.js 저장본 이름은 내용 해시로 자동 변경 |
| `make_icons.py` | 앱 아이콘 4개 생성 (보통 다시 만들 필요 없음) |
| `tests/t_devices.py` | 갤럭시(삼성 인터넷·크롬·카카오톡)·아이폰(사파리·카카오톡) 화면 크기별 점검 + 설치 가능·오프라인 점검 (루트 앱판 기준) |
| `tests/t_overtime.py` | 날짜 창: 내 조·연차·반차·잔업 저장/계산/오류 안내/예전 메모 호환/삭제, 월·연간 집계 |
| `tests/t_otsplit.py` | 앞잔업·뒷잔업 시각·밤낮·수당, 앞+뒤 동시, 선택 없이 저장 막기, 예전 잔업 기록 합계 유지 |
| `tests/t_sunwork.py` | 일요일 설날(2027-02-07) 3조 특근, 날짜별 특근↔휴무·원래대로 |
| `tests/t_weekday.py` | 평일 특근·휴무 지정: 적용 근무제(모두·3조만·4조만), 월간·연간 집계, 원래대로, 공휴일 창은 그대로 |
| `tests/t_dayteam.py` | 날짜 창 윗부분이 근무설정(동시 비교·3조만·4조만, 전체 조·한 조)에 맞게 나오는지, 다른 조로 저장된 연차·잔업 보존 (루트 앱판 기준) |
| `tests/t_viewfix.py` | 이 날 근무 칸·오늘 근무 표시·연차 합계가 근무설정과 맞는지, 저장 전 확인, 메모 글자 그대로, 뒤로가기로 창만 닫기 (루트 앱판 기준) |
| `tests/t_memoclose.py` | 날짜 창 아래 버튼(닫기·저장·삭제) 크기, 키보드가 올라왔을 때 버튼이 보이는지, 지정만 있는 날 삭제 숨김 (루트 앱판 기준) |
| `tests/t_settings.py` | 첫 화면(제목·오늘 근무 고정, 오늘 칸 보임), 하단 바 근무설정 창, 위치 변경 안내 1회 (루트 앱판 기준) |
| `tests/t_viewchip.py` | 년·월 옆 근무설정 표시 버튼: 글자·색, 누르면 근무설정 창, 폰 폭별 한 줄 유지 (루트 앱판 기준) |
| `tests/t_pay.py` | 월급 계산(세전만): 세전 합계, 공제·세후 표시 없음, 예전 입력값 호환, 저장, 좁은 폰 넘침 |
| `tests/t_textsize.py` | 달력 칸 근무 글자 크기(폰), 글자 1.3배까지 칸 밖으로 넘치지 않는지, PC 크기 유지 (루트 앱판 기준) |
| `tests/t_holidaycell.py` | 폰 공휴일·특근 칸이 평일 칸과 같은 크기인지, 이름·잔업·메모 순서, 글자 1.3배까지 넘침, PC 유지 (루트 앱판 기준) |
| `tests/t_today.py` | 오늘 칸 금색 테두리(라이트·야간), 안쪽 폭이 옆 칸과 같은지, 글자 1.3배까지 꺾임, 설명서 색 안내 (루트 앱판 기준) |
| `tests/t_screenmode.py` | 화면 모드(라이트·야간) 전환·저장, 예전 자동 값 처리, 강제 다크에서 색 유지, 야간 글자 명암비 (루트 앱판 기준) |

## 고치고 배포하는 순서

```bash
# 0) 저장소 받기 (claude.ai 채팅에서는 add_repo 로 push 권한 연결 후)
git clone https://github.com/0923khch11-007/shift-calendar && cd shift-calendar

# 1) dev/교대근무.html 수정

# 2) 앱판 만들기
python3 dev/build_pwa.py

# 3) 점검 (Playwright + /usr/bin/google-chrome)
python3 dev/tests/t_devices.py
python3 dev/tests/t_overtime.py
python3 dev/tests/t_otsplit.py
python3 dev/tests/t_sunwork.py
python3 dev/tests/t_weekday.py
python3 dev/tests/t_dayteam.py
python3 dev/tests/t_viewfix.py
python3 dev/tests/t_settings.py
python3 dev/tests/t_viewchip.py
python3 dev/tests/t_memoclose.py
python3 dev/tests/t_screenmode.py
python3 dev/tests/t_pay.py
python3 dev/tests/t_textsize.py
python3 dev/tests/t_holidaycell.py
python3 dev/tests/t_today.py

# 4) claude.ai 공유 링크(아티팩트)에도 dev/교대근무.html 을 index.html 로 게시
#    slug dba7d437-5cc5-4c72-a72c-27c09d6578fa · 공개 상태(shared_live "public", artifact_title "교대근무")

# 5) 저장·배포
git add -A && git -c user.name="0923khch11-007" -c user.email="0923khch11-007@users.noreply.github.com" commit -m "변경 내용"
git -c push.negotiate=true push origin main
# Pages 배포 확인: gh api repos/0923khch11-007/shift-calendar/actions/runs --jq '.workflow_runs[0] | "\(.head_sha[0:7]) \(.status) \(.conclusion)"'
# 실제 주소 반영 확인: https://0923khch11-007.github.io/shift-calendar/sw.js?check=<번호> 의 CACHE 값이 build_pwa.py 출력과 같은지
```

## 알아둘 것

- 링크판과 앱판은 같은 원본입니다. 앱판은 `window.SHIFT_APP_SITE = true` 로 구분되어 설치 안내 문구 등이 달라집니다 (`.only-app` / `.only-link`).
- 사용자 데이터는 모두 각 기기의 localStorage 에만 저장됩니다. 키 이름을 바꾸면 기존 기록이 사라지니 바꾸지 않습니다.
  - `cosmo_unified_memo_v2_YYYY-MM-DD` : 날짜 기록 `{cat, text, team, leave('full'|'half'), ot{h(합계), when:'split', f(앞잔업 시간), b(뒷잔업 시간)}}` (예전 ot `when` 값: `auto` = 뒷잔업으로 읽음, `day`/`night` = 그때 계산 그대로) (예전 cat `leave`/`half` 도 읽음)
  - `cosmo_unified_restDays` : 날짜별 지정 `{날짜: 'off'|'work'}` (예전 값 `true` = 'off', `'work:AC'` = 고른 조만). 평일은 `'dwork'`(특근)·`'doff'`(휴무), 뒤에 `:3`·`:4`가 붙으면 그 근무제만
  - `cosmo_unified_pinnedTeam`, `cosmo_unified_viewMode`, `cosmo_unified_lastSelectedTeam`, `cosmo_unified_labelStyle`, `cosmo_unified_shiftHourUnit`, `cosmo_unified_hourlyWage`, `cosmo_unified_leaveTotal`(연도별 연차 총 일수 `{"2026":15}`)
  - `cosmo_unified_payInfo` : 월급 계산 입력값 `{base 기본급, allow 각종수당}` (예전 공제 설정 값 fam·kid·union·np·hi가 남아 있어도 쓰지 않음)
  - `cosmo_unified_ctrlOpen`(예전 보기 설정 펼침 값, 지금은 예전 사용자 구분용으로 읽기만), `cosmo_unified_noticeSettingsMoved`(위치 변경 안내를 봤는지), `cosmo_unified_screenMode`(화면 모드 `light`|`night`, 없거나 예전 값 `auto`면 라이트)
- 화면 모드: `<html data-screen="light|night">`. 색은 `--bg-…`(바탕)·`--tx-…`(글자)·`--ln-…`(선) 변수로 쓰고, 이름 뒤 값은 라이트 색 코드. 새 색을 넣을 때도 변수로 만들고 야간 묶음(`html[data-screen="night"]`)에 짝을 넣기.
- 아이폰 대응: 입력칸 글자 16px 이상, 마우스 올림 효과는 `@media (hover: hover)` 안에만, `-webkit-backdrop-filter` 함께 쓰기.
- 음력 공휴일(설·추석·부처님오신날) 자료 `LUNAR_DAYS` 는 2026~2028년만 있습니다.
