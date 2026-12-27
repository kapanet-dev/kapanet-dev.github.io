<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 생성 파일입니다. 고치려면 set.json을 바꾼 뒤 `python -I -B tools/update_sync/stable_set.py render`를 실행하세요. 틀: tools/update_sync/templates/set.md -->
# 운영 세트 1 · kapa-mcp v0.3.2

> **비공식 프로젝트입니다.** 한국산업인력공단(Q-Net), 국토교통부, 한국감정평가사협회와 무관하며, 이들 기관의 승인·후원을 받지 않았습니다. 공식 정답·법령 해석·감정평가 결과를 보증하지 않으니 중요한 판단은 원문과 공식 자료로 확인하세요.
>
> <em lang="en">Unofficial project — not affiliated with or endorsed by HRDK (Q-Net), the Ministry of Land, Infrastructure and Transport (MOLIT), or the Korea Association of Property Appraisers.</em>

**상태: 현재 운영 세트** · 공지일 2026-12-11

운영 세트는 시험을 통과해 승격된 MCP 릴리스 하나와 플러그인 판 하나의 조합입니다. 아래 값은 승격 기록(`promotion.v2.json`)에서 그대로 가져왔습니다.

| 항목 | 값 |
|---|---|
| MCP 릴리스 | [kapanet-dev/kapa_mcp v0.3.2](https://github.com/kapanet-dev/kapa_mcp/releases/tag/v0.3.2) · 커밋 `19f2724cb9f788826067f2dc16a97d79c613b449` · Release ID `477726935` |
| 플러그인 | [kapanet-dev/kapa_skills plugin-v0.2.2](https://github.com/kapanet-dev/kapa_skills/releases/tag/plugin-v0.2.2) · 커밋 `6499fea3fdcd3e287f7a75494b15a8ea43a6e1f3` |
| 승격 기록 | [허브 사본](promotion.v2.json) · [Release 자산 API](https://api.github.com/repos/kapanet-dev/kapa_mcp/releases/assets/863955184)(자산 ID `863955184`, `Accept: application/octet-stream`으로 받음) · SHA-256 `8d02fdbf1fba10d2db20157f2641775ed4277d888550f3a78b154e436fa7c0b9` |
| 시험한 payload | SHA-256 `7dca77b2bd74c7619e61b0217df7c2199cdf71affa6df135a51303d038456f90` |
| 시험한 패키지 | SHA-256 `e5065e4c9bb983d271ecffc9aa1609be72c96c84eb192242d642805d2051d28d` |
| 직전 운영 기록 | 없음(첫 운영 세트) |
| 이 세트가 철회한 세트 | 없음 |

## 시험 범위

실제 호스트 시험(U4)을 통과한 행만 이 세트의 지원 범위입니다. 목록에 없는 운영체제·아키텍처는 지원하지 않습니다.

- `linux-x86-64`
- `windows-x86-64`

시험한 클라이언트: Claude Code 2.1.341, Codex 0.175.0

## 이 세트의 참고 사항

- 플러그인 MCP는 이 세트에서 아직 자료 준비 안내(setup_required)만 반환합니다.

## 설치·갱신·되돌리기

- 설치·갱신·문제 해결은 [kapa_mcp 설치 안내](https://kapanet.dev/kapa_mcp/) 한 곳만 따르세요. 플러그인을 고정판으로 설치할 때는 위 플러그인 태그와 커밋을 쓰고, 절차는 [kapa_skills README](https://github.com/kapanet-dev/kapa_skills#readme)를 따르세요.
- 되돌리기는 예전 공지로 돌아가는 것이 아닙니다. 이전 판을 다시 시험해 **더 높은 번호의 새 세트**로 승격하고, 문제가 된 세트는 새 세트의 기록에서 철회합니다. 철회된 세트로 설치하거나 되돌리지 마세요.
- 세트 목록과 상태는 [업데이트 공지](../../index.md)에서 확인하세요.

## 기록 확인

- Release 자산의 SHA-256은 위 승격 기록 값과 같아야 합니다. 현재 운영 세트라면 허브 [`stable.lock`](../../stable.lock)의 `record.sha256`도 같은 값입니다.
- 이 값이 맞아도 법적 정확성이나 공식 정답을 보증하지 않습니다. 확인하는 것은 공지된 바이트가 시험한 바이트와 같다는 사실뿐입니다.
