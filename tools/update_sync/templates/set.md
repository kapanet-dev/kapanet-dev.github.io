<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 생성 파일입니다. 고치려면 set.json을 바꾼 뒤 `python -I -B tools/update_sync/stable_set.py render`를 실행하세요. 틀: tools/update_sync/templates/set.md -->
# 운영 세트 @@SEQUENCE@@ · kapa-mcp @@MCP_TAG@@

> **비공식 프로젝트입니다.** 한국산업인력공단(Q-Net), 국토교통부, 한국감정평가사협회와 무관하며, 이들 기관의 승인·후원을 받지 않았습니다. 공식 정답·법령 해석·감정평가 결과를 보증하지 않으니 중요한 판단은 원문과 공식 자료로 확인하세요.
>
> <em lang="en">Unofficial project — not affiliated with or endorsed by HRDK (Q-Net), the Ministry of Land, Infrastructure and Transport (MOLIT), or the Korea Association of Property Appraisers.</em>

**상태: @@STATUS@@** · 공지일 @@DATE@@

운영 세트는 시험을 통과해 승격된 MCP 릴리스 하나와 플러그인 판 하나의 조합입니다. 아래 값은 승격 기록(`promotion.v2.json`)에서 그대로 가져왔습니다.

| 항목 | 값 |
|---|---|
| MCP 릴리스 | [@@MCP_REPO@@ @@MCP_TAG@@](https://github.com/@@MCP_REPO@@/releases/tag/@@MCP_TAG@@) · 커밋 `@@MCP_COMMIT@@` · Release ID `@@RELEASE_ID@@` |
| 플러그인 | [@@PLUGIN_REPO@@ @@PLUGIN_TAG@@](https://github.com/@@PLUGIN_REPO@@/releases/tag/@@PLUGIN_TAG@@) · 커밋 `@@PLUGIN_COMMIT@@` |
| 승격 기록 | [허브 사본](promotion.v2.json) · [Release 자산 API](@@RECORD_URL@@)(자산 ID `@@ASSET_ID@@`, `Accept: application/octet-stream`으로 받음) · SHA-256 `@@RECORD_SHA256@@` |
| 시험한 payload | SHA-256 `@@PAYLOAD_SHA256@@` |
| 시험한 패키지 | SHA-256 `@@PACKAGE_SHA256@@` |
| 직전 운영 기록 | @@BASELINE@@ |
| 이 세트가 철회한 세트 | @@WITHDRAWN@@ |

## 시험 범위

실제 호스트 시험(U4)을 통과한 행만 이 세트의 지원 범위입니다. 목록에 없는 운영체제·아키텍처는 지원하지 않습니다.

@@ROWS@@

시험한 클라이언트: @@CLIENTS@@

## 이 세트의 참고 사항

@@NOTES@@

## 설치·갱신·되돌리기

- 설치·갱신·문제 해결은 [kapa_mcp 설치 안내](https://kapanet.dev/kapa_mcp/) 한 곳만 따르세요. 플러그인을 고정판으로 설치할 때는 위 플러그인 태그와 커밋을 쓰고, 절차는 [kapa_skills README](https://github.com/kapanet-dev/kapa_skills#readme)를 따르세요.
- 되돌리기는 예전 공지로 돌아가는 것이 아닙니다. 이전 판을 다시 시험해 **더 높은 번호의 새 세트**로 승격하고, 문제가 된 세트는 새 세트의 기록에서 철회합니다. 철회된 세트로 설치하거나 되돌리지 마세요.
- 세트 목록과 상태는 [업데이트 공지](../../index.md)에서 확인하세요.

## 기록 확인

- Release 자산의 SHA-256은 위 승격 기록 값과 같아야 합니다. 현재 운영 세트라면 허브 [`stable.lock`](../../stable.lock)의 `record.sha256`도 같은 값입니다.
- 이 값이 맞아도 법적 정확성이나 공식 정답을 보증하지 않습니다. 확인하는 것은 공지된 바이트가 시험한 바이트와 같다는 사실뿐입니다.
