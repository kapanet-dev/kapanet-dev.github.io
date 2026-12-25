## 업무에 맞는 시장 자료 선택

[시장 데이터 이용 안내](../../market-data.md)에서 지역과 계약월을 먼저 확인하세요. 수집 대상은 전국 시군구이며, 실제 조회 범위는 판본마다 다릅니다. 전국 집계와 개별 지역의 수치는 구분해야 합니다.

| 목적 | 자료 | 확인할 내용 |
| --- | --- | --- |
| 공시가격 확인 | [공시가격 3종](../../market-data.md#official-prices) | 기준일과 시도별 집계 범위, 표준지와 주택의 가격 단위 |
| 비교사례 찾기 | [개별 거래](https://huggingface.co/datasets/kapanet-dev/kapa-market-data) | 국토교통부 아파트 매매·전월세 신고 건별 금액, 면적, 계약월과 해제·정정 여부 |
| 거래 동향 파악 | [시장 통계](https://huggingface.co/datasets/kapanet-dev/kapa-market-stats) | 선택한 실거래 판본에서 집계한 지역별 월간 거래량과 가격 분포 |
| 시점별 변화 확인 | [한국부동산원 R-ONE](https://huggingface.co/datasets/kapanet-dev/rone-stats) | 주간 아파트 매매·전세 지수와 월간 토지 지가변동률의 대상·기준시점·단위 |

주간 아파트 가격지수는 토지 지가변동률을 대신할 수 없습니다. 최신 월은 잠정치일 수 있으며, 집계값만으로 개별 물건의 가격을 판단할 수 없습니다.

[선택형 거래 조회 서버](https://github.com/kapanet-dev/kapa_runtime#로컬-데이터-조회-mcp)는 [기본 검색 서버](https://kapanet-dev.github.io/kapa_mcp/)와 별도로 등록합니다. 검증된 ACTIVE 스냅샷의 수록 범위를 먼저 확인하세요. 미수집·조회 불가와 조회 결과 0건은 다릅니다.

비교사례를 채택하거나 제외한 이유와 함께 제공기관, 표 이름, 단위, 수집일, 판본, 지역·기간, 확인하지 못한 사항을 기록하세요. [실무자 안내](../../practitioners.md)에서 다른 업무 자료를 찾을 수 있습니다.
