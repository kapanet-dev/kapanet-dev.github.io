<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# update-sync 계약 v2 검증기

`marketplace_v2.py` 한 파일이 업데이트 동기화 계약 v2의 **정본 검증기**다. 표준 라이브러리만 쓰고, 네트워크에 접속하지 않으며, 후보 파일을 실행하지 않는다. kapa_mcp는 이 파일을 `tools/vendor/marketplace_v2.py`에 **바이트 그대로** 복사하고 SHA-256을 테스트로 고정한다. 허브 PR을 먼저 병합하고, 병합된 main에서 이 파일의 해시를 다시 대조한 뒤 MCP PR을 병합한다.

지원 범위는 3핀 레이아웃 `kapa_exam-first-second-shared`(`kapa_exam`, `kapa_skills`, `kapa_knowledge`) 하나다. 예전 4핀(`kapa_edu_1/2`)과 v1 계약(`contract.py`, `v1.schema.json`, launcher·셸 bootstrap 역할)은 소비자가 없어 제거했다. `schema`가 2가 아니면 거부하며, v1으로 낮춰 해석하지 않는다. 이 검증기는 HF 데이터셋이나 runtime ACTIVE를 갱신하지 않는다.

## 호출 순서 (MCP 쪽)

| 단계 | 함수 | 입력의 출처 |
|---|---|---|
| 후보 확인 | `verify_assets(payload, assets_dir)` 또는 CLI | 보호된 staging artifact의 `payload.v2.json`과 그 파일들 |
| 결속 | `binding(payload, candidate, package_sha256, assets_dir)` | Actions API로 확인한 후보 identity(`repo tag commit artifact_id artifact_sha256` 포함), 동결 패키지 digest |
| U4 승인 소비 | `consume_trial(grant, protected_digest, bound, run, attempt, now, ledger)` | 보호 환경의 승인 digest, 신뢰한 현재 run/attempt, 시도보다 오래 남는 ledger |
| 시험 결과 | `verify_reports(payload, bound, reports, expected, stable)` | 행별 보고 원문 바이트, 보호 Actions에서 얻은 행별 digest, **보호된 현재 운영 기록(`stable.lock`) digest** — 첫 세트 전에만 `None` |
| 승격 기록 | `publication(result, sequence, withdrawn, stable_record)` | 운영 승인자가 정한 sequence·철회 목록, **보호된 현재 운영 기록 원문 바이트**(`stable.lock`이 가리키는 기록, SHA-256이 `verify_reports`의 `stable`과 같음) — 첫 세트 전에만 `None` |
| 운영 기동 | `serve(record, stable_digest, bound, row)` | 승격 기록 원문, 독립 보호된 `stable.lock` digest |

CLI: `python -I -B tools/update_sync/marketplace_v2.py <payload.v2.json> <assets_dir>` — 성공하면 종료 코드 0과 `{"ok":true,"payload_sha256":…,"rows":{행:digest},"verifier_sha256":…}`, 실패하면 종료 코드 1과 `{"ok":false,"reason":…}`을 출력한다. 워크플로의 staging CLI는 이 명령을 실제 산출물에 대해 실행해야 하며, 이 호출을 지우면 MCP 쪽 왕복 시험(`test_workflow_producer_roundtrip`)이 실패해야 한다.

## 검증 내용

- **payload**: 필드 집합 정확히 일치, release identity, 세 핀과 `knowledge_skills == vendor == pins.kapa_skills`, `baseline_sha256`은 `null` 또는 64자리 digest(형식만 여기서 검사하고, 값은 아래 보호 상태와 대조), 앱 wheel 이름, 파일별 크기·digest·`B-` 릴리스 URL, 고아 파일 금지.
- **행(P2-1)**: 지원 호스트는 Claude Code + Python 3.12 + `windows/x86_64`, `linux/x86_64`, `linux/aarch64`, `macos/arm64`다. 그 밖의 OS/arch/Python/클라이언트는 `unsupported host`다. 실제 지원 표시 여부는 별도로 그 행의 실호스트 U4 증거가 결정한다. Codex 스킬 전용 행은 MCP payload에 넣지 않는다(PR ④ 카탈로그 계약).
- **wheel(P2-1)**: 행마다 pip의 태그 출처인 `packaging.tags`(CPython 3.12의 `cpython_tags` + `compatible_tags`)와 같은 허용 태그 집합을 만든다(`accepted_tags`). 호스트 기준은 Windows `win_amd64`, Linux glibc 2.28(x86_64는 2.5, aarch64는 2.17까지, packaging이 내는 `manylinux2014/2010/1` 별칭과 `linux_<arch>` 포함, musl 제외), macOS 14.0 arm64다. pip처럼 파일명 압축 태그를 펼친 것 중 하나라도 집합에 있으면 통과한다. `.dist-info` 디렉터리 이름·버전도 파일명과 같아야 한다. `WHEEL`에는 `Wheel-Version` 헤더가 하나 있고 `1.<minor>` 형식이어야 한다(없음·2.x·형식 오류 거부). 집합은 `test_tag_set_matches_packaging.py`가 실제 packaging(또는 pip 내장본)과, 없으면 고정 golden 목록과 대조한다. 실제 wheel의 `WHEEL` 태그가 파일명과 같아야 하고(이름만 바꾼 Windows wheel 거부), `METADATA`의 이름·버전·`Requires-Python`이 맞아야 한다. 앱 wheel에서 시작해 행 환경으로 marker를 평가한 `Requires-Dist` 전이 closure가 행의 wheel 집합과 **정확히** 같아야 한다(누락·버전 불일치·불필요 wheel·같은 배포 두 판 거부). **의존성 문법은 고정된 부분집합만 허용한다(그 밖은 모두 거부).** 실제 kapa-mcp 0.2.1 Linux·Windows 의존성 전체를 덮는 범위다.
  - 버전: `N(.N)*`에 선택적 `aN|bN|rcN`, `.postN`, `.devN`. epoch(`!`)·local(`+`)·대문자 거부.
  - 지정자: `== != < <= > >=`, `==`/`!=` 뒤 `N(.N)*.*`. `~=`·`===`·URL 거부. `Requires-Python`의 버전은 `N.N` 또는 `N.N.N`(앞자리 0 없음)이다.
  - `Requires-Dist`: `이름[추가,…] 지정자 ; marker`. 한 wheel의 모든 줄을 marker 평가 **전에** 엄격히 구문 검사한다(비활성 marker 뒤의 잘못된 지정자도 거부).
  - marker: 왼쪽 변수·오른쪽 따옴표 값, `and`/`or`/괄호(깊이 8 이하). `python_version`(`N.N`)·`python_full_version`은 `== != < <= > >=`, `sys_platform`·`platform_system`·`platform_python_implementation`·`implementation_name`은 `==`/`!=`, `extra`는 `==`만 허용. `in`/`not in`·`~=`·`===`·그 밖의 변수는 거부.
  - `python_full_version`과 `Requires-Python`은 리터럴이 나누는 모든 패치 구간(경계 k-1, k, k+1)에서 평가하고, 결과가 갈리면 거부한다.
  - packaging 25와 26의 배타 비교(`<V`의 pre-release, `>V`의 post-release) 결과가 다른 경우는 pip 판에 따라 달라지므로 거부한다.
  - `test_parser_agrees_with_packaging.py`가 까다로운 문자열 묶음에 대해 검증기가 거부하거나, 모든 행·추가 이름·패치 0–40에서 `packaging`의 `Requirement`·`Marker.evaluate`·`SpecifierSet`과 일치함을 확인한다.
- **bundle**: 각 Git bundle의 머리에 prerequisite 없이 `refs/heads/snapshot` 하나가 해당 핀을 가리켜야 한다.
- **U4 승인(P2-2)**: 승인 바이트 digest, `audience=kapa-u4`, binding, run/attempt, 만료를 확인한 다음 ledger에 `u4-<run>-<attempt>`를 원자적으로(`O_CREAT|O_EXCL`, fsync) 기록한다. 시험 콜백보다 먼저 기록하고 되돌리지 않는다. 새 디렉터리·동시 실행·재실행·같은 attempt의 다른 승인은 `approval already used`, 다른 attempt는 `expired or wrong rehearsal`이다. `DirectoryLedger`는 한 runner 안의 내구 저장소다. 여러 job이나 runner에 걸친 단일 사용은 MCP 쪽이 같은 `claim(key, record) -> bool` 규약으로 원자적 원격 기록(예: 이미 있으면 실패하는 ref 생성)을 구현해 넘긴다. `claim`은 정확히 `True`를 돌려줄 때만 성공으로 본다.
- **보고(P2-3)**: 보고 필드 집합, binding, 행·호스트, 설치된 세 HEAD, 행별 파일 digest, baseline, `checks`(`install update verify interrupted_recovery`, 운영 세트가 있으면 `rollback` 필수), 필수 도구가 맞아야 한다. Claude 행의 `launch`에는 `.mcp.json` 선언 인수 `["-I","-B","${CLAUDE_PLUGIN_ROOT}/entry.py",…]`, 호스트가 실제로 치환한 관측 argv(리터럴 `${` 금지, Python과 `entry.py` 경로만 경로 정규화하고 플래그 등 나머지는 글자 그대로 비교), 절대 Python 경로, 플러그인 루트, 루트 안으로 해석된 `entry.py` 실제 경로와 digest, 프로젝트 cwd와 다른 실행 cwd, allowlist 환경 키(`PYTHONPATH`·`VIRTUAL_ENV`·`UV_*`·`PIP_*` 등 금지)가 있어야 한다. 프로젝트 안의 Python(`.venv`)은 거부한다. 모든 행의 `entry_sha256`은 같아야 한다. `contained_bootstrap: true` 같은 불리언만 있는 보고는 거부한다.
- **기준선(보안)**: 롤백 기준선은 후보가 정하지 않는다. MCP 쪽은 보호 저장소에서 읽은 현재 운영 기록 digest를 `stable`로 넘기고, 운영 세트가 아직 없을 때만 `None`을 넘긴다. `payload.baseline_sha256 == stable`이어야 하고(`protected baseline`), `stable`이 있으면 모든 행 보고에 `rollback`이 있어야 한다. 승격 기록에는 `baseline_sha256`이 들어가며, `publication`은 sequence 1이면 `stable_record=None`, sequence 2 이상이면 보호된 현재 운영 기록 바이트를 요구한다. 그 바이트는 이 모듈의 정규 인코딩(`encode`) 그대로이고 SHA-256이 결과의 `baseline_sha256`과 같으며 운영 기록 필드 집합을 갖춰야 한다(`promotion baseline`). 따라서 producer는 payload를 만들 때 같은 보호 digest를 `baseline_sha256`에 넣어야 한다.
- **sequence·철회(보안)**: 새 sequence는 보호 기록의 sequence보다 **엄격히 커야** 한다(같거나 낮으면 `sequence high-water`, 재사용 금지). 철회 목록은 보호 기록의 철회 목록을 모두 포함해야 한다(`withdrawal monotone`). 보호 기록보다 **낮은 릴리스 태그**를 다시 승격하는 롤백은 보호 기록의 sequence를 철회 목록에 넣어야 한다(`rollback withdrawal`). 롤백은 예전 기록으로 포인터를 되돌리는 것이 아니라 새 U4·보고·더 높은 sequence의 새 승격이다. 다만 kapa_mcp 파이프라인은 태그·Release가 불변이고 PyPI가 같은 버전을 받지 않아 이전 태그를 다시 승격할 수 없으므로, 실제 롤백은 이전 소스로 만든 **새 상위 버전**이다(kapa_mcp `docs/RELEASING.md` "롤백"). 그 경우 태그가 낮아지지 않아 `rollback withdrawal`은 발동하지 않으며, 되돌린 세트의 철회는 운영 승인자가 `withdrawn_sequences`에 직접 넣어야 한다(`stable_set.py handoff`는 기존 철회 목록만 이어 준다). 낮은 태그 검사는 방어용으로 남긴다. 검증기는 보호 기록 하나만 보므로 그보다 앞선 이력은 철회 목록의 단조 증가로만 이어진다. 클라이언트가 본 최고 sequence를 `serve`에서 대조하는 일은 이 모듈 범위 밖이다.
- **문법 입력**: 의존성 메타데이터 값은 출력 가능한 ASCII와 공백·탭만 허용한다. 접힌 헤더의 줄바꿈, `\r`, `\x0b`, `\x0c`, 유니코드 공백은 거부한다.
- **운영(P2-2)**: `serve`는 승격 기록의 필드 집합이 정확히 같고 `audience=kapa-production`이며 철회 목록이 자기 sequence보다 작은 정수뿐일 때만 통과한다. 정상 U4 승인을 넣어도 `setup_required`다. 환경 변수나 플래그로 바꿀 수 없다.

## 시험

허브 루트에서 `python -I -B -m unittest discover -s tests/update_sync`. `test_marketplace_v2.py`는 `gate()`마다 그 검사만 막는 결함을 넣어 원본은 거부하고, 그 검사만 지운 메모리 내 변이는 전체 흐름을 통과함을 확인한다. `test_rollback_aba_vectors.py`는 `fixtures/rollback_aba.v2.json`의 A→B→A→C 승격 사슬(A 첫 세트 → B → A를 더 높은 sequence로 다시 승격하며 B 철회 → C가 철회 유지)을 실제 함수로 끝까지 실행하고, 포인터만 되돌리기·첫 payload 재사용·이전 기준선·rollback 증거 누락·sequence 재사용/하강·철회 축소·롤백의 B 미철회·sequence/철회 형식 오류·이전 세트 U4 승인 재사용을 각각 정확한 gate 사유로 거부하는지, 그 gate만 지운 변이에서는 그 사유가 사라지는지 확인한다. 이 JSON은 합성 값만 담고 MCP 쪽 producer–gate 시험도 그대로 읽을 수 있다. P2 음성 시험 파일은 `test_wheel_platform_rejects_foreign_tag.py`, `test_u4_approval_single_use_across_dirs.py`, `test_bootstrap_requires_plugin_root_argv.py`다. 실제 호스트 기동 자체는 이 저장소에서 재현하지 않는다. 보호 U4 job의 보고 digest가 그 증거를 결속한다.

## 운영 세트 공지와 `stable.lock`

`stable_set.py`가 운영 세트 공지 페이지(`publication`의 `notes_url` = `https://kapanet-dev.github.io/updates/sets/<n>/`)와 `docs/updates/stable.lock`을 만든다. 표준 라이브러리만 쓴다.

- **현재 운영 기록 = Release 자산 바이트.** kapa_mcp `promote_candidate.py`의 `stable_record`는 보호 승인의 `stable_release_id`가 가리키는 게시·immutable Release에서 이름이 `promotion.v2.json`인 자산 하나를 찾아 그 **자산 ID로** 받고, SHA-256이 `stable_sha256`과 같을 때만 쓴다. `stable.lock`은 그 식별자만 가리킨다.
  `{"record":{"asset_id":…,"name":"promotion.v2.json","sha256":…},"release":{"release_id":…,"repo":…,"tag":…},"schema":1,"sequence":n}`(이 모듈의 `encode` 정규 바이트, 줄바꿈 없음). `record.sha256` = 다음 `STABLE_SHA256`·`APPROVED_HANDOFF.stable_sha256`·`verify_reports`/`serve`의 `stable`, `release.release_id` = 다음 `stable_release_id`. 기록은 **Release ID + 자산 ID**로 식별하며 태그 URL(`releases/download/<tag>/…`)은 쓰지 않는다. 같은 태그가 두 세트에 나타나도 서로 가리지 않게 하기 위해서다. `repo`·`tag`는 기록의 `binding.candidate`에서 가져오며 `repo`는 API 주소, `tag`는 Release 대조에 쓴다.
- **입력(릴리스 때 채움):** `docs/updates/sets/<n>/promotion.v2.json`(Release 자산 그대로)과 `set.json`(Release ID, 자산 ID, 공지일, 플러그인 태그·커밋, 시험한 클라이언트 판, 참고 사항). 그 밖의 값은 모두 기록에서 읽는다. 페이지·목록·`stable.lock`은 `templates/`로 생성하며 손으로 고치지 않는다.
- **검사(`check`, Pages CI):** 기록이 정규 바이트이고 `notes_url`·sequence가 페이지와 맞으며, 직전 세트의 기록 바이트를 `stable_record`로 넣은 `publication`이 같은 바이트를 다시 만드는지(기준선·high-water·철회 단조·롤백 철회) 확인한다. 첫 세트는 sequence 1이어야 한다. 생성물이 입력과 바이트 단위로 같아야 하고, `docs/updates` 아래 어디에도 `@@…@@`·`<NAME>`·TODO/TBD 자리표시가 없어야 하며, `stable.lock`의 digest가 가리키는 기록 바이트와 같아야 한다.
- **원격 검사(`verify-remote`, Pages CI):** 공지한 모든 세트의 Release를 **ID로** 익명 조회해 태그, `draft=false`, `immutable=true`, 업로드된 `promotion.v2.json` 하나의 자산 ID와 digest를 확인하고, 자산 ID로 익명 다운로드한 바이트가 허브 사본과 같은지 확인한다. 세트 사이에 Release ID·자산 ID가 겹치면 `check`가 거부한다. 게시 전 Release를 가리키는 PR은 통과하지 못한다. 세트가 없으면 네트워크를 쓰지 않는다.

릴리스 때 순서(kapa_mcp 게시가 끝나 Release가 immutable이 된 뒤):

```bash
mkdir -p "$W/stable"
ASSET_ID=$(gh api "repos/kapanet-dev/kapa_mcp/releases/$RELEASE_ID" --jq '.assets[]|select(.name=="promotion.v2.json" and .state=="uploaded")|.id')
gh api -H 'Accept: application/octet-stream' "repos/kapanet-dev/kapa_mcp/releases/assets/$ASSET_ID" > "$W/stable/promotion.v2.json"
python -I -B tools/update_sync/stable_set.py add --record "$W/stable/promotion.v2.json" --release-id "$RELEASE_ID" --asset-id "$ASSET_ID" \
  --date 2026-12-12 --plugin-tag plugin-v0.2.0 --plugin-commit "$SKILLS_REF" \
  --client 'Claude Code=2.1.341' --client 'Codex=0.175.0' --note '…'
python -I -B tools/update_sync/stable_set.py check && python -I -B tools/update_sync/stable_set.py verify-remote
python -I -B tools/update_sync/stable_set.py handoff   # 다음 승격의 sequence·withdrawn_sequences·stable_sha256·stable_release_id
```

PR을 병합해 Pages 배포가 끝나면 관리자가 그 병합 커밋에 `sync-<n>` 태그를 단다(`sync-*` ruleset). `check --tag sync-<n>`은 태그 이름이 현재 세트 번호와 같은지 확인한다. 태그는 기록용이며 이를 읽는 workflow는 없다. 새 세트는 이전 세트 디렉터리를 고치지 않고 다음 번호 디렉터리를 추가한다. 이전 세트 페이지의 상태(대체됨·철회됨)는 `render`가 다시 계산한다.

비공식 프로젝트이며 Q-Net(HRDK)·국토교통부·한국감정평가사협회와 무관하다. Unofficial; not affiliated with Q-Net (HRDK), MOLIT, or the Korea Association of Property Appraisers.
