<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# 공개 시장 데이터 탐색과 이용

설치 전에 데이터셋 카드와 파일 목록에서 출처, 수록 기간과 지역, 갱신일, 컬럼 정의, 제외 사항과 이용조건을 확인하고 필요한 파일과 판본을 기록하세요.

- [공시가격 3종과 개별지·개별주택 제공 현황](#official-prices)
- [시장 데이터](https://huggingface.co/datasets/kapanet-dev/kapa-market-data)
- [시장 통계](https://huggingface.co/datasets/kapanet-dev/kapa-market-stats)
- [한국부동산원 R-ONE 통계](https://huggingface.co/datasets/kapanet-dev/rone-stats)
- [KOSIS 월간 지수와 R-ONE 통계 조회](#indices)

개별 매매·임대차 거래는 전국 시군구를 대상으로 수집합니다. 공개 판본마다 거래 유형별로 수록된 지역과 기간이 다를 수 있습니다. 전국 집계와 지역별 수치를 구분하고 이용할 지역과 시기가 해당 판본에 있는지 확인하세요. 범위를 확인할 수 없다면 거래가 없다고 결론 내리지 마세요. 원자료 제공기관의 이용조건과 출처를 확인하세요.

데이터셋 탐색과 선택형 로컬 거래 조회 서버 `kapa-data`의 설치는 별개입니다. 서버는 별도 등록과 검증된 로컬 ACTIVE 스냅샷이 필요하며 외부 사용자에게 스냅샷 제공은 추후 예정입니다. [스킬](skills.md)의 설치 안내와 결과 해석을 확인하세요.

시험 자료는 [자료와 이용 안내](resources.md)에서 원문을 확인하세요. [1차](topic-stats/1.md)·[2차](topic-stats/2.md) 통계는 영역별 문항 수와 2차 소문항 수·배점을 집계한 과거 기술통계이며 공식 분류나 미래 출제 예측이 아닙니다. 통계 페이지의 집계 단위와 회차를 함께 읽으세요.

## KOSIS 월간 지수와 R-ONE 통계 조회 { #indices }

두 자료 모두 원천 기관의 API 키 없이 Hugging Face에서 조회할 수 있습니다. 인용할 때는 선택한 표와 항목, 기간, 판본을 기록하세요.

### KOSIS

[kosis-stats](https://huggingface.co/datasets/kapanet-dev/kosis-stats)에서 아래 config를 선택하고 `train` split을 여세요. 같은 항목·분류의 `yyyymm`별 `index_value`를 비교하세요.

| 전국 월간 지수(2020년 = 100) | config | 수록 월 | 행 수 |
| --- | --- | --- | ---: |
| 생산자물가지수 | `producer_price_index` | 202610–202611 | 1,050 |
| 건설공사비지수 | `construction_cost_index` | 202609–202610 | 48 |

두 지수의 공통 월은 2026년 10월뿐입니다. 서로 다른 지수를 이어서 9월부터 11월까지의 변동률을 계산하지 마세요. `indices.parquet`는 두 표를 담은 기존 직접 파일 조회용 호환본입니다. 두 config의 결과에 합산하면 1,098행이 중복됩니다.

### 한국부동산원 R-ONE

[고정 안내 카드](https://huggingface.co/datasets/kapanet-dev/rone-stats/blob/c92b865b541b855453e59cf05ac1980e598282fb/README.md)에서 표를 고르고 [데이터 판본](https://huggingface.co/datasets/kapanet-dev/rone-stats/tree/ee1f1c74a6985186dca7e5311c01915b18cbd539)의 `metadata/tables.json`에서 대상 지역·주기·기간을 확인하세요. 233표, 5,567,525행은 전체 수록량입니다.

주간 아파트 매매(`sale`)와 전세(`jeonse`)는 2025년 51주부터 2026년 50주까지 52주간 **전국 집계와 서울만** 수록합니다. 전국 값을 다른 지역 값으로 쓰거나 주간 지수를 월간 지가변동률과 연결하지 마세요.

## 공시가격 { #official-prices }

**2025년과 2026년 각 1월 1일 기준** 전국 17개 시도의 원천 건수와 공시가격 산술평균을 제공합니다. 자료별로 연도당 17행씩 총 **34행**입니다. 아래 표의 숫자는 각 연도에 집계한 필지 수와 주택 수입니다.

| 자료 | 평균 가격 단위 | 2025년 | 2026년 |
| --- | --- | ---: | ---: |
| [표준지공시지가](https://huggingface.co/datasets/kapanet-dev/kapa-official-prices-standard-land) | 원/㎡ | 600,000필지 | 600,000필지 |
| [표준주택가격](https://huggingface.co/datasets/kapanet-dev/kapa-official-prices-standard-house) | 원/호 | 250,000호 | 250,000호 |
| [공동주택가격](https://huggingface.co/datasets/kapanet-dev/kapa-official-prices-apartment) | 원/호 | 15,580,435호 | 15,851,336호 |

공개된 세 자료에는 시군구별 통계, 주소와 개별 물건 가격이 없습니다. 예를 들어 부산광역시의 공동주택 평균은 확인할 수 있지만 해운대구나 특정 아파트의 공시가격은 조회할 수 없습니다.

### 공개 준비 중인 자료

- **개별공시지가(개별지) 준비 중** · [청주 기준월·공시일과 행 수 확인 #124](https://github.com/kapanet-dev/kapa_runtime/issues/124) · [칠곡 필지 식별키 중복과 가격 단위 확인 #125](https://github.com/kapanet-dev/kapa_runtime/issues/125)
- **개별주택가격 준비 중** · [청주 동일 행 246건의 주택 식별 기준 확인 #123](https://github.com/kapanet-dev/kapa_runtime/issues/123)

## 거래 자료를 확인하는 순서

1. [판본 목록](https://huggingface.co/datasets/kapanet-dev/kapa-market-data/commits/main)에서 분석할 커밋을 선택합니다.
2. 같은 커밋의 `manifests/release.json`에서 지역코드·계약월·거래유형을 대조합니다. 예를 들어 부산 중구는 `26110`을 찾습니다. 수록 여부가 확인되지 않은 지역은 거래 0건으로 처리하지 않습니다.
3. 기본 선택 자료에서 매매와 전월세를 분리하고 해제·정정 여부를 확인합니다. 과거 관측 파일을 모두 합산하면 같은 거래가 여러 번 집계될 수 있습니다.
4. 인용할 때 데이터셋 이름과 커밋, 조회일, 적용한 필터를 남깁니다. [상세 사용 가이드](https://github.com/kapanet-dev/kapa_runtime/blob/main/docs/MARKET-DATA-GUIDE.md)에서 판본별 차이를 확인하세요.

## 이전 설치를 사용하는 경우

기존 작업공간이 이전 저장소 주소를 가리킨다면 결과물을 보존한 뒤 [MCP 설치 안내](https://github.com/kapanet-dev/kapa_mcp#readme)에 따라 새 전용 경로에 설치하세요. [연결 문제 해결](https://github.com/kapanet-dev/kapa_mcp/wiki)도 참고할 수 있습니다.
