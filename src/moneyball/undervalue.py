"""저평가 점수: 표면 성적에 비해 실제 능력이 좋은 선수를 숫자로 나타낸다.

이 모듈의 역할
    시즌 기록 표(지표가 이미 붙은 것)를 받아 점수 열을 붙여 돌려준다. 점수가 양수일수록
    "겉보기 성적보다 실력이 좋은" 저평가 선수다. 이 모듈은 수집 코드를 모르고, 표의 열 이름만
    본다. 표를 만드는 일은 season_table.py, 거르는 일은 sample_filter.py가 한다.

사용 순서 (순서를 바꾸면 값이 틀린다)
    1. add_batter_metrics / add_pitcher_metrics로 지표를 붙인다.
       FIP 상수가 그 시즌 리그 전체 투수로 계산되어야 하기 때문이다.
    2. qualified_batters / qualified_pitchers로 최소 타석·이닝을 채운 선수만 남긴다.
    3. 이 모듈의 함수로 점수를 붙인다.
       순위는 표에 남아 있는 선수끼리 매긴다. 거르기 전에 순위를 매기면 2타석짜리 선수가
       순위 자리를 차지해 다른 선수의 점수가 달라진다.

타자 점수 (add_batter_undervalue_score)
    - 표면 성적: 타율(avg)과 타점(runs_batted_in)
    - 실력 지표: 출루율(obp)과 OPS(ops)
    - 네 값 모두 시즌 안에서 높을수록 좋은 순위(1위가 최고)를 매기고, 순위를 선수 수로 나눈
      백분위 순위(0~1, 작을수록 좋음)로 바꾼다. 선수 수가 시즌마다 달라도 비교할 수 있다.
    - surface_pct   = (타율 백분위 + 타점 백분위) / 2
    - underlying_pct = (OBP 백분위 + OPS 백분위) / 2
    - batter_score  = surface_pct - underlying_pct
      표면 순위(숫자가 클수록 나쁨)가 실력 순위보다 나쁘면 양수 = 저평가.
    - 동률은 평균 순위로 처리한다(두 명이 공동 1위면 둘 다 1.5위).
    - 네 값 중 하나라도 비어 있는 선수는 점수가 NaN이고, 순위를 매길 때도 빠진다
      (다른 선수의 백분위 분모에 들어가지 않는다).

투수 점수 (add_pitcher_undervalue_score)
    - pitcher_score = era_minus_fip. 평균자책점이 수비·운 때문에 FIP보다 나쁘게 나온 만큼이
      양수다(예: ERA 4.50, FIP 3.50이면 +1.00 = 저평가). K%, BB%는 점수에 넣지 않는다.

한계 (사람이 정할 일)
    - 타점은 누적 기록이라 많이 출전한 선수가 표면 순위에서 유리하다. 최소 타석 기준이 이를
      일부만 줄인다.
    - 두 순위를 같은 비중으로 평균한다. 비중, 최악·최선 기준 방식 등은 지난 시즌 검증 뒤에
      다시 정할 수 있다.
"""

import pandas as pd

BATTER_SCORE_INPUT_COLUMNS = ("season", "avg", "runs_batted_in", "obp", "ops")
BATTER_SCORE_OUTPUT_COLUMNS = ("surface_pct", "underlying_pct", "batter_score")
PITCHER_SCORE_OUTPUT_COLUMNS = ("pitcher_score",)


def _check_columns(
    table: pd.DataFrame, required: tuple[str, ...], outputs: tuple[str, ...]
) -> None:
    missing = [c for c in required if c not in table.columns]
    if missing:
        raise ValueError(f"필요한 열이 없습니다: {missing}")
    clash = [c for c in outputs if c in table.columns]
    if clash:
        raise ValueError(f"이미 있는 열 이름이라 덮어쓰지 않습니다: {clash}")


def _floats(table: pd.DataFrame, column: str) -> pd.Series:
    """열을 실수로 읽는다. 빈 값은 NaN. 숫자가 아닌 값은 ValueError.

    문자열 열을 그대로 순위 매기면 오류 없이 글자순으로 매겨져("100"이 "99"보다 뒤) 점수가
    조용히 틀리므로, 반드시 숫자로 바꾼 뒤 순위를 매긴다.
    """
    try:
        return pd.to_numeric(table[column], errors="raise").astype("float64")
    except (ValueError, TypeError) as error:
        raise ValueError(f"{column} 열에 숫자가 아닌 값이 있습니다: {error}") from error


def add_batter_undervalue_score(table: pd.DataFrame) -> pd.DataFrame:
    """타자 표에 surface_pct, underlying_pct, batter_score 열을 붙여 새 표로 돌려준다.

    입력 열: season, avg, runs_batted_in, obp, ops (필터를 거친 표를 넣는다).
    입력 표는 바꾸지 않는다. 행 번호는 그대로다.
    """
    _check_columns(table, BATTER_SCORE_INPUT_COLUMNS, BATTER_SCORE_OUTPUT_COLUMNS)
    values = pd.DataFrame(
        {c: _floats(table, c) for c in ("avg", "runs_batted_in", "obp", "ops")}
    )
    values["season"] = table["season"]
    # 네 값이 모두 있는 선수만 순위에 참여한다.
    complete = values[["avg", "runs_batted_in", "obp", "ops"]].notna().all(axis=1)
    ranked = values.where(complete)
    ranked["season"] = table["season"]
    # 큰 값이 1위. pct=True는 (순위 / 순위를 매긴 선수 수)이고, 동률은 평균 순위.
    percentiles = ranked.groupby("season")[
        ["avg", "runs_batted_in", "obp", "ops"]
    ].rank(ascending=False, method="average", pct=True)
    surface = (percentiles["avg"] + percentiles["runs_batted_in"]) / 2
    underlying = (percentiles["obp"] + percentiles["ops"]) / 2
    return table.assign(
        surface_pct=surface,
        underlying_pct=underlying,
        batter_score=surface - underlying,
    )


def add_pitcher_undervalue_score(table: pd.DataFrame) -> pd.DataFrame:
    """투수 표에 pitcher_score 열(= era_minus_fip)을 붙여 새 표로 돌려준다.

    양수일수록 평균자책점이 FIP보다 나빠, 운이나 수비 때문에 손해를 본 저평가 투수다.
    입력 열: era_minus_fip (add_pitcher_metrics가 만든다).
    """
    _check_columns(table, ("era_minus_fip",), PITCHER_SCORE_OUTPUT_COLUMNS)
    return table.assign(pitcher_score=_floats(table, "era_minus_fip"))
