from pathlib import Path

import pandas as pd
import pytest

from moneyball.sample_filter import qualified_batters
from moneyball.season_table import add_batter_metrics, load_batter_table
from moneyball.undervalue import (
    add_batter_undervalue_score,
    add_pitcher_undervalue_score,
)

DATA = Path(__file__).parent / "data"


def make_table() -> pd.DataFrame:
    # 2025: 다섯 명(순위 1이 가장 좋음). 각 지표의 순위는 값 옆 주석.
    #   선수  avg(순위)   rbi(순위)  obp(순위)   ops(순위)
    #   A     .300 (1)    90 (1)     .340 (3)    .800 (2)
    #   B     .280 (2)    70 (3)     .400 (1)    .850 (1)
    #   C     .260 (3)    75 (2)     .380 (2)    .780 (3)
    #   D     .240 (4)    60 (4)     .300 (5)    .700 (5)
    #   E     .220 (5)    40 (5)     .320 (4)    .720 (4)
    # 2026: 세 명. X와 Y는 타율 동률(공동 1위 = 평균 1.5위).
    #   X     .300 (1.5)  50 (1)     .350 (2)    .800 (2)
    #   Y     .300 (1.5)  40 (2)     .360 (1)    .820 (1)
    #   Z     .250 (3)    30 (3)     .340 (3)    .700 (3)
    rows = [
        (2025, "A", 0.300, 90, 0.340, 0.800),
        (2025, "B", 0.280, 70, 0.400, 0.850),
        (2025, "C", 0.260, 75, 0.380, 0.780),
        (2025, "D", 0.240, 60, 0.300, 0.700),
        (2025, "E", 0.220, 40, 0.320, 0.720),
        (2026, "X", 0.300, 50, 0.350, 0.800),
        (2026, "Y", 0.300, 40, 0.360, 0.820),
        (2026, "Z", 0.250, 30, 0.340, 0.700),
    ]
    return pd.DataFrame(
        rows,
        columns=["season", "player_id", "avg", "runs_batted_in", "obp", "ops"],
    )


def score_of(table: pd.DataFrame, season: int, player: str) -> float:
    row = table[(table["season"] == season) & (table["player_id"] == player)]
    return float(row["batter_score"].iloc[0])


def test_batter_scores_hand_calculated_for_2025():
    # 백분위 = 순위 / 5. 표면 = (avg 백분위 + rbi 백분위) / 2, 실력 = (obp + ops) / 2
    # A: 표면 (1/5 + 1/5)/2 = 0.2, 실력 (3/5 + 2/5)/2 = 0.5  -> 0.2 - 0.5 = -0.3
    # B: 표면 (2/5 + 3/5)/2 = 0.5, 실력 (1/5 + 1/5)/2 = 0.2  -> +0.3 (가장 저평가)
    # C: 표면 (3/5 + 2/5)/2 = 0.5, 실력 (2/5 + 3/5)/2 = 0.5  -> 0.0
    # D: 표면 (4/5 + 4/5)/2 = 0.8, 실력 (5/5 + 5/5)/2 = 1.0  -> -0.2
    # E: 표면 (5/5 + 5/5)/2 = 1.0, 실력 (4/5 + 4/5)/2 = 0.8  -> +0.2
    result = add_batter_undervalue_score(make_table())
    expected = {"A": -0.3, "B": 0.3, "C": 0.0, "D": -0.2, "E": 0.2}
    for player, value in expected.items():
        assert score_of(result, 2025, player) == pytest.approx(value)
    b = result[result["player_id"] == "B"].iloc[0]
    assert b["surface_pct"] == pytest.approx(0.5)
    assert b["underlying_pct"] == pytest.approx(0.2)


def test_ties_use_average_rank_and_seasons_are_ranked_separately():
    # 2026은 세 명이라 분모가 3. avg: X, Y 동률이라 둘 다 (1+2)/2 = 1.5위 -> 1.5/3 = 0.5, Z 3/3
    # rbi: X 1/3, Y 2/3, Z 3/3.  obp: Y 1/3, X 2/3, Z 3/3.  ops: Y 1/3, X 2/3, Z 3/3
    # X: 표면 (0.5 + 1/3)/2 = 5/12, 실력 (2/3 + 2/3)/2 = 2/3  -> 5/12 - 8/12 = -0.25
    # Y: 표면 (0.5 + 2/3)/2 = 7/12, 실력 (1/3 + 1/3)/2 = 1/3  -> 7/12 - 4/12 = +0.25
    # Z: 표면 1.0, 실력 1.0 -> 0.0
    result = add_batter_undervalue_score(make_table())
    assert score_of(result, 2026, "X") == pytest.approx(-0.25)
    assert score_of(result, 2026, "Y") == pytest.approx(0.25)
    assert score_of(result, 2026, "Z") == pytest.approx(0.0)


def test_incomplete_player_gets_nan_and_does_not_change_others():
    table = make_table()
    extra = pd.DataFrame(
        [(2025, "F", 0.350, None, 0.500, 0.900)], columns=table.columns
    )
    result = add_batter_undervalue_score(pd.concat([table, extra], ignore_index=True))
    assert pd.isna(score_of(result, 2025, "F"))
    # F가 순위의 분모에 들어가지 않으므로 다른 선수의 점수는 그대로다
    assert score_of(result, 2025, "B") == pytest.approx(0.3)
    assert score_of(result, 2025, "E") == pytest.approx(0.2)


def test_string_columns_are_ranked_as_numbers_not_text():
    # 문자열이면 "100"이 "99"보다 뒤로 가는 글자순 순위가 오류 없이 나온다.
    # 숫자로 바꿔 순위를 매기면 rbi 100이 1위, 99가 2위다.
    table = pd.DataFrame(
        {
            "season": [2025, 2025],
            "avg": [0.3, 0.3],
            "runs_batted_in": ["100", "99"],
            "obp": [0.35, 0.35],
            "ops": [0.8, 0.8],
        }
    )
    result = add_batter_undervalue_score(table)
    # 첫 선수: rbi 1위(0.5), avg 동률 1.5위(0.75) -> 표면 0.625, 실력 0.75 -> -0.125
    assert result["surface_pct"].iloc[0] == pytest.approx(0.625)
    assert result["batter_score"].iloc[0] == pytest.approx(-0.125)


def test_non_numeric_value_is_reported():
    # 숫자가 아닌 값은 글자순 순위로 조용히 넘어가지 않고 열 이름이 담긴 ValueError.
    table = make_table().astype({"runs_batted_in": object})
    table.loc[0, "runs_batted_in"] = "abc"
    with pytest.raises(ValueError, match="runs_batted_in"):
        add_batter_undervalue_score(table)


def test_input_not_modified_and_missing_or_clashing_columns_rejected():
    # 원본 표는 그대로, 필요한 열이 없거나 점수 열이 이미 있으면 오류.
    table = make_table()
    before = table.copy()
    add_batter_undervalue_score(table)
    pd.testing.assert_frame_equal(table, before)
    with pytest.raises(ValueError, match="obp"):
        add_batter_undervalue_score(table.drop(columns=["obp"]))
    with pytest.raises(ValueError, match="batter_score"):
        add_batter_undervalue_score(add_batter_undervalue_score(table))


def test_empty_table_gives_empty_result():
    # 빈 표를 넣어도 오류 없이 빈 표를 돌려준다.
    empty = make_table().iloc[0:0]
    assert len(add_batter_undervalue_score(empty)) == 0


def test_pitcher_score_is_era_minus_fip():
    # 투수 점수는 ERA-FIP 열을 그대로 쓴다. 양수 = 저평가, 빈 값은 NaN으로 남는다.
    table = pd.DataFrame({"era_minus_fip": [1.0, -0.5, float("nan")]})
    result = add_pitcher_undervalue_score(table)
    assert result["pitcher_score"].iloc[0] == pytest.approx(1.0)
    assert result["pitcher_score"].iloc[1] == pytest.approx(-0.5)
    assert pd.isna(result["pitcher_score"].iloc[2])
    with pytest.raises(ValueError, match="era_minus_fip"):
        add_pitcher_undervalue_score(pd.DataFrame({"x": [1]}))


def test_csv_to_score_pipeline_ranks_only_qualified_players():
    # tests/data/batters_with_rbi.csv. P4는 50타석이라 필터에서 빠진다. 지표는 손계산:
    # P1: avg 120/400 = .300, obp 140/420, slg 200/400 = .5, ops .5 + 1/3 = .8333, rbi 90
    # P2: avg .250, obp 180/480 = .375, slg .4, ops .775, rbi 50
    # P3: avg .200, obp 100/420 = .2381, slg .275, ops .5131, rbi 40
    # 세 명 기준 순위: avg와 rbi는 P1, P2, P3 순. obp는 P2, P1, P3 순. ops는 P1, P2, P3 순.
    # P1: 표면 (1/3 + 1/3)/2 = 1/3, 실력 (2/3 + 1/3)/2 = 1/2 -> -1/6
    # P2: 표면 (2/3 + 2/3)/2 = 2/3, 실력 (1/3 + 2/3)/2 = 1/2 -> +1/6
    # P3: 표면 1.0, 실력 1.0 -> 0
    # P4를 거르지 않으면 OBP .8로 1위가 되어 점수가 달라진다.
    table = add_batter_metrics(load_batter_table(DATA / "batters_with_rbi.csv"))
    result = add_batter_undervalue_score(qualified_batters(table))
    assert list(result["player_id"]) == ["P1", "P2", "P3"]
    scores = dict(zip(result["player_id"], result["batter_score"]))
    assert scores["P1"] == pytest.approx(-1 / 6)
    assert scores["P2"] == pytest.approx(1 / 6)
    assert scores["P3"] == pytest.approx(0.0)
    assert result["runs_batted_in"].dtype == "Int64"
