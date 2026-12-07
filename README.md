<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# kapanet-dev 열린 학습 허브

[![visitors](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/kapanet-dev/kapanet-dev.github.io/traffic/.traffic/badge-views.json)](https://github.com/kapanet-dev/kapanet-dev.github.io)
[![clones](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/kapanet-dev/kapanet-dev.github.io/traffic/.traffic/badge-clones.json)](https://github.com/kapanet-dev/kapanet-dev.github.io)

감정평가사 시험 공개 학습 자료와 도구를 소개하는 `kapanet-dev` 개인 계정의 프로젝트 허브입니다.
MkDocs Material로 정적 사이트를 생성합니다. 사이트 주소는 <https://kapanet-dev.github.io/>입니다.

- **수험생** — [1차 기출·최종 정답](https://github.com/kapanet-dev/kapa_edu_1)에서 과목과 회차를 고르세요. 현행 기준으로 바뀐 문항은 원본과 구분해 [1차 개정판 대장](https://github.com/kapanet-dev/kapa_edu_1/tree/main/revised)에서 확인하세요. [2차 기출](https://github.com/kapanet-dev/kapa_edu_2)에는 문제만 있고 정답·해설은 없습니다.
- **실무자** — [실무자 안내](https://kapanet-dev.github.io/kapa_skills/docs/PRACTITIONER/)에서 업무를 고른 뒤, [거래사례](https://github.com/kapanet-dev/kapa_runtime/blob/main/docs/COMPARABLES.md) 선정이나 [시점수정](https://github.com/kapanet-dev/kapa_runtime/blob/main/docs/TIME-ADJUSTMENT.md)에 필요한 자료를 확인하세요. 기출·법령 자료를 로컬 도구에 연결하려면 kapa_mcp의 [한국어 설치 안내](https://github.com/kapanet-dev/kapa_mcp#설치와-실행)를 따르세요.
- **에이전트 설정** — 새 컴퓨터에서는 [agent-kit](https://github.com/kapanet-dev/agent-kit)에서 운영체제별 준비 절차와 공통 스킬을 확인하세요. 추가 도구는 [도구 목록에서 비교](https://github.com/kapanet-dev/agent-kit/tree/main/tools)하고, 감정평가 자료는 [kapa_mcp](https://github.com/kapanet-dev/kapa_mcp#설치와-실행)로 연결하세요.

## 내용

- [시작하기](docs/index.md): 대상별 시작 경로, 프로젝트 목록, 공개 시장 데이터
- [자료와 이용 안내](docs/resources.md): 출처·안전 경계·재이용 조건
- [보안 정책](SECURITY.md) · [이용 조건](NOTICE.md) · [AGPL-3.0-only](LICENSE)

1차·2차 학습 사이트는 **준비 중**으로 표시합니다. 소개 변경 시 해당 저장소 README를 확인하고,
원문에 없는 기능·공식 정답·법률 검증을 주장하지 마세요.
공통 면책은 `overrides/main.html`에서 모든 페이지(404 포함)에 적용합니다.

## 로컬 빌드

Python 3.12와 uv를 준비한 뒤 저장소 루트에서 실행하세요. 전역 Python에 설치하지 않습니다.

```sh
uv venv --python 3.12 .venv
```

Windows PowerShell:

```powershell
uv pip install --python .venv/Scripts/python.exe -r requirements-docs.txt
.venv/Scripts/python.exe -m mkdocs build --strict
.venv/Scripts/python.exe -m mkdocs serve
```

Linux/macOS:

```sh
uv pip install --python .venv/bin/python -r requirements-docs.txt
.venv/bin/python -m mkdocs build --strict
.venv/bin/python -m mkdocs serve
```

`site/`는 생성물이며 커밋하지 않습니다. 빌드에 필요한 패키지와 버전은
`requirements-docs.txt`에서 확인하세요. 전이 의존성 전체를 고정한 lockfile은 아닙니다.

## 검증과 배포 정의

`.github/workflows/pages.yml`은 PR마다 `mkdocs build --strict`를 실행합니다.
PR에서는 배포용 artifact를 업로드하거나 배포하지 않습니다. main push 또는 main의 수동 실행만
배포 대상입니다. `pages: write`와 `id-token: write`는 deploy job에만 있습니다.
모든 Actions와 중앙 traffic workflow 호출은 검토된 전체 SHA로 고정합니다.

향후 공개 전 별도 확인 사항:

1. 독립 검토와 엄격 빌드를 통과한 변경만 main에 통합합니다.
2. 관리자가 저장소를 준비하고 Pages의 Source를 GitHub Actions로 설정합니다.
3. GitHub Pages 환경의 배포 브랜치 제한을 main으로 설정합니다.
4. 비공개 취약점 신고를 활성화하고 `.github/CODEOWNERS` 소유자 접근 권한을 확인합니다.
5. 중앙 트래픽 집계에 필요한 `TRAFFIC_TOKEN` secret을 관리자가 설정합니다. 매일 실행되는 caller가 기본 브랜치와 동기화된 traffic 브랜치에 집계합니다. secret 값은 파일에 넣지 않습니다.
6. 실제 배포·외부 링크·배지 동작은 공개 후 따로 확인합니다. 로컬 빌드는 이를 보증하지 않습니다.

이 허브는 비공식 자료입니다. 법적 정확성·공식 정답을 보증하지 않습니다.
