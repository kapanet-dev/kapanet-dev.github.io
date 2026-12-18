<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# 스킬

스킬은 업무에 따라 자료를 찾고 검토하는 순서를 정리한 지침입니다.
[스킬 목록](https://kapanet-dev.github.io/kapa_skills/)에서 주제를 고르거나 [실무자 안내](https://kapanet-dev.github.io/kapa_skills/docs/PRACTITIONER/)에서 업무 순서대로 읽으세요.

로컬 MCP를 연결한 에이전트에게 다음처럼 요청해 보세요.

- **수험생** — “1차 감정평가관계법규 기출에서 토지보상법 문항을 찾아 회차와 문항 번호를 알려 줘. 관련 조문과 대조할 부분도 표시해 줘.” 출제 당시 조문과 현행 조문은 구분해 확인하세요. 2차 공식 정답이나 해설은 제공하지 않습니다.
- **실무자** — “거래사례를 선정할 때 확인할 항목을 실무기준에서 찾아 근거 조항과 함께 정리해 줘.” 실제 거래 조회는 별도 설정이 필요합니다. 사례의 적합성과 최종 평가액은 담당자가 검토해야 합니다.

기본 MCP는 로컬에 저장된 자료를 조회합니다. 누락된 자료나 최신 개정 여부는 공식 원문에서 확인하세요.

## 도구 연결

- **AI 클라이언트에서 기출·법령 자료 쓰기** — 설치와 문제 해결은 [kapa_mcp 설치 안내](https://kapanet-dev.github.io/kapa_mcp/) 한 곳을 따르세요. Claude Code와 Codex는 [설치 및 연결](https://kapanet-dev.github.io/kapa_mcp/install/)에서 각각 별도 절차로 등록하고, [연결 확인·제거·문제 해결](https://kapanet-dev.github.io/kapa_mcp/maintenance/)에서 점검합니다.
- **개발자·에이전트 준비** — 새 컴퓨터의 운영체제별 준비 절차와 공통 스킬은 [agent-kit](https://github.com/kapanet-dev/agent-kit), 추가 도구 비교는 [도구 목록](https://github.com/kapanet-dev/agent-kit/tree/main/tools)에서 확인하세요.

## 기본 설치와 선택 거래 조회

- **기본은 로컬 `kapa` 하나입니다.** 기출문제·지식·법령 원문 조회는 [kapa_mcp](https://kapanet-dev.github.io/kapa_mcp/)의 `kapa` 서버만 등록하면 됩니다.
- **`kapa-data`(아파트 거래 조회)는 선택이며 별도입니다.** `kapa`와 함께 설치되거나 활성화되지 않습니다. 쓰려면 [kapa_runtime의 안내](https://github.com/kapanet-dev/kapa_runtime#로컬-데이터-조회-mcp)에 따라 로컬 stdio 서버로 따로 등록해야 하며, 검증된 로컬 ACTIVE 스냅샷이 필요합니다. 외부 사용자에게 스냅샷을 제공하는 일은 **추후 예정**입니다. 수집 대상은 전국이며 서울부터 수집을 시작했습니다. 예를 들어 부산 해운대구를 조회할 때는 먼저 `get_data_coverage`로 해당 시군구와 계약월이 현재 로컬 스냅샷에 있는지 확인하세요. 범위 밖의 지역은 거래가 없다고 판단할 수 없습니다.
- **`kapa-data`가 없어도 `kapa`는 그대로 동작합니다.** 두 서버는 서로 호출하지 않고 자격증명을 공유하지 않으며, 거래 조회 결과가 근거 묶음(evidence bundle)에 자동으로 들어가지도 않습니다.
- **결과 읽는 법:** `no_data`는 검증된 스냅샷에서 조건에 맞는 거래가 0건이라는 뜻입니다. ACTIVE 스냅샷이 없거나(`no_active_release`) 손상·미검증(`active_snapshot_unverified` 오류)이면 0건이 아니라 조회 불가입니다. 둘을 같은 것으로 읽지 마세요.
- 모든 서버는 **내 컴퓨터의 로컬 연결**만 지원합니다. 공개 endpoint·터널, 공개 저장소 HEAD나 네트워크로의 대체 조회는 없습니다.
