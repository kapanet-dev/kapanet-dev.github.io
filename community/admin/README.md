# 회원 관리 도구

관리자 PC에서만 Python 3.9 이상으로 사용한다. 배포 대상에서 제외한다.
대상 프로젝트에 member_hub_private.manage_membership(uuid, text) 함수가 설치되어 있어야 한다.
SUPABASE_PROJECT_REF 환경변수에 프로젝트 참조값(영문 소문자와 숫자 20자)을 지정한다.
applications.id를 사용한다. 아래 UUID는 예시다.

    python -I -B community/admin/manage_membership.py block 12345678-1234-4567-8123-123456789abc

cancel(승인 취소), block(차단), unblock(차단 해제)을 지원한다.
기본 미리보기는 로컬에서 대상만 표시하며 DB 상태를 조회하지 않는다.
대상과 작업을 확인한 뒤 실행할 때만 관리자용 Supabase Management API 토큰을
SUPABASE_ACCESS_TOKEN 환경변수에 안전하게 주입하고 미리보기에 표시된
--confirm 인수 전체를 같은 명령 끝에 추가한다. 토큰을 명령행이나 파일에 적지 않는다.
사용 후 환경변수에서 제거한다.

[관리 API SQL 경로](https://supabase.com/docs/reference/api/v1-run-a-query)는 베타다.
종료 코드 0은 미리보기 또는 HTTP 성공, 2는 입력 오류, 1은 요청 실패 또는 결과 미확정이다.
응답 본문은 출력하거나 판독하지 않는다. 실제 상태는 Dashboard에서 확인하고
통신 오류가 발생하면 재시도 전에 반드시 처리 여부를 확인한다.

저장소 루트에서 모의 테스트만 실행하려면 다음을 사용한다.

    python -I -B -m unittest discover -s community/admin -p test_manage_membership.py -v
