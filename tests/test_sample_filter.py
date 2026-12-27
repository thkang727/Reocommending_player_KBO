from pathlib import Path

import pandas as pd
import pytest

from moneyball.sample_filter import (
    MIN_OUTS,
    MIN_PLATE_APPEARANCES,
    qualified_batters,
    qualified_pitchers,
)
from moneyball.season_table import (
    add_batter_metrics,
    add_pitcher_metrics,
    load_batter_table,
    load_pitcher_table,
)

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
    # 기준값은 인자라서 바꿔 쓸 수 있다. 같은 값은 통과하고, 아무도 못 넘는 기준이면 빈 표다.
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
    # 거른 결과는 새 표이고 원본은 그대로다. 행 번호는 원래 번호를 유지한다.
    table = pd.DataFrame({"plate_appearances": [50, 120, 30, 400]})
    result = qualified_batters(table)
    assert list(table["plate_appearances"]) == [50, 120, 30, 400]
    assert list(result.index) == [1, 3]


def test_missing_column_is_reported():
    # 필요한 열(타자는 plate_appearances, 투수는 outs)이 없으면 어느 열인지 알려 주는 ValueError.
    with pytest.raises(ValueError, match="plate_appearances"):
        qualified_batters(pd.DataFrame({"x": [1]}))
    with pytest.raises(ValueError, match="outs"):
        qualified_pitchers(pd.DataFrame({"x": [1]}))


def test_filtering_after_metrics_keeps_the_league_fip_constant():
    # 순서가 중요하다: 지표를 먼저 붙이고 거르면 FIP 상수는 리그 전체 기준이다.
    # tests/data/pitchers_sample.csv: 2027의 P202는 5.1이닝(16아웃), P201은 이닝이 "-"
    # 지표를 먼저 붙이고 거르면 2025년 상수는 리그 전체 합계 그대로(4728/1172)다.
    table = add_pitcher_metrics(load_pitcher_table(DATA / "pitchers_sample.csv"))
    result = qualified_pitchers(table)
    # 90아웃 미만(P202 16아웃)과 이닝이 빈 투수(P201)는 빠지고 나머지 다섯 명이 남는다
    assert list(result["player_id"]) == ["P001", "P002", "P003", "P101", "P102"]
    assert result["fip_constant"].iloc[0] == pytest.approx(4728 / 1172)


def test_csv_with_plate_appearances_goes_through_metrics_and_filter():
    # CSV 읽기부터 지표, 필터까지 이어지는 경로. 타석 열이 정수로 읽혀야 필터가 동작한다.
    # CSV(tests/data/batters_with_pa.csv)에서 읽은 타석 열이 정수로 읽혀 필터가 동작한다.
    # B101 99타석은 제외, B102 정확히 100타석은 포함, B103 타석이 빈 칸이라 제외, B104 101타석 포함
    table = add_batter_metrics(load_batter_table(DATA / "batters_with_pa.csv"))
    result = qualified_batters(table)
    assert list(result["player_id"]) == ["B102", "B104"]
    # 지표 열은 필터 뒤에도 그대로: B102 OBP = (25+12+2) / (85+12+2+1) = 39/100
    assert result["obp"].iloc[0] == pytest.approx(0.39)


def test_non_numeric_value_is_reported_clearly():
    # 숫자가 아닌 값은 알아보기 어려운 비교 오류 대신 열 이름이 담긴 ValueError.
    table = pd.DataFrame({"plate_appearances": ["120", "abc"]})
    with pytest.raises(ValueError, match="plate_appearances"):
        qualified_batters(table)


def test_empty_table_gives_empty_result():
    # 빈 표를 넣어도 오류 없이 빈 표를 돌려준다.
    assert len(qualified_batters(pd.DataFrame({"plate_appearances": []}))) == 0
    assert len(qualified_pitchers(pd.DataFrame({"outs": []}))) == 0
