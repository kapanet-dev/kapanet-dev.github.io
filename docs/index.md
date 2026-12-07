<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# kapanet-dev 열린 학습

**함께 만드는 열린 학습 도구와 자료.**

KAPA는 한국 감정평가사 시험의 공개 학습 자료와 관련 도구를 연결합니다.
이곳은 `kapanet-dev`의 프로젝트 안내 허브입니다. 기출문제, 실무기준·관계법령 스킬,
로컬 조회 도구와 공개 시장 데이터의 입구를 한곳에서 찾을 수 있습니다.

## 어디서 시작할까요?

- **기출문제를 찾는다면** — 아래 1차·2차 저장소에서 자료와 출처를 확인하세요. 두 학습 사이트는 **준비 중**입니다.
- **실무기준·관계법령을 읽는다면** — [KAPA Skills 사이트](https://kapanet-dev.github.io/kapa_skills/)에서 시작하세요.
- **로컬 도구를 연결한다면** — [KAPA MCP 설치 안내](https://kapanet-dev.github.io/kapa_mcp/)를 확인하세요. 공개 서버가 아니라 로컬 전용 도구입니다.
- **공개 시장 데이터를 찾는다면** — [Hugging Face 데이터셋](https://huggingface.co/datasets/pacappkor/kapa-market-data)의 설명과 이용조건을 확인하세요.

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
| [.github](https://github.com/kapanet-dev/.github) | 공통 설정과 재사용 워크플로를 관리합니다. | [에이전트 도구 가이드](https://github.com/kapanet-dev/.github/tree/main/agent-tools) |

## 공개 시장 데이터

- [pacappkor/kapa-market-data](https://huggingface.co/datasets/pacappkor/kapa-market-data) — 출처: 국토교통부·공공데이터포털.
- [pacappkor/kapa-market-stats](https://huggingface.co/datasets/pacappkor/kapa-market-stats) — 출처: 국토교통부·공공데이터포털.
- [pacappkor/rone-stats](https://huggingface.co/datasets/pacappkor/rone-stats) — 출처: 한국부동산원 R-ONE.

공개 코드의 라이선스가 원자료의 이용조건을 대체하지 않습니다.

시장자료 MCP `kapa-data`의 외부 사용자 제공은 **추후 예정**입니다.
MCP 설치 안내의 현재 설치 대상이라고 해석하지 마세요.

## 이용 전에

이 프로젝트는 Q-Net 공식 서비스가 아닙니다. 전사·변환 오류가 있을 수 있으며,
2차 공식 정답이나 법률 검증을 제공한다고 주장하지 않습니다.
[자료와 이용 안내](resources.md)에서 원문 확인, 재이용 조건과 보안 신고 경로를 확인하세요.

[GitHub 계정 둘러보기](https://github.com/kapanet-dev)
