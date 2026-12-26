<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# 자료와 이용 안내

## 원문을 최종 기준으로

- **1차 기출문제·정답**: [kapa_exam 1차 README](https://github.com/kapanet-dev/kapa_exam/blob/main/first/README.md)의 출처와 정확성 안내를 확인하세요. 수록 정답은 공식 최종 정답의 전사본이며 변환·전사 오류가 있을 수 있습니다.
- **1차 문항 난이도** — [Hugging Face 데이터셋](https://huggingface.co/datasets/kapanet-dev/kapa-exam-1st-difficulty)에서 문항을 고르기 전에 [조판 후보 선정 조건](exams.md#first-difficulty)을 확인하세요.
- **2차 기출문제**: [kapa_exam 2차 README](https://github.com/kapanet-dev/kapa_exam/blob/main/second/README.md)를 확인하세요. 논술형 시험의 공식 정답은 공개되지 않으며 저장소에도 정답·해설이 없습니다.
- **실무기준·관계법령**: [kapa_skills README](https://github.com/kapanet-dev/kapa_skills#readme)의 입구와 읽기 규칙을 따르세요. 요약만으로 판단하지 말고 원문과 판본을 확인하세요.
- **로컬 MCP(`kapa`)**: [kapa_mcp 설치 사이트](https://kapanet-dev.github.io/kapa_mcp/)에서 설치 범위와 안전 경계를 확인하세요. 설치·문제 해결은 그곳만 기준입니다. 저장소 공개는 공개 endpoint·터널 운영 허용을 뜻하지 않습니다.
- **시장 자료**: 개별 거래와 시장 통계의 수집 대상은 전국입니다. 전국 집계와 지역별 수치는 별개입니다. 부산의 월세지수를 이용하려면 해당 판본에 지역과 조사월이 수록됐는지 먼저 확인하세요. [공개 데이터셋](https://huggingface.co/datasets/kapanet-dev/kapa-market-data)과 [kapa_runtime README](https://github.com/kapanet-dev/kapa_runtime#readme)의 범위·제외·미확인 사항을 확인하세요. 선택 조회 서버 `kapa-data`는 `kapa`와 별도 등록이며 [로컬 데이터 조회 MCP 안내](https://github.com/kapanet-dev/kapa_runtime#로컬-데이터-조회-mcp)를 따릅니다. 조회 0건과 ACTIVE 스냅샷 부재·손상은 다른 상태입니다.

시험 관련 원본은 [Q-Net 감정평가사](https://www.q-net.or.kr/cst003.do?id=cst00309&gSite=L&gId=60)에서 확인하세요.
이 허브는 원본 시험지, 법령 본문이나 운영 데이터를 재배포하지 않고 각 자료의 입구를 연결합니다.

## 라이선스와 출처

**이용 조건**

| 자료 | 재이용 전에 확인할 사항 |
| --- | --- |
| 공통 워크플로 | .github의 [AGPL-3.0-only](https://github.com/kapanet-dev/.github/blob/main/LICENSE)가 적용됩니다. |
| 자체 코드·문서 | 허브 고유 문서·설정에는 [AGPL-3.0-only](https://github.com/kapanet-dev/kapanet-dev.github.io/blob/main/LICENSE)가 적용됩니다. 적용 범위는 [허브 NOTICE](https://github.com/kapanet-dev/kapanet-dev.github.io/blob/main/NOTICE.md)와 각 저장소의 고지([스킬](https://github.com/kapanet-dev/kapa_skills/blob/main/NOTICE.md) · [지식 자료](https://github.com/kapanet-dev/kapa_knowledge/blob/main/NOTICE.md) · [MCP](https://github.com/kapanet-dev/kapa_mcp/blob/main/NOTICE))를 확인하세요. |
| 시험 원자료 | 해당 회차의 출처와 이용조건을 확인하세요. [NOTICE](https://github.com/kapanet-dev/kapa_exam/blob/main/NOTICE.md), 1차 [SOURCES](https://github.com/kapanet-dev/kapa_exam/blob/main/first/docs/SOURCES.md), 2차 [SOURCES](https://github.com/kapanet-dev/kapa_exam/blob/main/second/docs/SOURCES.md). |
| 외부 도구·시장 데이터 | [도구 목록](https://github.com/kapanet-dev/agent-kit/tree/main/tools)에 소개된 도구는 각 도구의 라이선스를 따릅니다. [공개 시장 데이터](https://huggingface.co/kapanet-dev)는 각 데이터셋 카드에서 제공기관과 이용조건을 확인하고 재이용 시 출처를 표기하세요. |

코드 라이선스는 시험지·법령·시장 데이터 등 원자료에 대한 새로운 이용허락이 아닙니다.

## 오류 수정과 보안 신고

- **설명·링크 오류 (공개)** — [허브 Issues](https://github.com/kapanet-dev/kapanet-dev.github.io/issues)에 해당 페이지 주소, 잘못된 문구나 링크, 기대한 내용과 확인 근거를 적어 주세요. 기출 전사 오류는 해당 시험 저장소에 과목·회차·문항 번호를 함께 알려 주세요.
- **취약점 (비공개)** — 공개 이슈나 PR 대신 [허브의 비공개 신고 안내](https://github.com/kapanet-dev/kapanet-dev.github.io/blob/main/SECURITY.md)를 따르세요. 신고 기능이 보이지 않으면 상세 내용을 공개하지 말고 관리자에게 기능 활성화만 요청하세요.

어느 경로에서도 실제 자격증명·개인 경로·운영 데이터를 보내지 마세요.

**English:** Check the notice for the material you plan to reuse; code licenses do not cover third-party sources. Use Issues for corrections and the private security channel for vulnerabilities.

## 방문 통계

운영 사이트는 Cloudflare Web Analytics를 설정한 경우 상세 페이지를 포함한 공개 문서에서 방문과 페이지 조회 수를 집계합니다. 브라우저가 Cloudflare에 페이지 주소, 유입 주소와 성능 정보를 보낼 수 있습니다. 방문 수는 고유 이용자 수와 다릅니다.

현재 주소에 검색 조건이나 문서 내 위치 표시가 있거나 유입 주소가 외부 상세 경로이거나 검색 조건을 포함하면 집계에서 제외합니다. 브라우저에서 Do Not Track(DNT) 또는 Global Privacy Control(GPC)을 켜면 분석 스크립트를 불러오지 않습니다.

## 광고와 개인정보·쿠키

운영 허브의 공개 문서는 Google AdSense 광고 스크립트를 불러옵니다. Google과 제3자 광고 업체는 공개 허브에서 광고를 제공하고 효과를 측정하기 위해 IP 주소, 방문한 페이지 주소, 브라우저 정보와 쿠키 등 온라인 식별자를 처리할 수 있습니다. Google과 파트너는 이 사이트와 다른 사이트의 과거 방문 기록을 바탕으로 맞춤 광고를 표시할 수 있습니다. 회원 가입이나 댓글 작성에 동의해도 맞춤 광고에 동의한 것으로 처리하지 않습니다. 방문 통계 거부 설정과 광고 설정은 서로 별개입니다.

[Google의 데이터 이용 안내](https://policies.google.com/technologies/partner-sites?hl=ko)에서 처리 방식을 확인하고 [내 광고 센터](https://myadcenter.google.com/)에서 Google 맞춤 광고를 끌 수 있습니다. [제3자 광고 선택 도구](https://optout.aboutads.info/)에서 참여 업체별 설정을 변경하거나 브라우저에서 쿠키를 제한할 수 있습니다. 맞춤 광고를 꺼도 일반 광고는 표시될 수 있습니다.
