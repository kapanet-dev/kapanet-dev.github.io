<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# KAPANET-DEV 허브

> **비공식 프로젝트입니다.** 한국산업인력공단(Q-Net), 국토교통부, 한국감정평가사협회와 무관하며, 이들 기관의 승인·후원을 받지 않았습니다. 공식 정답·법령 해석·감정평가 결과를 보증하지 않으니 중요한 판단은 원문과 공식 자료로 확인하세요.
>
> *Unofficial project — not affiliated with or endorsed by HRDK (Q-Net), the Ministry of Land, Infrastructure and Transport (MOLIT), or the Korea Association of Property Appraisers.*

[![visitors](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/kapanet-dev/kapanet-dev.github.io/traffic/.traffic/badge-views.json)](https://github.com/kapanet-dev/kapanet-dev.github.io)
[![clones](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/kapanet-dev/kapanet-dev.github.io/traffic/.traffic/badge-clones.json)](https://github.com/kapanet-dev/kapanet-dev.github.io)

감정평가사 시험·실무 자료와 도구를 소개하는 `kapanet-dev` 개인 계정의 프로젝트 허브입니다. KAPANET-DEV 운영자가 관리합니다.
Zensical로 정적 사이트를 생성합니다. 사이트 주소는 <https://kapanet-dev.github.io/>입니다.

[수험생 안내](docs/exams.md)와 [실무자 안내](docs/practitioners.md)는 홈 카드와 상단 탭, 모바일 메뉴에서 한 번에 엽니다. 시장 데이터, 법령·실무기준, 스킬도 각 화면에서 바로 열 수 있습니다. 자세한 내용은 [시작하기](docs/index.md)에서 역할별 안내와 공지를 확인하세요. 이 저장소의 README는 허브를 로컬에서 만들고 검증하는 방법을 설명합니다.

## 내용

- [시작하기](docs/index.md): 대상별 시작 경로, 프로젝트 목록, 공개 시장 데이터
- [자료와 이용 안내](docs/resources.md): 출처·안전 경계·재이용 조건
- [보안 정책](SECURITY.md) · [이용 조건](NOTICE.md) · [AGPL-3.0-only](LICENSE)

[수험생 안내](docs/exams.md)에서 1차·2차 기출 자료와 출제 주제 통계로 연결합니다. 소개 변경 시 해당 저장소 README를 확인하고,
원문에 없는 기능·공식 정답·법률 검증을 주장하지 마세요.
공통 면책은 `overrides/main.html`에서 모든 페이지(404 포함)에 적용합니다.

## 로컬 빌드

### 도구 준비

Windows PowerShell (설치했다면 새 터미널을 여세요):

```powershell
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { winget install --exact --id Git.Git --source winget --accept-package-agreements --accept-source-agreements }
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { winget install --exact --id astral-sh.uv --source winget --accept-package-agreements --accept-source-agreements }
```

macOS (Homebrew가 없으면 [공식 설치 안내](https://brew.sh/)를 먼저 따르세요):

```bash
brew install git uv
```

Ubuntu·Debian (sudo가 물으면 로그인 암호 입력):

```bash
sudo apt-get update && sudo apt-get install -y git curl
if ! command -v uv >/dev/null; then (set -e; d=$(mktemp -d); curl -fsSL https://astral.sh/uv/install.sh -o "$d/install.sh"; sh "$d/install.sh"); fi
export PATH="$HOME/.local/bin:$PATH"
```

### 전용 복제본 열기

아래부터 같은 터미널을 사용하세요. 이미 복제했다면 기존 파일을 그대로 사용합니다. 다른 저장소이면 중단하세요.

Windows PowerShell:

```powershell
$repo = Join-Path $env:USERPROFILE 'KAPA-local/kapanet-dev.github.io'
$url = 'https://github.com/kapanet-dev/kapanet-dev.github.io.git'
if (-not (Test-Path -LiteralPath $repo)) { git clone --depth 1 $url $repo }
if ((git -C $repo remote get-url origin) -ne $url) { throw 'Unexpected checkout' }
Set-Location -LiteralPath $repo
```

macOS·Linux (bash/zsh):

```bash
repo="$HOME/KAPA-local/kapanet-dev.github.io"
url='https://github.com/kapanet-dev/kapanet-dev.github.io.git'
mkdir -p "$HOME/KAPA-local" && { test -d "$repo" || git clone --depth 1 "$url" "$repo"; } && test "$(git -C "$repo" remote get-url origin)" = "$url" && cd "$repo"
```

### Zensical 로컬 미리보기

스킬 목록과 가이드, 상세 문서는 동일한 stable 판본에서 생성합니다. 인접한 `../kapa_skills` Git 저장소에 해당 커밋이 있어야 합니다. 다른 위치는 `SKILLS_REPO` 환경 변수로 지정하세요. 체크아웃된 작업 파일은 사용하지 않습니다.

저장소 루트에서 아래 명령을 실행하세요. 처음에는 uv로 Python 3.12 전용 환경과 의존성을 준비합니다. 이후에는 마지막 명령만 다시 실행하면 됩니다.

`--preview`는 임시 폴더에서 통계 원고를 생성하고 Zensical만 엄격 모드로 빌드합니다. 검색·링크·통계 검사가 통과하면 http://127.0.0.1:8000/ 을 여세요. Ctrl+C로 종료하면 임시 결과가 정리됩니다. 원고 수정 후에는 종료하고 다시 실행하세요. 배포 전 전체 검사는 [Zensical 비교 빌드](#zensical-비교-빌드)를 따르세요.

Windows PowerShell:

```powershell
if (-not (Test-Path .venv/Scripts/python.exe)) { uv venv --python 3.12 .venv }
uv pip install --python .venv/Scripts/python.exe -r requirements-parity.txt
if ($LASTEXITCODE -ne 0) { throw "Install failed" }
./.venv/Scripts/python.exe -m tools.zensical_parity --preview
```

macOS·Linux (bash/zsh):

```bash
test -x .venv/bin/python || uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements-parity.txt
.venv/bin/python -m tools.zensical_parity --preview
```

### 사용 중지

도구를 닫고 아래를 실행하면 이 안내 전용 복제본이 `.saved`로 이동합니다. 원고·생성물은 보존합니다. 백업 이름이 이미 있으면 덮어쓰지 않습니다. 완전히 제거하려면 보존할 변경이 없는지 확인한 뒤 파일 관리자에서 이 `.saved` 폴더만 휴지통으로 옮기세요. 공유 도구는 제거하지 않습니다.

Windows PowerShell:

```powershell
Set-Location $env:USERPROFILE
$repo = Join-Path $env:USERPROFILE 'KAPA-local/kapanet-dev.github.io'
if ((Test-Path -LiteralPath $repo) -and -not (Test-Path -LiteralPath "$repo.saved")) { Move-Item -LiteralPath $repo -Destination "$repo.saved" }
```

macOS·Linux (bash/zsh):

```bash
cd "$HOME" && repo="$HOME/KAPA-local/kapanet-dev.github.io"
if [ -d "$repo" ] && [ ! -e "$repo.saved" ]; then mv "$repo" "$repo.saved"; fi
```

`site/`는 생성물이며 커밋하지 않습니다. 빌드에 필요한 패키지와 버전은
`requirements-parity.txt`와 여기서 참조하는 `requirements-docs.txt`에서 확인하세요. 전이 의존성 전체를 고정한 lockfile은 아닙니다.

## 검증과 배포 정의

`.github/workflows/pages.yml`은 PR과 main 배포에서 MkDocs와 Zensical을 각각 한 번씩 엄격 모드로 빌드하고 두 결과의 통계와 동등성을 검증합니다.
PR에서는 배포용 artifact를 업로드하거나 배포하지 않습니다. main push 또는 main의 수동 실행만
배포 대상입니다. `pages: write`와 `id-token: write`는 deploy job에만 있습니다.
모든 Actions와 중앙 traffic workflow 호출은 검토된 전체 SHA로 고정합니다.

Pages 운영 설정과 배포 후 확인 사항

1. 독립 검토와 엄격 빌드를 통과한 변경만 main에 통합합니다.
2. 관리자가 저장소를 준비하고 Pages의 Source를 GitHub Actions로 설정합니다.
3. GitHub Pages 환경의 배포 브랜치 제한을 main으로 설정합니다.
4. 비공개 취약점 신고를 활성화하고 `.github/CODEOWNERS` 소유자 접근 권한을 확인합니다.
5. 중앙 트래픽 집계에 필요한 `TRAFFIC_TOKEN` secret을 관리자가 설정합니다. 매일 실행되는 caller가 기본 브랜치와 동기화된 traffic 브랜치에 집계합니다. secret 값은 파일에 넣지 않습니다.
6. 실제 배포·외부 링크·배지 동작은 공개 후 따로 확인합니다. 로컬 빌드는 이를 보증하지 않습니다.

### Zensical 비교 빌드

Python 3.12 가상환경에서 다음 명령으로 PR 검사를 재현합니다.

```sh
python -m pip install -r requirements-parity.txt
python -m unittest discover -s tests -p test_topic_stats.py
python -m tools.zensical_parity
```

임시 폴더에 두 사이트를 따로 빌드합니다. Zensical용 문서는 현재 통계 훅으로 미리 생성합니다. 본문 링크는 페이지별로 절대 주소를 비교하며 외부 서버에 접속하지 않습니다. 운영 세트 1의 MkDocs 검색 제목이 Index인 경우 본문 제목을 기준으로 비교합니다. 검증이 모두 끝나면 Pages가 같은 Zensical 결과를 업로드합니다.

브라우저 확인은 [Zensical 로컬 미리보기](#zensical-로컬-미리보기)를 따르세요.

### MkDocs로 복구

1. 최신 main에서 복구 브랜치를 만들고 이 전환 PR의 스쿼시 커밋을 `git revert <SHA>`로 되돌립니다. 이후 통계 갱신은 유지합니다.
2. Pages에서 `mkdocs build --strict`와 `python -m unittest discover -s tests -p check_stats_site.py`가 복원되고 별도 Zensical 비교 워크플로가 있는지 확인합니다.
3. 복구 PR 검사를 통과한 뒤 병합합니다. main 배포 후 두 통계 페이지와 `search/search_index.json`을 확인합니다.

## Python 전체 검사

Python 3.12 가상환경에서 저장소 루트를 기준으로 실행합니다.

```sh
python -m pip install ruff==0.14.10
python -I -B tools/check_python.py
```

Pages의 build 작업도 이 명령을 한 번 실행합니다. Git이 추적하는 모든 `.py`와 `.pyi` 경로를 NUL로 구분해 읽고 작업 트리의 내용을 검사합니다. 새 파일은 먼저 `git add`로 등록하세요. lint와 포맷 검사에 모두 `--isolated --target-version py312`를 사용합니다. 검사는 파일을 수정하지 않습니다.

- `tools/update_sync/marketplace_v2.py`는 [MCP가 바이트 단위로 고정한 정본](tools/update_sync/README.md)입니다. SHA-256과 lint를 검사하고 포맷에서만 제외합니다. 정본을 변경할 때는 MCP의 사본과 고정 해시 갱신을 별도로 검토합니다.
- `tests/kapa_ref/test_refs.py`의 로컬 모듈 import 한 줄은 격리 실행에서 저장소 도구 경로를 먼저 추가해야 하므로 E402 예외입니다.
- 통계 CSV와 명세, 동결 표본과 기준 JSON, 배포 잠금 파일, 시험 원문과 생성된 사이트는 Python 소스가 아니므로 수정하지 않습니다. 표본 추출기와 테스트 입력을 만드는 Python 코드는 검사합니다. 현재 추적하는 생성·외부 복제 Python 파일은 없습니다.

개별 수기 파일을 고칠 때는 `python -m ruff check --isolated --target-version py312 --fix --no-unsafe-fixes 경로`와 `python -m ruff format --isolated --target-version py312 경로`를 사용한 뒤 전체 검사를 다시 실행합니다.

### 방문·조회 통계

Cloudflare Web Analytics에서 수동 설치를 선택하고 공개 비콘 토큰(16진수 32자리)을 GitHub Actions 저장소 변수 `CLOUDFLARE_WEB_ANALYTICS_TOKEN`에 등록합니다. API 키를 사용하지 마세요. 자동 삽입은 끕니다. 변수를 삭제하고 main을 다시 배포하면 비활성화됩니다. 로컬·PR 빌드는 원본을 유지합니다.

집계 대상은 `tools/analytics.mjs`의 사이트맵과 실제 index.html이 일치하는 공개 문서 목록으로 한정합니다. 관리·오류·검색·비공개 경로, 검색 조건, 앵커, 허용되지 않은 유입 경로와 DNT/GPC 신호는 제외되므로 전체 트래픽보다 적을 수 있습니다. 새 경로는 주소에 사용자 입력이 포함되지 않는지 확인한 뒤 추가하세요. 빌드 후 `node --test tests/analytics.test.mjs`로 가상 토큰과 격리된 복사본을 검증합니다.

## Google AdSense 운영

main 배포 시 공개 문서의 head에 광고 태그를 한 번 넣습니다. Cloudflare 토큰을 삭제해도 광고는 유지됩니다. 배포 전에 운영자는 개인정보·쿠키 안내를 실제 설정과 대조하고 대상 지역별 Google 동의 요건을 확인하세요. 필요한 경우 Google 인증 동의 관리 플랫폼(CMP)과 동의 메시지를 구성하고 동의 전 요청 차단 여부를 확인하세요. 이 빌드는 동의 절차나 자동 광고 설정을 구성하지 않습니다.
