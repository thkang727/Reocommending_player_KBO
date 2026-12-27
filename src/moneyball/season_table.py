"""선수 시즌 기록 표(DataFrame)에 지표 열을 붙인다.

이 모듈의 역할
    "한 줄 = 선수 한 명의 한 시즌 누적 기록"인 표를 받아서, 타자 지표(AVG, OBP, SLG, OPS,
    BABIP)나 투수 지표(ERA, K%, BB%, FIP, ERA-FIP, 피BABIP)를 새 열로 붙여 돌려준다.

    계산식은 새로 만들지 않는다. 이미 테스트된 batting.py, pitching.py의 함수를 한 줄씩
    호출한다. 그래서 계산식이 바뀌어도 한 곳(그 두 파일)만 고치면 된다.

    데이터를 어디서 가져왔는지(수집)는 모른다. 아래 열 이름을 가진 표라면 어떤 출처의 것이든
    같은 방식으로 처리한다. 열 이름은 docs/data-columns.md의 "코드 인자"와 같다.

입력 열
    타자: BATTER_INPUT_COLUMNS, 투수: PITCHER_INPUT_COLUMNS (그 밖의 열은 그대로 둔다)
    - season: 시즌(연도). 정수
    - player_id: 선수 식별자
    - innings(투수): 이닝 문자열. "5", "5.1", "5 1/3" 등. 숫자(float)로 바꾸면 안 된다
    - 나머지: 정수 횟수. 빈 값(None, NaN, pd.NA)은 "기록 없음"으로 본다

출력 열
    타자: avg, obp, slg, ops, babip
    투수: outs, era, k_rate, bb_rate, fip_constant, fip, era_minus_fip, babip_against
    계산할 수 없는 값(분모 0, 입력 결측)은 NaN이다. 입력 표는 바꾸지 않고 새 표를 돌려준다.

주의
    - FIP 상수는 시즌마다 그 시즌 **표 전체**의 합계로 계산한다. 그래서 투수 표에는 그 시즌
      리그 전체 투수가 들어 있어야 한다. 일부 선수만 남긴(필터링한) 표를 넣으면 상수가
      달라져 FIP가 틀려진다. 필터링은 지표를 붙인 뒤에 한다.
    - 그 시즌에 값이 비어 있는 투수가 한 명이라도 있으면 그 시즌의 FIP 상수는 계산하지
      않는다(NaN). 빠진 값을 무시한 합계로 상수를 만들면 조용히 틀린 값이 되기 때문이다.
    - 최소 타석·이닝 기준, 저평가 점수, 반등 후보 표시는 여기서 하지 않는다.
"""

from pathlib import Path

import pandas as pd

from moneyball import batting, pitching

BATTER_INPUT_COLUMNS = (
    "season",
    "player_id",
    "at_bats",
    "hits",
    "total_bases",
    "home_runs",
    "walks",
    "hit_by_pitch",
    "sacrifice_flies",
    "strikeouts",
)
PITCHER_INPUT_COLUMNS = (
    "season",
    "player_id",
    "innings",
    "earned_runs",
    "batters_faced",
    "hits",
    "home_runs",
    "walks",
    "hit_by_pitch",
    "strikeouts",
    "sacrifice_hits",
)
BATTER_OUTPUT_COLUMNS = ("avg", "obp", "slg", "ops", "babip")
PITCHER_OUTPUT_COLUMNS = (
    "outs",
    "era",
    "k_rate",
    "bb_rate",
    "fip_constant",
    "fip",
    "era_minus_fip",
    "babip_against",
)

# CSV를 읽을 때 정수로 바꾸는 열과 문자열로 두는 열
_BATTER_INT_COLUMNS = tuple(c for c in BATTER_INPUT_COLUMNS if c not in ("player_id",))
_PITCHER_INT_COLUMNS = tuple(
    c for c in PITCHER_INPUT_COLUMNS if c not in ("player_id", "innings")
)

# 있으면 정수로 읽는 열(지표 계산에는 안 쓰이고 필터·점수에 쓰인다)
_BATTER_OPTIONAL_INT = ("plate_appearances", "runs_batted_in")


def _check_columns(
    table: pd.DataFrame, required: tuple[str, ...], outputs: tuple[str, ...]
) -> None:
    """필요한 열이 모두 있는지, 새로 만들 열 이름이 이미 쓰이고 있지 않은지 확인한다."""
    missing = [c for c in required if c not in table.columns]
    if missing:
        raise ValueError(f"필요한 열이 없습니다: {missing}")
    clash = [c for c in outputs if c in table.columns]
    if clash:
        raise ValueError(f"이미 있는 열 이름이라 덮어쓰지 않습니다: {clash}")


def _count(value: object) -> int | None:
    """표의 칸 하나를 정수 또는 None으로 바꾼다.

    None, NaN, pd.NA는 None(기록 없음)이다. pd.NA는 `None in (...)` 같은 비교에서 오류를
    내므로 지표 함수에 넘기기 전에 여기서 걸러낸다. 3.5처럼 정수가 아닌 값은 ValueError.
    """
    if pd.isna(value):
        return None
    number = float(value)
    if number != int(number):
        raise ValueError(f"정수여야 하는 칸에 {value!r}가 있습니다")
    return int(number)


def _outs(value: object) -> int | None:
    """이닝 칸을 아웃카운트로 바꾼다. 빈 칸(None, NaN, pd.NA)은 None.

    문자열이 아닌 값(예: float 5.1)은 ip_to_outs가 TypeError로 거부한다.
    """
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return None
    return pitching.ip_to_outs(value)


def _as_float_column(values: list[float | None], table: pd.DataFrame) -> pd.Series:
    """None이 섞인 숫자 목록을 NaN을 쓰는 실수 열로 바꾼다."""
    return pd.Series(values, index=table.index, dtype="float64")


def add_batter_metrics(table: pd.DataFrame) -> pd.DataFrame:
    """타자 표에 avg, obp, slg, ops, babip 열을 붙여 새 표로 돌려준다."""
    _check_columns(table, BATTER_INPUT_COLUMNS, BATTER_OUTPUT_COLUMNS)
    avg_values: list[float | None] = []
    obp_values: list[float | None] = []
    slg_values: list[float | None] = []
    ops_values: list[float | None] = []
    babip_values: list[float | None] = []
    for row in table.to_dict("records"):
        at_bats = _count(row["at_bats"])
        hits = _count(row["hits"])
        total_bases = _count(row["total_bases"])
        home_runs = _count(row["home_runs"])
        walks = _count(row["walks"])
        hit_by_pitch = _count(row["hit_by_pitch"])
        sacrifice_flies = _count(row["sacrifice_flies"])
        strikeouts = _count(row["strikeouts"])

        obp = batting.on_base_percentage(
            hits, walks, hit_by_pitch, at_bats, sacrifice_flies
        )
        slg = batting.slugging_percentage(total_bases, at_bats)
        avg_values.append(batting.batting_average(hits, at_bats))
        obp_values.append(obp)
        slg_values.append(slg)
        ops_values.append(batting.ops(obp, slg))
        babip_values.append(
            batting.babip(hits, home_runs, at_bats, strikeouts, sacrifice_flies)
        )
    return table.assign(
        avg=_as_float_column(avg_values, table),
        obp=_as_float_column(obp_values, table),
        slg=_as_float_column(slg_values, table),
        ops=_as_float_column(ops_values, table),
        babip=_as_float_column(babip_values, table),
    )


def _fip_constants_by_season(
    seasons: list[int | None], league_rows: list[tuple[int | None, ...]]
) -> dict[int | None, float | None]:
    """시즌마다 그 시즌 표 전체의 합계로 FIP 상수를 계산한다.

    league_rows의 각 줄은 (자책점, 피홈런, 볼넷, 사구, 삼진, 아웃카운트).
    한 시즌에 빈 값이 하나라도 있으면 그 시즌 상수는 None이다.
    """
    by_season: dict[int | None, list[tuple[int | None, ...]]] = {}
    for season, counts in zip(seasons, league_rows):
        by_season.setdefault(season, []).append(counts)

    constants: dict[int | None, float | None] = {}
    for season, rows in by_season.items():
        incomplete = season is None or any(None in counts for counts in rows)
        if incomplete:
            constants[season] = None
            continue
        totals = [sum(counts[i] for counts in rows) for i in range(6)]
        constants[season] = pitching.fip_constant(*totals)
    return constants


def add_pitcher_metrics(table: pd.DataFrame) -> pd.DataFrame:
    """투수 표에 outs, era, k_rate, bb_rate, fip_constant, fip, era_minus_fip,
    babip_against 열을 붙여 새 표로 돌려준다.

    표에는 각 시즌의 리그 전체 투수가 들어 있어야 한다(모듈 설명의 주의 참고).
    """
    _check_columns(table, PITCHER_INPUT_COLUMNS, PITCHER_OUTPUT_COLUMNS)
    records = table.to_dict("records")

    seasons = [_count(row["season"]) for row in records]
    parsed = []
    for row in records:
        parsed.append(
            {
                "outs": _outs(row["innings"]),
                "earned_runs": _count(row["earned_runs"]),
                "batters_faced": _count(row["batters_faced"]),
                "hits": _count(row["hits"]),
                "home_runs": _count(row["home_runs"]),
                "walks": _count(row["walks"]),
                "hit_by_pitch": _count(row["hit_by_pitch"]),
                "strikeouts": _count(row["strikeouts"]),
                "sacrifice_hits": _count(row["sacrifice_hits"]),
            }
        )

    constants = _fip_constants_by_season(
        seasons,
        [
            (
                p["earned_runs"],
                p["home_runs"],
                p["walks"],
                p["hit_by_pitch"],
                p["strikeouts"],
                p["outs"],
            )
            for p in parsed
        ],
    )

    columns: dict[str, list[float | None]] = {
        name: [] for name in PITCHER_OUTPUT_COLUMNS
    }
    for season, p in zip(seasons, parsed):
        constant = constants[season]
        era = pitching.era(p["earned_runs"], p["outs"])
        fip = pitching.fip(
            p["home_runs"],
            p["walks"],
            p["hit_by_pitch"],
            p["strikeouts"],
            p["outs"],
            constant,
        )
        columns["outs"].append(p["outs"])
        columns["era"].append(era)
        columns["k_rate"].append(
            pitching.strikeout_rate(p["strikeouts"], p["batters_faced"])
        )
        columns["bb_rate"].append(pitching.walk_rate(p["walks"], p["batters_faced"]))
        columns["fip_constant"].append(constant)
        columns["fip"].append(fip)
        columns["era_minus_fip"].append(pitching.era_minus_fip(era, fip))
        columns["babip_against"].append(
            pitching.babip_against(
                p["hits"],
                p["home_runs"],
                p["batters_faced"],
                p["walks"],
                p["hit_by_pitch"],
                p["sacrifice_hits"],
                p["strikeouts"],
            )
        )
    return table.assign(
        **{name: _as_float_column(values, table) for name, values in columns.items()}
    )


def _read_table(
    path: str | Path,
    required: tuple[str, ...],
    int_columns: tuple[str, ...],
    optional_int_columns: tuple[str, ...] = (),
) -> pd.DataFrame:
    """CSV를 읽는다. 모든 칸을 먼저 문자열로 읽고 정수 열만 정수로 바꾼다.

    pandas가 "5.1" 같은 이닝을 숫자 5.1로 바꾸거나 빈 칸을 NaN으로 바꾸는 것을 막으려고
    문자열로 읽는다. 정수 열의 빈 칸과 "-"는 결측(pd.NA)이 된다.

    optional_int_columns는 있으면 정수로 바꾸는 열이다(없어도 오류가 아니다). 지표 계산에는
    쓰이지 않지만 뒤의 필터가 숫자로 비교하는 열(예: 타자의 plate_appearances)이 문자열로
    남아 필터가 실패하지 않게 한다.
    """
    table = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = [c for c in required if c not in table.columns]
    if missing:
        raise ValueError(f"CSV에 필요한 열이 없습니다: {missing}")
    present_optional = tuple(c for c in optional_int_columns if c in table.columns)
    for column in int_columns + present_optional:
        text = table[column].str.strip()
        text = text.where(~text.isin(["", "-"]), None)
        table[column] = pd.to_numeric(text, errors="raise").astype("Int64")
    return table


def load_batter_table(path: str | Path) -> pd.DataFrame:
    """타자 CSV를 읽는다. 지표는 add_batter_metrics로 따로 붙인다.

    plate_appearances(타석)와 runs_batted_in(타점) 열이 있으면 정수로 읽는다. 지표 계산에는
    쓰이지 않지만 최소 표본 필터(sample_filter)와 저평가 점수(undervalue)가 숫자로 쓴다.
    """
    return _read_table(
        path, BATTER_INPUT_COLUMNS, _BATTER_INT_COLUMNS, _BATTER_OPTIONAL_INT
    )


def load_pitcher_table(path: str | Path) -> pd.DataFrame:
    """투수 CSV를 읽는다. 이닝(innings) 열은 문자열 그대로 둔다."""
    return _read_table(path, PITCHER_INPUT_COLUMNS, _PITCHER_INT_COLUMNS)
