<!-- SPDX-License-Identifier: AGPL-3.0-only -->
- 업데이트 동기화 v2 검증기에 A→B→A 롤백 시험 벡터(`tools/update_sync/fixtures/rollback_aba.v2.json`)를 추가했습니다. 롤백은 A를 더 높은 sequence로 다시 승격하고 B를 철회하는 것이며, 예전 기록으로 포인터만 되돌리기·첫 payload 재사용·이전 기준선·이전 세트 U4 승인 재사용은 거부됨을 확인합니다.
- 승격 기록 `publication`은 이제 보호 digest 대신 **보호된 현재 운영 기록 바이트**(`stable_record`)를 받아 sequence high-water(엄격 증가, 재사용 금지), 철회 목록의 단조 증가, 이전 릴리스로 되돌리는 롤백의 현재 운영 세트 철회를 강제합니다(`sequence high-water`, `withdrawal monotone`, `rollback withdrawal`). `serve`는 자기 sequence 이상을 철회한 기록을 거부합니다. kapa_mcp는 새 검증기 해시와 함께 `publication` 호출을 바꿔야 합니다.
