<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# KAPANET-DEV

## 어디서 시작할까요? { #_1 }

<nav class="kapa-start kapa-audiences" aria-label="대상별 안내" markdown="1">

- [수험생 안내<br><em>기출문제와 출제 통계</em>](exams.md)
- [실무자 안내<br><em>평가 절차와 시장 자료</em>](practitioners.md)

</nav>

<nav class="kapa-start kapa-hubs" aria-label="홈 빠른 탐색" markdown="1">

- [시장 데이터](market-data.md)
- [법령·실무기준](standards.md)
- [스킬](skills.md)

</nav>

- **두 분야 모두** 에이전트가 [스킬](skills.md)로 검토 순서를 잡고 [MCP](https://kapanet.dev/kapa_mcp/)로 기출과 법령 원문을 찾을 수 있습니다.

> **비공식 프로젝트입니다.** 한국산업인력공단(Q-Net), 국토교통부, 한국감정평가사협회와 무관하며, 이들 기관의 승인·후원을 받지 않았습니다. 공식 정답·법령 해석·감정평가 결과를 보증하지 않으니 중요한 판단은 원문과 공식 자료로 확인하세요.
>
> <em lang="en">Unofficial project — not affiliated with or endorsed by HRDK (Q-Net), the Ministry of Land, Infrastructure and Transport (MOLIT), or the Korea Association of Property Appraisers.</em>

## Claude·Codex와 함께 시작하기 { #agents }

웹을 읽을 수 있는 에이전트에 **https://kapanet.dev/** 와 함께 아래 예시 중 하나를 전달하세요. 자료를 열 수 없다면 필요한 원문이나 파일명을 먼저 알려 달라고 요청하세요.

- [시험 문제 풀이와 답안 구성](exams.md#agent-exam) — 회차와 문항을 지정해 출제 당시 근거와 현행 기준을 비교합니다.
- [평가 근거와 비교사례 검토](practitioners.md#agent-work) — 평가 목적과 기준시점에 맞춰 적용 요건과 사례 선정 이유를 정리합니다.

**MCP를 설치했다면** 연결된 도구 목록을 먼저 확인하세요. 기본 [MCP](https://kapanet.dev/kapa_mcp/install/)에서 `kapa_route_task`로 작업 경로를 찾고, 기출은 `kapa_search_questions`, 법령·판례는 `kapa_search_knowledge`로 검색한 뒤 원문을 대조하세요. 설치 판본과 웹 공개판의 날짜가 다르면 답변에 사용한 판본을 밝히세요.

## 공지와 업데이트 { #_3 }

[업데이트 공지](updates/index.md) · [릴리스](https://github.com/kapanet-dev/kapa_mcp/releases) · [조회 도구 변경 이력](https://github.com/kapanet-dev/kapa_mcp/blob/main/CHANGELOG.md) · [스킬 변경 이력](https://github.com/kapanet-dev/kapa_skills/blob/main/CHANGELOG.md)

<span id="resources"></span>

## 프로젝트 둘러보기 { #_4 }

### 시험 안내 { #exam-links }

[기출문제·정답, 출제 통계와 시험 법령](exams.md)

### 시장 데이터 { #_7 }

[공시가격 3종](market-data.md#official-prices) · [시장 데이터 이용 안내](market-data.md) · [거래 자료](https://huggingface.co/datasets/kapanet-dev/kapa-market-data) · [시장 통계](https://huggingface.co/datasets/kapanet-dev/kapa-market-stats) · [부동산원 통계](https://huggingface.co/datasets/kapanet-dev/rone-stats) · [KOSIS 월간 지수](market-data.md#indices)

### 법령·실무기준 { #law-links }

[판례 읽기](https://github.com/kapanet-dev/kapa_knowledge/blob/main/docs/START.md) · [거래사례](https://github.com/kapanet-dev/kapa_runtime/blob/main/docs/COMPARABLES.md) · [시점수정](https://github.com/kapanet-dev/kapa_runtime/blob/main/docs/TIME-ADJUSTMENT.md)

### 스킬 { #skill-links }

[스킬 안내](skills.md) · [도구 비교](https://github.com/kapanet-dev/agent-kit/tree/main/tools)

**기본 설치와 선택 거래 조회**{ #_2 }

[로컬 조회 도구](https://kapanet.dev/kapa_mcp/) · [설치](https://kapanet.dev/kapa_mcp/install/) · [문제 해결](https://kapanet.dev/kapa_mcp/maintenance/) · [선택 거래 조회](https://github.com/kapanet-dev/kapa_runtime#로컬-데이터-조회-mcp)

### 위키 모음 { #_5 }

자주 묻는 질문과 사용 사례는 각 위키에서 확인하세요. 설치 절차와 버전은 각 저장소의 문서를 기준으로 합니다.

[기출문제](https://github.com/kapanet-dev/kapa_exam/wiki) · [시험·실무 자료 검색](https://github.com/kapanet-dev/kapa_mcp/wiki) · [법령·실무기준](https://github.com/kapanet-dev/kapa_skills/wiki) · [판례·해석](https://github.com/kapanet-dev/kapa_knowledge/wiki) · [시장 데이터](https://github.com/kapanet-dev/kapa_runtime/wiki)

[허브 위키](https://github.com/kapanet-dev/kapanet-dev.github.io/wiki) · [에이전트 환경 설정](https://github.com/kapanet-dev/agent-kit/wiki) · [공통 운영](https://github.com/kapanet-dev/.github/wiki) · [계정 안내](https://github.com/kapanet-dev/kapanet-dev/wiki)

### 저장소와 문서 { #_6 }

[현행 구조와 저장소별 구현·제안 기능](https://github.com/kapanet-dev/.github/blob/main/docs/architecture.md)

[kapa_exam](https://github.com/kapanet-dev/kapa_exam) · [kapa_skills](https://github.com/kapanet-dev/kapa_skills) · [kapa_mcp](https://github.com/kapanet-dev/kapa_mcp) · [kapa_runtime](https://github.com/kapanet-dev/kapa_runtime) · [kapa_knowledge](https://github.com/kapanet-dev/kapa_knowledge) · [.github](https://github.com/kapanet-dev/.github) · [agent-kit](https://github.com/kapanet-dev/agent-kit)

## 이용 전에 { #_8 }

전사·변환 오류가 있을 수 있으며, 2차 공식 정답이나 법률 검증을 제공한다고 주장하지 않습니다.
[자료와 이용 안내](resources.md)에서 원문 확인, 재이용 조건과 보안 신고 경로를 확인하세요.

[GitHub 계정 둘러보기](https://github.com/kapanet-dev)
