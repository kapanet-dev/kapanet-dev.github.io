<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# kapa-ref/1: 논리 ID와 판본

`parse()`는 인용 문자열을 읽어 `schema`, `id`, `source`, `revision`, `no_emit`를 반환한다. `source`의 기본값은 `edu`, `law`, `hf` 같은 출처 이름공간이며 저장소 경로가 아니다. `emit()`은 논리 ID 또는 고정 HF 인용 문자열만 출력한다. 객체 전체를 보존하려면 JSON으로 저장한다. 객체의 필드와 해시 형식은 [JSON Schema](kapa-ref-1.schema.json), 문자열의 허용·거부 예는 [골든 벡터](vectors/)가 기준이다. 식별자 구문 통과는 출처 확인이나 법적 검증이 아니다.

| 종류 | 읽기·쓰기 규칙 |
|---|---|
| 문항 | `edu/1/civil_law/1/01`처럼 회차(1–3자리)와 두 자리 **파일 번호**를 그대로 쓴다. `1`, `01`, `001`을 서로 바꾸지 않는다. 0회차와 공통 지시문 `00.tex`는 문항이 아니다. 저장소가 바뀌어도 `edu/`는 유지한다. |
| 물음 | 2차 문항에 `#q1` 또는 `#q1.2`를 붙인다. 번호는 양의 정수이며 선행 0을 허용하지 않는다. `parse('appraisal_practice/19/01#q1', exam_context='edu/2')`는 전체 ID로 확장한다. 그룹은 부모 조회용이지 배점 분모의 잎이 아니다. 이 단계는 구문만 판독하며, Q2b 승인 전에는 분할 노드 조회를 제공하지 않는다. |
| 법령 | `law/011023`, `law/011023@155005.20150604#a4-2`. 날짜는 실제 달력 날짜여야 한다. §5에 따라 날짜 없는 구 `@순번`, 항 `#a4-p1`, 별표 `#annex2`는 읽고 원문을 보존하지만 새로 출력하지 않는다. `apps@2100000229230#100-1`은 종전대로 출력한다. |
| 지식·스킬 | `case/<법원>/<사건번호>`, `interp/<agency>/<안건번호>`, `issue/<slug>`, `skill/<name>`. `faq/molit/lawgo/<숫자>`는 정식 해석이 아니며 `identity-hold/molit/<공문번호>`는 동일성 미확정이다. |
| HF | `hf/datasets/<owner>/<repo>@<40자리 hex>`는 **인용 문자열**이다. 객체 안에서는 `id`와 `revision.hf_commit`으로 분리한다. 데이터 commit을 카드 commit 또는 시험 Git commit으로 대신하지 않는다. |

`resolve_law(id, table)`에는 skills 판본 파일 모양의 `{"lsId":"011023","versions":[{"lsiSeq":"155005","efYd":"20141204"},{"lsiSeq":"155005","efYd":"20150604"}]}`를 넘긴다. `law/011023@155005`에는 `effective date required`와 두 후보 날짜를 반환한다. `law/011023@155005.20150604`에는 `resolved`와 `2015-06-04`를 반환한다. 없는 순번·시행일은 `not found`다. 시행일을 첫 행으로 추측하지 않는다.

`revision`은 고정하지 않은 경우 `{}`다. Git의 `commit`, `path`, `git_blob_oid`와 `git_object_format`(`sha1`/`sha256`), 원파일의 `bytes_sha256`은 서로 다른 값이다. Git 객체 헤더까지 해시한 OID를 파일 바이트 해시로 쓰지 않는다. `edition`(`original`/`revised`)과 개정 대장의 `ledger_sha256`도 따로 보관한다. HF의 `config`와 `file_path`는 데이터 commit 안의 위치를 나타낸다.

## 소비자 전환 순서

1. **구 입력 수용:** 원래 식별자와 경고를 보존한다. 구 locator를 임의로 문항 전체나 법령 본문에 대응시키지 않는다.
2. **병행 출력:** 신규 출력이 허용된 참조만 새 필드에 추가한다. 기존 HF 기본 config 바이트는 유지한다.
3. **왕복 및 재생:** 저장 경로와 별칭 충돌을 확인하고, 고정한 예전 판본에서 참조·바이트·상태를 재현한다.
4. **소비자 전환:** 검증된 소비자부터 새 필드를 읽게 하되 구 입력 재생 능력을 유지한다. **옛 증거 묶음·판정·HF revision은 소급해서 고치지 않는다.** 이 단계에서는 소비자를 변경하지 않는다.

허브 루트에서 `python -I -B -m unittest discover -s tests/kapa_ref`로 검증한다.

비공식 프로젝트이며 Q-Net(HRDK)·국토교통부·한국감정평가사협회와 무관하다. Unofficial; not affiliated with Q-Net (HRDK), MOLIT, or the Korea Association of Property Appraisers.

### 정규화와 호환성 표본

HF 인용의 대문자 16진수는 읽되 `revision.hf_commit`과 인용 출력은 소문자로 통일한다. 법령 순번·조·가지 번호는 선행 0 없는 양수다. 지식 경로에서 `.`·`..`는 이름이 아니다.

`canonicalize_law(id, version_table)`는 판본표가 시행일 하나를 증명하면 조문 위치를 유지한 날짜 포함 ID를 반환한다. 예를 들어 `law/011023@155005`에 두 시행일이 있으면 `effective date required`와 후보 목록을, 일치 행이 없으면 같은 상태와 빈 목록을 반환한다. 원래의 날짜 없는 ID는 유일 판본이어도 `emit()`할 수 없다.

[실자료 표본](vectors/real.json)은 출처별 64개씩이다. `at`는 출처 파일과 행 번호다. MCP 소스에는 완성된 문항 ID 리터럴이 없어서 `readers.py`의 생산식 위치와 실제 시험 경로(`input`)를 함께 기록했다. skills 연혁 예시도 설명 행과 판본표를 결합했다. 한 줄짜리 물음 인벤토리에서는 행 번호와 로컬 ID를 함께 조회한다. 일반 테스트는 형제 저장소 없이 동결 표본만 읽는다. 동일한 형제 체크아웃에서 허브 루트의 `python -I -B tools/kapa_ref/extract_samples.py`로 표본을 재생성한다.

**알려진 비준수 자료:** `kapa_knowledge/runs/pilot/held-items-research.json:88–89,131–132`의 `interp/molit/토지정책과-308@20150114` 등 네 `@날짜` 표기는 파일럿의 동일성 조사 후보다. 카탈로그·`docs/SCHEMA.md`의 해석 ID 형식이 아니므로 거부한다. 날짜를 떼어 다른 해석에 자동 연결하지 않는다.
