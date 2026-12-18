<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# KAPANET-DEV 열린 학습

## 어디서 시작할까요? { #_1 }

<nav class="kapa-start kapa-hubs" aria-label="홈 빠른 탐색" markdown="1">

- [시험 안내<br><em>기출문제와 출제 통계</em>](exams.md)
- [시장 데이터<br><em>실거래 자료와 지표</em>](market-data.md)
- [법령·실무기준<br><em>조문과 평가 절차</em>](standards.md)
- [스킬<br><em>업무별 지침과 도구</em>](skills.md)

</nav>

- **수험생**은 [시험 안내](exams.md)에서 기출문제와 출제 빈도를 확인하세요.
- **실무자**는 [실무자 안내](https://kapanet-dev.github.io/kapa_skills/docs/PRACTITIONER/)에서 평가 절차를 찾고 [시장 자료](market-data.md)를 대조하세요.
- **두 분야 모두** 에이전트가 [스킬](skills.md)로 검토 순서를 잡고 [MCP](https://kapanet-dev.github.io/kapa_mcp/)로 기출과 법령 원문을 찾을 수 있습니다.

> **비공식 프로젝트입니다.** 한국산업인력공단(Q-Net), 국토교통부, 한국감정평가사협회와 무관하며, 이들 기관의 승인·후원을 받지 않았습니다. 공식 정답·법령 해석·감정평가 결과를 보증하지 않으니 중요한 판단은 원문과 공식 자료로 확인하세요.
>
> *Unofficial project — not affiliated with or endorsed by HRDK (Q-Net), the Ministry of Land, Infrastructure and Transport (MOLIT), or the Korea Association of Property Appraisers.*

## 공지와 업데이트 { #_3 }

[업데이트 공지](updates/index.md) · [릴리스](https://github.com/kapanet-dev/kapa_mcp/releases) · [조회 도구 변경 이력](https://github.com/kapanet-dev/kapa_mcp/blob/main/CHANGELOG.md) · [스킬 변경 이력](https://github.com/kapanet-dev/kapa_skills/blob/main/CHANGELOG.md)

<span id="resources"></span>

## 프로젝트 둘러보기 { #_4 }

### 시험 안내 { #exam-links }

[기출문제](https://github.com/kapanet-dev/kapa_exam#readme) · [1차 정답](https://github.com/kapanet-dev/kapa_exam/tree/main/first) · [개정판](https://github.com/kapanet-dev/kapa_exam/tree/main/first/revised) · [2차 문제](https://github.com/kapanet-dev/kapa_exam/tree/main/second) · [1차 통계](topic-stats/1.md) · [2차 통계](topic-stats/2.md)

### 시장 데이터 { #_7 }

[시장 데이터 이용 안내](market-data.md) · [거래 자료](https://huggingface.co/datasets/kapanet-dev/kapa-market-data) · [시장 통계](https://huggingface.co/datasets/kapanet-dev/kapa-market-stats) · [부동산원 통계](https://huggingface.co/datasets/kapanet-dev/rone-stats)

### 법령·실무기준 { #law-links }

[판례 읽기](https://github.com/kapanet-dev/kapa_knowledge/blob/main/docs/START.md) · [거래사례](https://github.com/kapanet-dev/kapa_runtime/blob/main/docs/COMPARABLES.md) · [시점수정](https://github.com/kapanet-dev/kapa_runtime/blob/main/docs/TIME-ADJUSTMENT.md)

### 스킬 { #skill-links }

[스킬 목록](https://kapanet-dev.github.io/kapa_skills/) · [도구 비교](https://github.com/kapanet-dev/agent-kit/tree/main/tools)

**기본 설치와 선택 거래 조회**{ #_2 }

[로컬 조회 도구](https://kapanet-dev.github.io/kapa_mcp/) · [설치](https://kapanet-dev.github.io/kapa_mcp/install/) · [문제 해결](https://kapanet-dev.github.io/kapa_mcp/maintenance/) · [선택 거래 조회](https://github.com/kapanet-dev/kapa_runtime#로컬-데이터-조회-mcp)

### 위키 모음 { #_5 }

자주 묻는 질문과 사용 사례는 각 위키에서 확인하세요. 설치 절차와 버전은 각 저장소의 문서를 기준으로 합니다.

[기출문제](https://github.com/kapanet-dev/kapa_exam/wiki) · [시험·실무 자료 검색](https://github.com/kapanet-dev/kapa_mcp/wiki) · [법령·실무기준](https://github.com/kapanet-dev/kapa_skills/wiki) · [판례·해석](https://github.com/kapanet-dev/kapa_knowledge/wiki) · [시장 데이터](https://github.com/kapanet-dev/kapa_runtime/wiki)

[학습 허브](https://github.com/kapanet-dev/kapanet-dev.github.io/wiki) · [에이전트 환경 설정](https://github.com/kapanet-dev/agent-kit/wiki) · [공통 운영](https://github.com/kapanet-dev/.github/wiki) · [계정 안내](https://github.com/kapanet-dev/kapanet-dev/wiki)

### 저장소와 문서 { #_6 }

[현행 구조와 저장소별 구현·제안 기능](https://github.com/kapanet-dev/.github/blob/main/docs/architecture.md)

[kapa_exam](https://github.com/kapanet-dev/kapa_exam) · [kapa_skills](https://github.com/kapanet-dev/kapa_skills) · [kapa_mcp](https://github.com/kapanet-dev/kapa_mcp) · [kapa_runtime](https://github.com/kapanet-dev/kapa_runtime) · [kapa_knowledge](https://github.com/kapanet-dev/kapa_knowledge) · [.github](https://github.com/kapanet-dev/.github) · [agent-kit](https://github.com/kapanet-dev/agent-kit)

## 이용 전에 { #_8 }

전사·변환 오류가 있을 수 있으며, 2차 공식 정답이나 법률 검증을 제공한다고 주장하지 않습니다.
[자료와 이용 안내](resources.md)에서 원문 확인, 재이용 조건과 보안 신고 경로를 확인하세요.

[GitHub 계정 둘러보기](https://github.com/kapanet-dev)
