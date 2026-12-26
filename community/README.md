# KAPANET-DEV 회원과 댓글 운영

전용 Supabase 프로젝트와 독립된 Cloudflare Pages 정적 사이트를 사용한다. GitHub Pages는 공개 글과 댓글 프레임만 제공한다. COMMENT_ORIGIN 미설정 시 댓글 요청 자체가 없다. 신청·승인과 댓글 숨김은 Supabase Dashboard에서 관리한다. 가입 취소·차단·해제는 [관리자 도구](admin/README.md)를 사용한다.

## 최초 설정

1. 전용 Supabase 프로젝트에서 Email만 사용한다. Allow new users to sign up과 익명 로그인, 전화, 소셜 인증을 끈다. 기존 회원이 있는 프로젝트에 설치하지 않는다. auth.users 삽입 시 승인 신청을 요구하는 트리거가 설치된다.
2. SQL Editor에서 supabase/migrations의 미적용 파일을 번호순으로 실행한다. 기존 승인 신청과 회원이 일치하지 않으면 003 적용이 중단된다. 개발용 프로젝트에서만 supabase/tests/members.sql과 supabase/tests/membership.sql을 실행한다. 운영 전 RLS와 로그인 제한을 실제 REST로 재확인한다.
3. Cloudflare Pages에서 독립적인 정적 사이트를 예약한다. widget 폴더만 배포한다. 해당 호스트를 Turnstile 위젯에 등록한다. Supabase Edge Function secrets에 WIDGET_ORIGIN(끝 슬래시 없는 https://이름.pages.dev)과 TURNSTILE_SECRET을 지정한다. apply는 비회원용이며 서버에서 Turnstile 토큰과 호스트·action을 확인한다. community 폴더에서 supabase functions deploy apply --no-verify-jwt --project-ref PROJECT_REF 로 배포한다. 기본 제공 SUPABASE_SERVICE_ROLE_KEY를 지원하는 프로젝트 설정을 확인한다. 키를 클라이언트나 로그에 넣지 않는다.
4. Auth Site URL은 위젯 주소로 지정한다. 외부 회원용 SMTP와 발신자 인증, 전송량 제한을 설정한다. Magic link 또는 OTP와 Confirm signup 템플릿에는 {{ .Token }} 코드를 표시한다. 초대 메일에도 {{ .Token }}을 포함하고 첫 로그인에서 초대 코드를 확인한다. 확인 전에는 일반 로그인 코드 요청이 거절된다. 다음 로그인부터 이메일 OTP를 사용한다. 인증 토큰을 광고가 있는 허브에 전달하지 않는다.
5. 배포 사본의 widget/config.json에 url(https://프로젝트ID.supabase.co), publishableKey(sb_publishable_ 접두사), turnstileSiteKey 세 공개값만 설정한다. privacy.html을 실제 처리 지역, 연락처, 파기·탈퇴 절차와 보관 기간에 맞춰 교체한다. 실제 적용 전 신청을 받지 않는다. 위젯은 댓글 내용과 이메일을 분석 서비스에 보내지 않는다.
6. 별도 브라우저로 신청 → 승인 전 로그인 거부 → 승인 → OTP 로그인 → 글 등록 → 타인 삭제 거부 → 숨김 → 정지를 검증한다. 통과 후 허브 Actions 변수 COMMENT_ORIGIN에 위젯 주소를 지정하고 Pages workflow_dispatch를 실행한다. 해제는 변수 제거 후 재배포한다. 장애 시 위젯도 별도로 내리고 쓰기 권한을 잠근다.
7. 공개 페이지 주소가 바뀔 때 tools/comment-aliases.json에 새 경로를 키, 최초 경로를 값으로 등록한다. 두 경로는 슬래시로 시작하고 끝나는 sitemap URL pathname이다. 페이지 ID는 해당 경로의 SHA-256이다.

## 운영자 작업

- Table Editor → applications에서 pending 신청자의 이메일과 닉네임을 확인한다. 거절은 rejected로 변경한다. 승인은 approved로 변경한 다음 승인된 신청 ID로 운영자 전용 발송 도구를 한 번 실행한다. 도구는 Supabase Admin generate_link(type=invite)가 발급한 코드를 Gmail SMTP로 해당 신청 이메일에만 전송한다. 기본 Invite user는 초대 코드가 없는 이전 템플릿이 발송될 수 있어 사용을 보류한다. 두 단계가 모두 필요하다. 초대 오류 시 기존 계정 생성 여부를 먼저 확인한다. 다른 이메일은 트리거가 차단한다. 승인 취소 시 신청 상태만 바꿔서는 기존 계정이 정지되지 않는다.
- 신청 UUID 기준으로 cancel은 계정과 댓글까지 영구 삭제한다. block은 기존 로그인에서도 작성·삭제를 차단하며 unblock은 이전 상태를 복원한다. 차단 해제와 가입 승인은 별개다. 댓글 숨김은 comments.hidden으로 처리한다.
- 댓글은 공개, 신청 내역은 관리자 전용이다. 공개 글에 개인정보를 적지 않도록 안내한다. 세션은 위젯 메모리에서만 유지한다. 페이지를 다시 열면 재인증한다. 회원 DB는 GitHub·HF 동기화 대상에서 제외한다.
공개 전 운영 점검 항목은 담당자와 비공개 연락처, 처리위탁·국외 이전 내역과 근거, 백업·로그 보존 기간, 가입 연령, 동의 기록, 30일 만료 처리와 탈퇴 시 신청 기록 삭제, 시행일이다. 검증을 마친 뒤 이용자 안내에 실제 조건을 반영한다. 회원 위젯에는 광고를 삽입하지 않는다. 회원 동의와 광고 동의를 분리하고 유럽경제지역·영국·스위스 맞춤 광고의 Google 인증 CMP 설정은 별도로 확인한다.
