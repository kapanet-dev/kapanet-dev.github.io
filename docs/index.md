<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# KAPANET-DEV 열린 학습

> **비공식 프로젝트입니다.** 한국산업인력공단(Q-Net), 국토교통부, 한국감정평가사협회와 무관하며, 이들 기관의 승인·후원을 받지 않았습니다. 공식 정답·법령 해석·감정평가 결과를 보증하지 않으니 중요한 판단은 원문과 공식 자료로 확인하세요.
>
> *Unofficial project — not affiliated with or endorsed by HRDK (Q-Net), the Ministry of Land, Infrastructure and Transport (MOLIT), or the Korea Association of Property Appraisers.*

**함께 만드는 열린 학습 도구와 자료.**

KAPANET-DEV는 한국 감정평가사 시험의 공개 학습 자료와 관련 도구를 연결합니다.
이곳은 KAPANET-DEV의 프로젝트 안내 허브입니다. 기출문제, 실무기준·관계법령 스킬,
로컬 조회 도구와 공개 시장 데이터의 입구를 한곳에서 찾을 수 있습니다.

## 어디서 시작할까요?

<nav class="kapa-start" aria-label="홈 빠른 탐색" markdown="1">

- [1차 기출·최종 정답](https://github.com/kapanet-dev/kapa_exam/tree/main/first)
- [2차 기출문제](https://github.com/kapanet-dev/kapa_exam/tree/main/second)
- [1차 출제 주제 통계](topic-stats/1.md)
- [2차 출제 주제 통계](topic-stats/2.md)
- [실무자 안내](https://kapanet-dev.github.io/kapa_skills/docs/PRACTITIONER/)
- [로컬 MCP 설치 안내](https://kapanet-dev.github.io/kapa_mcp/)
- [시장 데이터 탐색](market-data.md)
- [업데이트 공지](updates/index.md)

</nav>

처음 오셨다면 역할을 하나 고르세요. 각 항목의 설치·사용 절차는 해당 저장소의 안내 한 곳에만 있고, 이 허브는 그곳으로 연결만 합니다.

- **수험생** — [1차 기출·최종 정답](https://github.com/kapanet-dev/kapa_exam/tree/main/first)에서 과목과 회차를 고르세요. 현행 기준으로 바뀐 문항은 원본과 구분해 [1차 개정판 대장](https://github.com/kapanet-dev/kapa_exam/tree/main/first/revised)에서 확인하세요. [2차 기출](https://github.com/kapanet-dev/kapa_exam/tree/main/second)에는 문제만 있고 정답·해설은 없습니다.
- **출제 주제 통계** — 과거 기출의 [1차](topic-stats/1.md)·[2차](topic-stats/2.md) 영역별 문항 수와 2차 소문항 수·배점을 확인하세요. 검토된 비공식 분류이며 미래 출제 예측이 아닙니다.
- **실무자** — 법령·실무기준과 업무별 읽는 순서는 [kapa_skills 실무자 안내](https://kapanet-dev.github.io/kapa_skills/docs/PRACTITIONER/)에서 시작하세요. 거래사례 선정이나 시점수정에 필요한 자료는 [거래사례](https://github.com/kapanet-dev/kapa_runtime/blob/main/docs/COMPARABLES.md)·[시점수정](https://github.com/kapanet-dev/kapa_runtime/blob/main/docs/TIME-ADJUSTMENT.md) 안내에서 확인합니다.
- **AI 클라이언트에서 기출·법령 자료 쓰기** — 설치와 문제 해결은 [kapa_mcp 설치 안내](https://kapanet-dev.github.io/kapa_mcp/) 한 곳을 따르세요. Claude Code와 Codex는 [설치 및 연결](https://kapanet-dev.github.io/kapa_mcp/install/)에서 각각 별도 절차로 등록하고, [연결 확인·제거·문제 해결](https://kapanet-dev.github.io/kapa_mcp/maintenance/)에서 점검합니다.
- **개발자·에이전트 준비** — 새 컴퓨터의 운영체제별 준비 절차와 공통 스킬은 [agent-kit](https://github.com/kapanet-dev/agent-kit), 추가 도구 비교는 [도구 목록](https://github.com/kapanet-dev/agent-kit/tree/main/tools)에서 확인하세요.

## 기본 설치와 선택 거래 조회

- **기본은 로컬 `kapa` 하나입니다.** 기출문제·지식·법령 원문 조회는 [kapa_mcp](https://kapanet-dev.github.io/kapa_mcp/)의 `kapa` 서버만 등록하면 됩니다.
- **`kapa-data`(아파트 거래 조회)는 선택이며 별도입니다.** `kapa`와 함께 설치되거나 활성화되지 않습니다. 쓰려면 [kapa_runtime의 안내](https://github.com/kapanet-dev/kapa_runtime#로컬-데이터-조회-mcp)에 따라 로컬 stdio 서버로 따로 등록해야 하며, 검증된 로컬 ACTIVE 스냅샷이 필요합니다. 외부 사용자에게 스냅샷을 제공하는 일은 **추후 예정**입니다. 수집 대상은 전국이며 서울부터 수집을 시작했습니다. 예를 들어 부산 해운대구를 조회할 때는 먼저 `get_data_coverage`로 해당 시군구와 계약월이 현재 로컬 스냅샷에 있는지 확인하세요. 범위 밖의 지역은 거래가 없다고 판단할 수 없습니다.
- **`kapa-data`가 없어도 `kapa`는 그대로 동작합니다.** 두 서버는 서로 호출하지 않고 자격증명을 공유하지 않으며, 거래 조회 결과가 근거 묶음(evidence bundle)에 자동으로 들어가지도 않습니다.
- **결과 읽는 법:** `no_data`는 검증된 스냅샷에서 조건에 맞는 거래가 0건이라는 뜻입니다. ACTIVE 스냅샷이 없거나(`no_active_release`) 손상·미검증(`active_snapshot_unverified` 오류)이면 0건이 아니라 조회 불가입니다. 둘을 같은 것으로 읽지 마세요.
- 모든 서버는 **내 컴퓨터의 로컬 연결**만 지원합니다. 공개 endpoint·터널, 공개 저장소 HEAD나 네트워크로의 대체 조회는 없습니다.

## 공지와 업데이트

- 플러그인과 로컬 MCP의 운영 세트(시험을 통과해 승격된 판)는 [업데이트 공지](updates/index.md)에 번호순으로 공지합니다.
- 변경 내용은 각 저장소의 CHANGELOG와 릴리스에서 확인하세요: [kapa_mcp 릴리스](https://github.com/kapanet-dev/kapa_mcp/releases), [kapa_mcp CHANGELOG](https://github.com/kapanet-dev/kapa_mcp/blob/main/CHANGELOG.md), [kapa_skills CHANGELOG](https://github.com/kapanet-dev/kapa_skills/blob/main/CHANGELOG.md).
- 설명·링크 오류와 보안 신고 경로는 [자료와 이용 안내](resources.md)의 “오류 수정과 보안 신고”에 있습니다.

<span id="resources"></span>

## 프로젝트 둘러보기

<nav class="kapa-start" aria-label="자료 안내" markdown="1">

- [기출문제와 정답](https://github.com/kapanet-dev/kapa_exam#readme)
- [법령·실무기준](https://kapanet-dev.github.io/kapa_skills/)
- [판례 읽기](https://github.com/kapanet-dev/kapa_knowledge/blob/main/docs/START.md)
- [시장 데이터](market-data.md)
- [MCP 설치](https://kapanet-dev.github.io/kapa_mcp/install/)
- [MCP 문제 해결](https://kapanet-dev.github.io/kapa_mcp/maintenance/)

</nav>

### 위키 모음

자주 묻는 질문과 사용 사례는 각 위키에서 확인하세요. 설치 절차와 버전은 아래 표의 공식 저장소 문서를 기준으로 합니다.

[기출문제](https://github.com/kapanet-dev/kapa_exam/wiki) · [시험·실무 자료 검색](https://github.com/kapanet-dev/kapa_mcp/wiki) · [법령·실무기준](https://github.com/kapanet-dev/kapa_skills/wiki) · [판례·해석](https://github.com/kapanet-dev/kapa_knowledge/wiki) · [시장 데이터](https://github.com/kapanet-dev/kapa_runtime/wiki)

[학습 허브](https://github.com/kapanet-dev/kapanet-dev.github.io/wiki) · [에이전트 환경 설정](https://github.com/kapanet-dev/agent-kit/wiki) · [공통 운영](https://github.com/kapanet-dev/.github/wiki) · [계정 안내](https://github.com/kapanet-dev/kapanet-dev/wiki)

### 저장소와 문서

[현행 구조와 저장소별 구현·제안 기능](https://github.com/kapanet-dev/.github/blob/main/docs/architecture.md)

소개는 각 저장소의 README를 바탕으로 정리했습니다. 세부 범위와 최신 상태는 링크한 원문을 기준으로 확인하세요.

| 프로젝트 | 무엇을 담고 있나요? | 안내 사이트 |
| --- | --- | --- |
| [kapa_exam](https://github.com/kapanet-dev/kapa_exam) | Q-Net에 공개된 감정평가사 제1차·제2차 시험 기출문제를 과목별·회차별·문항별 LaTeX 조각 파일로 정리합니다(`first/`, `second/`). 1차는 최종 정답을 포함하고, 2차는 정답·해설이 없습니다. | [시험 자료](https://github.com/kapanet-dev/kapa_exam#readme) |
| [kapa_skills](https://github.com/kapanet-dev/kapa_skills) | 법령·실무기준 컬렉션과 업무별 읽기 안내(실무자)를 제공하는 에이전트 스킬 저장소입니다. | [읽기 안내](https://kapanet-dev.github.io/kapa_skills/) |
| [kapa_mcp](https://github.com/kapanet-dev/kapa_mcp) | 저장된 문항·지식·원문 조회와 격리된 조판을 연결하는 로컬 전용 MCP 어댑터입니다. 설치·연결·문제 해결의 기준 문서입니다. | [설치 안내](https://kapanet-dev.github.io/kapa_mcp/) |
| [kapa_runtime](https://github.com/kapanet-dev/kapa_runtime) | 공공데이터 수집·정규화·데이터 릴리스·업무 상태 런타임입니다. 코드는 공개하며 운영 데이터와 자격증명은 저장소 밖에 둡니다. 선택 거래 조회 MCP `kapa-data`의 기준 문서입니다. | 저장소 README 참고 |
| [kapa_knowledge](https://github.com/kapanet-dev/kapa_knowledge) | 판례·법령해석·유권해석을 쟁점 지도로 묶고 kapa_skills의 조문·실무기준에 연결합니다. 원문 출처와 에이전트 검토 이력·참조 상태를 함께 기록하며, 법령 원문은 복제하지 않습니다. | [공개 판례 한 건 읽기](https://github.com/kapanet-dev/kapa_knowledge/blob/main/docs/START.md) |
| [.github](https://github.com/kapanet-dev/.github) | 공통 설정과 재사용 워크플로를 관리합니다. | 저장소 README 참고 |
| [agent-kit](https://github.com/kapanet-dev/agent-kit) | 새 컴퓨터 준비 키트와 범용 에이전트 도구·스킬 링크를 제공합니다(KAPANET-DEV 자료 연결은 kapa_mcp). | [도구 비교](https://github.com/kapanet-dev/agent-kit/tree/main/tools) |

## 공개 시장 데이터

[시장 데이터 탐색과 이용 안내](market-data.md)에서 설치 전 확인할 범위와 이용조건을 살펴보세요.

- [kapanet-dev/kapa-market-data](https://huggingface.co/datasets/kapanet-dev/kapa-market-data) — 출처: 국토교통부·공공데이터포털.
- [kapanet-dev/kapa-market-stats](https://huggingface.co/datasets/kapanet-dev/kapa-market-stats) — 출처: 국토교통부·공공데이터포털.
- [kapanet-dev/rone-stats](https://huggingface.co/datasets/kapanet-dev/rone-stats) — 출처: 한국부동산원 R-ONE.

공개 코드의 라이선스가 원자료의 이용조건을 대체하지 않습니다.

거래 조회 MCP `kapa-data`는 위 “기본 설치와 선택 거래 조회”를 따르며 MCP 설치 안내의 설치 대상이 아닙니다.

## 이용 전에

전사·변환 오류가 있을 수 있으며, 2차 공식 정답이나 법률 검증을 제공한다고 주장하지 않습니다.
[자료와 이용 안내](resources.md)에서 원문 확인, 재이용 조건과 보안 신고 경로를 확인하세요.

[GitHub 계정 둘러보기](https://github.com/kapanet-dev)

**English:** Pick your role above. Exam takers start with the exam repositories; practitioners with the kapa_skills practitioner guide; install and troubleshoot the local `kapa` MCP only from the kapa_mcp guide (Claude Code and Codex are documented separately). `kapa-data` (transaction lookup) is optional, registered separately from `kapa`, and never required; "0 transactions" and "no ACTIVE snapshot" are different results. agent-kit prepares a new machine.
