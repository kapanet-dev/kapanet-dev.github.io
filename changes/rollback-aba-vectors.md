<!-- SPDX-License-Identifier: AGPL-3.0-only -->
- 업데이트 동기화 v2 검증기에 A→B→A 롤백 시험 벡터(`tools/update_sync/fixtures/rollback_aba.v2.json`)를 추가했습니다. 롤백은 A를 더 높은 sequence로 다시 승격하고 B를 철회하는 것이며, 예전 기록으로 포인터만 되돌리기·첫 payload 재사용·이전 기준선·이전 세트 U4 승인 재사용은 거부됨을 확인합니다. sequence high-water는 아직 검증기에서 강제하지 않으므로 기대 실패 벡터로 기록했습니다.
