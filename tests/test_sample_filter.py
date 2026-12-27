from pathlib import Path

import pandas as pd
import pytest

from moneyball.sample_filter import (
    MIN_OUTS,
    MIN_PLATE_APPEARANCES,
    qualified_batters,
    qualified_pitchers,
)
from moneyball.season_table import add_pitcher_metrics, load_pitcher_table

DATA = Path(__file__).parent / "data"


def test_default_thresholds_are_the_agreed_values():
    # 사용자가 정한 값: 타자 100타석, 투수 30이닝 = 90아웃 (30 * 3)
    assert MIN_PLATE_APPEARANCES == 100
    assert MIN_OUTS == 90


@pytest.mark.parametrize("dtype", ["Int64", "float64"])
def test_batters_at_the_boundary(dtype):
    # 99는 제외, 정확히 100은 포함(이상), 101은 포함, 빈 값은 표본 크기를 몰라 제외
    table = pd.DataFrame(
        {
            "player_id": ["a", "b", "c", "d", "e"],
            "plate_appearances": pd.Series([99, 100, 101, None, 0], dtype=dtype),
        }
    )
    result = qualified_batters(table)
    assert list(result["player_id"]) == ["b", "c"]


def test_batters_custom_threshold():
    table = pd.DataFrame({"plate_appearances": [150, 200, 250]})
    assert list(qualified_batters(table, 200)["plate_appearances"]) == [200, 250]
    assert list(qualified_batters(table, 251)["plate_appearances"]) == []


def test_pitchers_at_the_boundary():
    # 29이닝 2/3 = 89아웃은 제외, 30이닝 = 90아웃은 포함, 30이닝 1/3 = 91아웃은 포함
    table = pd.DataFrame(
        {
            "player_id": ["a", "b", "c", "d"],
            "outs": [89.0, 90.0, 91.0, float("nan")],
        }
    )
    result = qualified_pitchers(table)
    assert list(result["player_id"]) == ["b", "c"]


def test_input_table_is_not_modified_and_index_is_kept():
    table = pd.DataFrame({"plate_appearances": [50, 120, 30, 400]})
    result = qualified_batters(table)
    assert list(table["plate_appearances"]) == [50, 120, 30, 400]
    assert list(result.index) == [1, 3]


def test_missing_column_is_reported():
    with pytest.raises(ValueError, match="plate_appearances"):
        qualified_batters(pd.DataFrame({"x": [1]}))
    with pytest.raises(ValueError, match="outs"):
        qualified_pitchers(pd.DataFrame({"x": [1]}))


def test_filtering_after_metrics_keeps_the_league_fip_constant():
    # tests/data/pitchers_sample.csv: 2027의 P202는 5.1이닝(16아웃), P201은 이닝이 "-"
    # 지표를 먼저 붙이고 거르면 2025년 상수는 리그 전체 합계 그대로(4728/1172)다.
    table = add_pitcher_metrics(load_pitcher_table(DATA / "pitchers_sample.csv"))
    result = qualified_pitchers(table)
    # 90아웃 미만(P202 16아웃)과 이닝이 빈 투수(P201)는 빠지고 나머지 다섯 명이 남는다
    assert list(result["player_id"]) == ["P001", "P002", "P003", "P101", "P102"]
    assert result["fip_constant"].iloc[0] == pytest.approx(4728 / 1172)
