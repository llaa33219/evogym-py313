# Plan — evogym-py313 → GitHub 공개 + PyPI 자동 배포

## Goal
- `/home/luke/evogym-py313`를 신규 GitHub 공개 저장소 `llaa33219/evogym-py313`로 발행
- 태그 푸시 시 PyPI로 자동 배포 (Trusted Publishing / OIDC, 토큰 없음)
- sdist만 배포 (C++ 확장은 사용자가 자체 빌드)
- 태그 정책: `vX.Y.Z` → 패키지 버전 `X.Y.Z`
- 첫 배포: `v0.1.0`

## Confirmed decisions
1. PyPI 인증: PyPI Trusted Publishing (OIDC) — 토큰·시크릿 없음
2. 저장소: `llaa33219/evogym-py313` (그대로 이름)
3. 배포 산출물: sdist만 (CI 부담/헤드리스 GL 문제 회피)
4. 태그 → 버전: `vX.Y.Z` → `X.Y.Z`
5. 첫 배포 태그: `v0.1.0`
6. metadata: README/LIC 그대로, `pyproject.toml`의 `project.urls`는 새 저장소로 교체

## Ordered steps
1. `pyproject.toml` `project.urls`의 Issues/Upstream을 그대로 두되 Homepage/Issues만 새 저장소로 갱신 (Upstream은 EvolutionGym으로 유지). 그리고 `[project.urls]`에 `Repository = "https://github.com/llaa33219/evogym-py313"` 추가.
2. `.github/workflows/publish.yml` 작성
   - 트리거: `tags: ['v*.*.*']`
   - jobs: 테스트 후 `pypa/gh-action-pypi-publish` (`Attestations: false`, OIDC 자동)
   - 빌드 매트릭스: ubuntu-latest / Python 3.13
   - sdist 빌드: `python -m build --sdist`
   - 검증: `twine check` 또는 `pip download` 후 메타데이터 확인
3. `git init` → 첫 커밋 (`llaa33219 <lukems903@gmail.com>`) → SSH remote 추가 → main 푸시
4. `gh repo create llaa33219/evogym-py313 --public --source=. --remote=origin --push --description "Evolution Gym fork with Python 3.10-3.13, numpy 2.x, and gymnasium support."` (만약 위에서 push 끝났으면 `--push` 빼고)
5. (사용자가 직접 PyPI에서 해야 함) PyPI에서 Trusted Publisher 등록 안내 메시지 출력
6. 첫 배포: `git tag -s v0.1.0 -m "v0.1.0"` → `git push origin v0.1.0` → Actions가 자동 빌드·배포. (5가 완료되어야 Actions가 401 없이 통과)

## Risks
- PyPI trusted publisher 등록은 **사용자가 PyPI 웹 UI에서 수동으로** 해야 함 — 다섯 단계 끝나기 전 Actions는 401 반환. 등록 후 재실행 또는 사용자가 워크플로 UI에서 재실행하면 됨.
- 첫 태그 푸시 시 워크플로가 401이면 신뢰 발행자 미등록 신호 → 사용자에게 알리고 일시정지.

## Verification
- `gh repo view llaa33219/evogym-py313 --web=false` — 공개 저장소 존재 확인
- `git ls-remote --tags origin` — 태그 푸시 확인
- `gh run watch`/UI — 워크플로 성공
- 최종 사용자에게 PyPI Trusted Publisher 등록 절차 안내
