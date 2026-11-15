<!-- SPDX-License-Identifier: GPL-3.0-only -->
# KAPA 열린 학습 허브

[![visitors](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/pacappkor/pacappkor.github.io/traffic/.traffic/badge-views.json)](https://github.com/pacappkor/pacappkor.github.io)
[![clones](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/pacappkor/pacappkor.github.io/traffic/.traffic/badge-clones.json)](https://github.com/pacappkor/pacappkor.github.io)

감정평가사 시험 공개 학습 자료와 도구를 소개하는 `pacappkor` 조직 허브의 **로컬 초안**입니다.
MkDocs Material로 정적 사이트를 생성합니다. 예정 주소는 <https://pacappkor.github.io/>입니다.
원격 저장소 생성·업로드·배포는 이 초안 작업에 포함되지 않습니다.
배지와 이 저장소를 가리키는 링크는 공개 저장소 준비 및 첫 집계 전에는 동작하지 않을 수 있습니다.

## 내용

- [시작하기](docs/index.md): 다섯 공개 저장소, MCP·Skills 사이트, 공개 시장 데이터셋
- [자료와 이용 안내](docs/resources.md): 출처·안전 경계·재이용 조건
- [보안 정책](SECURITY.md) · [이용 조건](NOTICE.md) · [GPL-3.0-only](LICENSE)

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

`site/`는 생성물이며 커밋하지 않습니다. 문서 의존성은 MCP 사이트와 같은
`mkdocs==1.6.1`, `mkdocs-material==9.7.0`입니다. 전이 의존성 전체를 고정한 lockfile은 아닙니다.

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
