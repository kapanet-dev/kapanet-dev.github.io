<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# 2차 세부 통계 연결

공통 manifest의 sha256에 second_topics.csv와 second_items.csv를 함께 등록한다. 두 파일 모두 첫 줄은 SPDX, 둘째 줄은 헤더다. 두 파일 중 하나라도 누락되면 빌드가 실패한다.

세부 표에서 누락된 주제·회차 행은 0, 명시적인 빈칸은 —로 표시한다. 대문항은 19–37회, 소문항과 확인 배점은 법규를 포함해 25–37회다. 실무 33회는 확인 90점과 미배분 10점을 구분한다. 소문항 링크는 같은 대문항의 TeX 원문을 연다.

교체 후 python -m unittest tests.test_topic_stats 를 실행한다. 회차별 totals.csv와 세부 합계, 25회 이후 주제별 문항 수와 확인 배점을 대조한다. 모바일에서는 표를 좌우로 이동하고 키보드에서는 Tab으로 표와 회차 요약에 접근해 방향키와 Enter로 각각 조작한다.

second_items.csv의 마지막 열 detail은 선택 쟁점이다. 앞뒤 공백을 제거한 뒤 비어 있거나 minor와 같으면 생략하고 나머지는 주제 아래에 표시한다.
1차·2차 모든 통계표의 회차 제목은 GitHub의 해당 과목·회차 원문 폴더로 연결됩니다.
