# v4 사례 생성 — 지시문 (?b=1, 01-정보설계.md v4 · 02-화면.md)

매일 07:50 KST 예약 실행(사용자 11/30 연결). 07:30 v1 생성과 같은 저장소에 push하므로 push 전에 rebase한다.
저장소 루트(service/)에서 순서대로. **웹 검색 최대 12회, 모델 Sonnet.** 값·날짜·출처를 지어내지 않는다. 못 찾으면 비운다.

0. `git fetch origin main && git checkout -B main origin/main`. `data/v4/history.json`의 date가 오늘 또는 어제인지 본다. 아니면 멈춘다(07:10 수집이 안 돈 날).
**검색어 규칙**: 모든 검색어에 오늘·어제 날짜를 넣는다(영어 "November 29 2026", 한국어 "2026년 11월 29일"처럼 `TZ=Asia/Seoul date`로 구한 실제 날짜). 날짜 없는 검색어는 지난해 기사만 나온다. 결과가 오래됐으면 날짜·매체 이름(Reuters, AP, CNBC, 연합뉴스, 뉴시스 등)을 바꿔 **배정된 횟수를 다 쓴 뒤에** 없다고 판단한다. 몇 번 만에 그만두지 않는다.
1. **사건 후보** (검색 4회): 최근 24시간 미국·한국 주요 매체에서 크게 다뤄진 일 중 범위 안의 것, 최대 4개.
   - 범위: **주제 제한 없음** — 세 기준(주목도·영향도·한국 영향)을 넘으면 무엇이든 (11/28 사용자). 기업 일이면 `kind: firm`, 그 밖은 `macro`. 기업 재무 칸은 엔비디아만, 기업 주가 칸은 없음
   - `web/v4/cases.json`에서 status가 `live`인 사례는 **모두** 후보에 다시 넣고 `same_as`에 그 id를 쓴다(계속 진행 중인지 코드가 다시 판단)
   - 최근 `기록` 사례와 같은 사건이 다시 크게 다뤄지면 `same_as`에 그 id, `reexpand: {"어제 날짜": [매체 2곳 {name,url}]}` — 어제 늘어난 기사가 **같은 사건**이라는 서로 다른 매체 2곳. 없으면 "다시 주목"를 붙이지 않는다(비슷한 다른 사건 기사가 섞여 늘어난 날 제외)
   - 후보마다: `key`(영문 소문자-하이픈), `name`(사건 이름만, 해석·예측 없이. 예: "중동 전쟁 시작"), `kind`(`macro`/`firm`), `date`(사건이 **처음 공개된 때를 한국 시간으로** 바꾼 날, YYYY-MM-DD. 예: 미국 동부 11/12 08:00 발표 = 한국 11/12 22:00 → 2026-11-12), `sources`(서로 다른 매체 2곳 이상 `{name,url}`), `gdelt_query`(GDELT 검색어, 영어. 예: `(Iran OR Israel) (oil OR crude)`)
   - 검색 4회는 **주제를 나눠서** 한다(시장 마감 요약만 4번 하지 않는다): ① 미국 큰일(연준·물가·고용·관세·전쟁·큰 기업 발표) ② 한국 큰일(한은·정부·환율·수출·큰 기업) ③ 유가·지정학 ④ 기술주·실적. 마감 요약 기사에 나온 "왜 움직였나"도 후보다
   - 검색은 **한 번에 하나씩** 하고 결과를 본 뒤 다음 검색어를 정한다(4개를 한꺼번에 보내지 않는다). 결과에 오늘·어제 기사가 없으면 검색어를 바꾼다: "today"/"yesterday"·요일("Monday")·"오늘"/"어제" 넣기, 매체 이름 바꾸기(Reuters·AP·CNBC·Yahoo Finance·연합뉴스·뉴시스·한국경제), 날짜가 안 보이는 기사는 WebFetch로 열어 날짜 확인
   - 후보가 하나도 없으면 3단계(흐름)에 쓸 검색을 여기에 더 써서 **12회를 다 쓸 때까지** 찾는다(4회에서 멈추면 build가 errors에 남긴다)
   - **오늘 draft가 이미 있으면**(같은 날 다시 돌린 경우) 덮어쓰지 말고 그 `candidates`·`searches`·`rejected`를 먼저 가져와 이어 쓴다. 이미 있는 후보는 2단계(주목도)부터 다시 검사한다
   - 검색마다 `searches`에 `{q, seen: [날짜가 오늘·어제인 기사 제목]}`를 남기고, 본 사건 중 후보로 안 넣은 건 `rejected`에 `{name, why}`(예: "주목도 기준 못 넘을 듯", "날짜 확인 안 됨")로 남긴다. 검색 기록이 4회 미만이면 build가 log errors에 남긴다
   - `data/v4/draft-YYYY-MM-DD.json`에 `{"date": …, "candidates": […], "searches": […], "rejected": […]}`로 쓴다
2. `python3 pipeline/v4_data.py attention data/v4/draft-YYYY-MM-DD.json` → `python3 pipeline/v4.py precheck data/v4/draft-YYYY-MM-DD.json`
   - `write_flow: true`인 후보만 3단계로. 하나도 없으면 4단계(build)만 돌린다 — 진행 중 사례가 `기록`으로 바뀐다
   - **사건 후보를 하나도 못 찾은 날도 멈추지 않는다**: `{"date": 오늘, "candidates": [], "searches": […], "rejected": […]}`로 draft를 쓰고 4·5단계(build·커밋·push)를 한다. 그래야 화면 기준 시각(A1)이 오늘로 바뀐다
3. **흐름** (검색 8회, 후보마다): 같은 파일 `flows.{key}`에 쓴다
   - `start_reason`: 사건이 왜 시장에 퍼졌나 한 줄, 과거형 "…했어요/…퍼졌어요" + 서로 다른 매체 2곳
   - `nodes`: 사건 뒤 실제로 움직인 칸. 각 `{id, cell 또는 media, parents, reason, reason_sources, link}`
     - `cell` = `pipeline/v4_cells.py` CELLS 키(값·방향·날짜는 코드가 채움). 거기 없는 칸(금·업종 지수 등)은 `media: {name, grp(gold/sector/…), value(화면 표기 그대로, 예: "온스당 $2,610"), dir(up/down/flat), country(us/kr), sources(서로 다른 매체 2곳이 같은 숫자)}`
     - `reason`: 그 칸이 **왜 움직였나** 과거형 한 줄(40자 안팎, "…해서 …했어요"). 근거는 **서로 다른 매체 2곳(`reason_sources`)만** 인정 — 연결표(`config/links-v4.json`)는 이유의 근거가 아니다(칸 사이 연결·앞으로 칸에만). 매체 2곳을 못 찾으면 그 칸을 쓰지 않는다
     - 칸 하나가 여러 칸으로 갈라지고(`parents` 같은 칸), 여러 칸이 하나로 합쳐질 수 있다(`parents` 여럿 — 이유에 두 원인을 같이 씀)
   - `future`: 앞으로 = 하나의 흐름
     - `release_code`: `config/schedule-2027.json`에서 흐름 칸과 관련된 30일 안 `verified` 발표 코드(없으면 null)
     - `header`: 발표 결과 조건, 의문형 "…나온다면?" (발표 없으면 끝 칸 상태 "원화가 더 약해진다면?")
     - `start`: `{cell, dir}` 조건이 가리키는 칸과 방향
     - 물가 → 금리: 칸이 기준금리(us_base·kr_base)면 4번, 시장 금리(국채 10년 등)면 18번(기대 물가 → 장기 금리). 연결 묶음은 `pipeline/v4_cells.py` LINK_MAP
     - `nodes`: `{id, cell 또는 media, parent(위 칸 id, 첫 칸은 "fstart"), link(연결표 번호 — 필수), reason, unknown_why}`. 중간 칸 이유는 "…해서 더 오르기/내리기 쉬워요", 끝 칸은 "…해서요". 이번엔 그 연결이 안 통한다는 매체 2곳 보도가 있으면 `unknown_why`(왜 모르는지 한 줄) + `unknown_sources`(서로 다른 매체 2곳). 실제 방향이 연결과 반대인지는 코드가 본다
   - `pending`: 아직 남은 일(D8) — 사건과 **같은 주체·같은 일**인데 결론이 안 난 조사·소송·협상·심사. 날짜가 있어 `release`가 될 수 있는 것, 이미 끝난 일은 넣지 않는다. 없으면 빈 목록
     - `{name, date(그 일이 진행 중이라는 최근 소식 날짜, 한국 시간), reason, sources, effect_sources 또는 effect_link, resolved}`
     - `sources`: 진행 중이라는 근거 — 공식 발표·공시는 1개(`official: true`), 아니면 서로 다른 매체 2곳
     - `effect_sources`: 결과가 흐름의 칸(또는 그 회사·업종·지수)을 움직일 수 있다는 서로 다른 매체 2곳. 또는 `effect_link`(연결표 번호)
     - `reason`: "{진행 중인 사실}. 결과에 따라 {칸}이 흔들릴 수 있어요" — 좋다·나쁘다 단정 금지
     - 결과가 공식 발표되면 `resolved`에 그 날짜(화면에서 내려감)
   - 근거 `매체` = 기자·편집이 있는 언론·통신사, 또는 공식 기관·회사 공식 발표. 개인 블로그·커뮤니티·SNS·위키·원 출처 없는 모음 사이트·회사 블로그는 근거가 아니다(코드 `NOT_MEDIA`도 걸러냄). 매체 2곳은 이 기준으로 센다
   - 문장 공통: 전문용어 대신 풀어서. 숫자는 칸 값에만(코드가 채움). 매수·매도 권유, 목표가, 주가 전망 금지
4. `python3 pipeline/v4.py build data/v4/draft-YYYY-MM-DD.json` → `web/v4/cases.json`, `data/v4/log-YYYY-MM-DD.json`. **검사에서 빠진 칸은 고치지 않고 그대로 둔다.**
5. 아래 명령을 한 줄씩 따로 실행한다: `git add data/v4 web/v4` → `git commit -m "v4 YYYY-MM-DD"` → `git pull --rebase origin main` → `git push origin HEAD:main`. 바꾸는 파일은 data/v4/*와 web/v4/*뿐이다. 끝나면 log의 passed·errors 개수를 한 줄로 남긴다.

지난 초안(`data/v4/draft-*.json`)을 복사하지 않는다. 오늘 검색한 것만 쓴다.
