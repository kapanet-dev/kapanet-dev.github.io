<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# 수험생 안내

[기출문제 전체 목록](https://github.com/kapanet-dev/kapa_exam#readme)에서 회차별 자료를 찾을 수 있습니다.

## 1차 객관식

[과목별 기출과 최종 정답](https://github.com/kapanet-dev/kapa_exam/tree/main/first)에서 회차를 고르세요.
현행 기준으로 수정한 문제는 [개정판 대장](https://github.com/kapanet-dev/kapa_exam/tree/main/first/revised)에서 원문과 비교하세요.

[1차 출제 주제 통계](topic-stats/1.md)에서 영역별 문항 수를 확인할 수 있습니다.

### 모의고사 조판용 난이도 { #first-difficulty }

[Hugging Face 1차 문항 난이도](https://huggingface.co/datasets/kapanet-dev/kapa-exam-1st-difficulty/tree/0bbcdd991d2d12c1a12e0adfa9fe271977903710)는 제19~37회 영어 제외 5과목을 다룹니다.
이 판본의 3,480문항 중 **932문항**이 조판 후보입니다. 미검토 2,548문항에도 난이도가 있으므로 점수만 보고 고르지 마세요.

1. `eligible = 1`인 문항만 고르세요. 개정 대장에서 승인한 문항(`review_state = accepted`) 중 `status`가 원문 유지(`valid`), 정답 변경(`answer-changed`), 개정(`revised`)인 경우입니다.
2. 난이도 1~4로 문제 구성을 조절하세요. 난이도는 실제 정답률을 뜻하지 않으며 문항당 배점 2.5점과 공식 정답에 영향을 주지 않습니다. 2차 통계에도 합산하지 않습니다.
3. 문항별 판단 기준일(`as_of`) 이후의 법령과 판례 변경을 확인하세요. 개정 문항은 개정 TeX를 사용하세요.

MCP에서 문서를 읽을 수 있어도 난이도별 조판 후보를 조회하는 전용 기능은 없습니다. 위 데이터셋에서 직접 필터링하세요.

## 2차 논술형

[회차별 기출문제](https://github.com/kapanet-dev/kapa_exam/tree/main/second)에는 정답과 해설이 없습니다.
[2차 출제 주제 통계](topic-stats/2.md)에서 소문항 수와 배점을 함께 살펴보세요.

두 통계는 과거 문제를 비공식적으로 분류한 자료입니다. 시험 일정과 공고는 [큐넷 감정평가사](https://www.q-net.or.kr/site/value)에서 확인하세요.

## 시험 법령 확인

[법령명으로 찾기](skills/references/index.md)에서 관련 조문을 찾고, [국가법령정보센터](https://www.law.go.kr/)의 연혁에서 해당 회차의 출제 기준일에 시행된 조문을 확인하세요.
