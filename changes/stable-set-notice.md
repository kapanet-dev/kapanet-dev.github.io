<!-- SPDX-License-Identifier: AGPL-3.0-only -->
- 운영 세트 공지(`/updates/`, 세트별 `/updates/sets/<n>/`)와 `stable.lock`을 추가했습니다. `stable.lock`은 승격 Release의 `promotion.v2.json` 자산(Release ID·SHA-256)만 가리키며, 페이지와 lock은 `tools/update_sync/stable_set.py`가 기록 바이트와 `set.json`에서 생성합니다. Pages CI는 자리표시가 남았거나, lock digest가 기록과 다르거나, 기록이 직전 세트 위의 `publication` 결과와 다르거나, Release가 게시·immutable 상태가 아니면 실패합니다.
