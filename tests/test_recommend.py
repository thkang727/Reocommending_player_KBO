import pandas as pd
import pytest

from moneyball.recommend import top_undervalued


def make_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "season": [2025, 2025, 2025, 2025, 2025, 2026, 2026],
            "player_id": ["A", "B", "C", "D", "E", "X", "Y"],
            # 2025: B 0.3이 1위, C와 E가 0.2로 동률(player_id가 앞선 C가 먼저), A -0.3,
            #       D는 NaN(후보 아님). 2026: Y 0.25, X -0.25
            "batter_score": [-0.3, 0.3, 0.2, float("nan"), 0.2, -0.25, 0.25],
        }
    )


def test_top_two_per_season_with_rank():
    # 시즌마다 따로 상위 N명을 뽑고, 시즌 안 순위(rank)를 1부터 매긴다.
    result = top_undervalued(make_table(), "batter_score", n=2)
    assert list(result["player_id"]) == ["B", "C", "Y", "X"]
    assert list(result["season"]) == [2025, 2025, 2026, 2026]
    assert list(result["rank"]) == [1, 2, 1, 2]


def test_tie_breaks_by_player_id_and_nan_is_excluded():
    # 동점이면 player_id가 앞선 선수가 먼저(결과가 매번 같도록), 점수가 NaN인 선수는 후보에서 빠진다.
    result = top_undervalued(make_table(), "batter_score", n=10)
    assert list(result[result["season"] == 2025]["player_id"]) == ["B", "C", "E", "A"]


def test_min_score_keeps_only_strictly_greater():
    # min_score는 '그 값보다 큰' 점수만 남긴다(같은 값은 제외). 아무도 없으면 빈 표.
    # 0.2보다 큰 선수만: 2025는 B(0.3)뿐, 2026은 Y(0.25)뿐
    result = top_undervalued(make_table(), "batter_score", n=10, min_score=0.2)
    assert list(result["player_id"]) == ["B", "Y"]
    assert len(top_undervalued(make_table(), "batter_score", min_score=1.0)) == 0


def test_n_zero_gives_empty_and_negative_n_is_rejected():
    # n이 0이면 빈 표, 음수면 오류. 잘못된 인자를 조용히 넘기지 않는다.
    assert len(top_undervalued(make_table(), "batter_score", n=0)) == 0
    with pytest.raises(ValueError, match="n"):
        top_undervalued(make_table(), "batter_score", n=-1)


def test_input_not_modified_and_columns_checked():
    # 원본 표는 그대로, 필요한 열이 없거나 rank 열이 이미 있으면 오류.
    table = make_table()
    before = table.copy()
    top_undervalued(table, "batter_score")
    pd.testing.assert_frame_equal(table, before)
    with pytest.raises(ValueError, match="pitcher_score"):
        top_undervalued(table, "pitcher_score")
    with pytest.raises(ValueError, match="rank"):
        top_undervalued(table.assign(rank=1), "batter_score")


def test_non_numeric_score_and_empty_table():
    # 숫자가 아닌 점수는 열 이름이 담긴 ValueError, 빈 표는 오류 없이 빈 표.
    bad = make_table().astype({"batter_score": object})
    bad.loc[0, "batter_score"] = "abc"
    with pytest.raises(ValueError, match="batter_score"):
        top_undervalued(bad, "batter_score")
    assert len(top_undervalued(make_table().iloc[0:0], "batter_score")) == 0


def test_pitcher_score_column_works_the_same():
    # 점수 열 이름만 바꾸면 투수(pitcher_score)에도 같은 규칙이 적용된다.
    table = pd.DataFrame(
        {
            "season": [2025, 2025],
            "player_id": ["P1", "P2"],
            "pitcher_score": [-0.5, 1.2],
        }
    )
    result = top_undervalued(table, "pitcher_score", n=1)
    assert list(result["player_id"]) == ["P2"]
