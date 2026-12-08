<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# kapanet-dev 열린 학습

> **비공식 프로젝트입니다.** 한국산업인력공단(Q-Net), 국토교통부, 한국감정평가사협회와 무관하며, 이들 기관의 승인·후원을 받지 않았습니다. 공식 정답·법령 해석·감정평가 결과를 보증하지 않으니 중요한 판단은 원문과 공식 자료로 확인하세요.
>
> *Unofficial project — not affiliated with or endorsed by HRDK (Q-Net), the Ministry of Land, Infrastructure and Transport (MOLIT), or the Korea Association of Property Appraisers.*

**함께 만드는 열린 학습 도구와 자료.**

KAPA는 한국 감정평가사 시험의 공개 학습 자료와 관련 도구를 연결합니다.
이곳은 `kapanet-dev`의 프로젝트 안내 허브입니다. 기출문제, 실무기준·관계법령 스킬,
로컬 조회 도구와 공개 시장 데이터의 입구를 한곳에서 찾을 수 있습니다.

## 어디서 시작할까요?

- **수험생** — [1차 기출·최종 정답](https://github.com/kapanet-dev/kapa_edu_1)에서 과목과 회차를 고르세요. 현행 기준으로 바뀐 문항은 원본과 구분해 [1차 개정판 대장](https://github.com/kapanet-dev/kapa_edu_1/tree/main/revised)에서 확인하세요. [2차 기출](https://github.com/kapanet-dev/kapa_edu_2)에는 문제만 있고 정답·해설은 없습니다.
- **출제 주제 통계** — 과거 기출의 [1차](topic-stats/1.md)·[2차](topic-stats/2.md) 주제별 출제 비중을 확인하세요. 검토된 비공식 분류이며 미래 출제 예측이 아닙니다.
- **실무자** — [실무자 안내](https://kapanet-dev.github.io/kapa_skills/docs/PRACTITIONER/)에서 업무를 고른 뒤, [거래사례](https://github.com/kapanet-dev/kapa_runtime/blob/main/docs/COMPARABLES.md) 선정이나 [시점수정](https://github.com/kapanet-dev/kapa_runtime/blob/main/docs/TIME-ADJUSTMENT.md)에 필요한 자료를 확인하세요. 기출·법령 자료를 로컬 도구에 연결하려면 kapa_mcp의 [한국어 설치 안내](https://github.com/kapanet-dev/kapa_mcp#설치와-실행)를 따르세요.
- **에이전트 설정** — 새 컴퓨터에서는 [agent-kit](https://github.com/kapanet-dev/agent-kit)에서 운영체제별 준비 절차와 공통 스킬을 확인하세요. 추가 도구는 [도구 목록에서 비교](https://github.com/kapanet-dev/agent-kit/tree/main/tools)하고, 감정평가 자료는 [kapa_mcp](https://github.com/kapanet-dev/kapa_mcp#설치와-실행)로 연결하세요.

## 프로젝트 둘러보기

소개는 각 저장소의 README를 바탕으로 정리했습니다. 세부 범위와 최신 상태는 링크한 원문을 기준으로 확인하세요.

| 프로젝트 | 무엇을 담고 있나요? | 안내 사이트 |
| --- | --- | --- |
| [kapa_edu_1](https://github.com/kapanet-dev/kapa_edu_1) | Q-Net에 공개된 감정평가사 제1차 시험 기출문제와 최종 정답을 과목별·회차별·문항별 LaTeX 조각 파일로 정리합니다. | 준비 중 |
| [kapa_edu_2](https://github.com/kapanet-dev/kapa_edu_2) | Q-Net에 공개된 감정평가사 제2차 시험 기출문제를 과목별·회차별·문제별 LaTeX 조각 파일로 정리합니다. 정답·해설은 없습니다. | 준비 중 |
| [kapa_skills](https://github.com/kapanet-dev/kapa_skills) | 감정평가 업무용 에이전트 스킬 저장소입니다. 실무기준과 관계법령 컬렉션을 제공합니다. | [읽기 안내](https://kapanet-dev.github.io/kapa_skills/) |
| [kapa_mcp](https://github.com/kapanet-dev/kapa_mcp) | 저장된 문항·지식·원문 조회와 격리된 조판을 연결하는 로컬 전용 MCP 어댑터입니다. | [설치 안내](https://kapanet-dev.github.io/kapa_mcp/) |
| [kapa_runtime](https://github.com/kapanet-dev/kapa_runtime) | 공공데이터 수집·정규화·데이터 릴리스·업무 상태 런타임입니다. 코드는 공개하며 운영 데이터와 자격증명은 저장소 밖에 둡니다. | 저장소 README 참고 |
| [kapa_knowledge](https://github.com/kapanet-dev/kapa_knowledge) | 감정평가 관련 지식 자료와 출처를 정리합니다. | 저장소 README 참고 |
| [.github](https://github.com/kapanet-dev/.github) | 공통 설정과 재사용 워크플로를 관리합니다. | 저장소 README 참고 |
| [agent-kit](https://github.com/kapanet-dev/agent-kit) | 새 컴퓨터 설정 키트와 공통 에이전트 스킬을 제공합니다. | [도구 비교](https://github.com/kapanet-dev/agent-kit/tree/main/tools) |

## 공개 시장 데이터

- [kapanet-dev/kapa-market-data](https://huggingface.co/datasets/kapanet-dev/kapa-market-data) — 출처: 국토교통부·공공데이터포털.
- [kapanet-dev/kapa-market-stats](https://huggingface.co/datasets/kapanet-dev/kapa-market-stats) — 출처: 국토교통부·공공데이터포털.
- [kapanet-dev/rone-stats](https://huggingface.co/datasets/kapanet-dev/rone-stats) — 출처: 한국부동산원 R-ONE.

공개 코드의 라이선스가 원자료의 이용조건을 대체하지 않습니다.

시장자료 MCP `kapa-data`의 외부 사용자 제공은 **추후 예정**입니다.
MCP 설치 안내의 현재 설치 대상이라고 해석하지 마세요.

## 이용 전에

전사·변환 오류가 있을 수 있으며, 2차 공식 정답이나 법률 검증을 제공한다고 주장하지 않습니다.
[자료와 이용 안내](resources.md)에서 원문 확인, 재이용 조건과 보안 신고 경로를 확인하세요.

[GitHub 계정 둘러보기](https://github.com/kapanet-dev)

**English:** Start with the exam repositories for past papers, the practitioner guide for appraisal work, or agent-kit to set up a new machine. KAPA MCP connects appraisal materials locally.
