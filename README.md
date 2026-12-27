# KBO 머니볼 선수 추천

표면 성적에 비해 저평가된 KBO 선수를 찾는 프로젝트입니다. 야구 영화 *머니볼*처럼 타율·타점·ERA 같은 겉보기
성적보다 출루율, 삼진율 같은 지표가 좋은 선수를 찾고, 결과를 API와 웹 화면으로 보여주는 것이 목표입니다.

- 타자: 타율·타점은 낮은데 출루율(OBP)이나 OPS가 높은 선수
- 투수: ERA는 낮지 않은데 삼진율(K%)이 높거나 볼넷율(BB%)이 낮은 선수, ERA와 FIP의 차이가 큰 선수
- 운 보정: BABIP(피BABIP)가 리그 평균보다 크게 낮은 선수는 "반등 후보"로 분류

## 현재 상태

| 항목 | 상태 |
|---|---|
| 저장소 설정, CI, PR 템플릿 | 완료 |
| 타자 지표 (`src/moneyball/batting.py`) | 완료: AVG, OBP, SLG, OPS, BABIP |
| 투수 지표 (`src/moneyball/pitching.py`) | 완료: ERA, K%, BB%, FIP, ERA-FIP, 피BABIP, 이닝 변환 |
| 시즌 표 지표 붙이기, 최소 표본 필터(타자 100타석·투수 30이닝) | 완료 (`season_table.py`, `sample_filter.py`) |
| 저평가 점수 (타자: 순위 차이, 투수: ERA-FIP) | 완료 (`undervalue.py`) |
| 시즌별 저평가 상위 N명 추천 | 완료 (`recommend.py`) |
| 수집 항목 명세 | [docs/data-columns.md](docs/data-columns.md) |
| 데이터 수집 | **보류**: 출처 미정 |
| API, 웹 화면 | 예정 |

**데이터 출처가 정해지지 않았습니다.** KBO 공식 사이트의 이용약관과 robots.txt는 사전 서면 동의나 공식 API 없이
하는 자동 수집을 금지합니다. 동의 또는 다른 출처가 정해지기 전에는 수집 코드를 만들지 않습니다.

## 설치와 실행

Python 3.12 이상이 필요합니다.

PowerShell (Windows):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
```

활성화(`Activate.ps1`)는 실행 정책 때문에 막힐 수 있어서, 위처럼 `.venv\Scripts` 안의 프로그램을 직접 실행하는 방법을
썼습니다. `python`이 Microsoft Store 연결로 잡히면 설치한 Python의 전체 경로를 쓰거나 새 터미널을 여세요.

bash (macOS, Linux):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q && ruff check . && ruff format --check .
```

## 폴더 구조

- `src/moneyball/`: 지표 계산 등 공통 파이썬 패키지
- `tests/`: pytest. 지표 함수는 손으로 계산한 기대값으로 검증합니다
- `docs/`: 설계 문서
- `data/`: 원본·가공 데이터. git에 올리지 않으므로 저장소에는 없고, 필요할 때 직접 만듭니다
- `api/`, `web/`: 예정 (FastAPI, Next.js)

## 작업 방식

한 PR에는 한 가지 작업만 담고, 브랜치 이름은 `claude/<짧은-설명>`을 씁니다. 자세한 규칙은 [CLAUDE.md](CLAUDE.md)를 보세요.
