from pathlib import Path

import pandas as pd
import pytest

from moneyball import pitching
from moneyball.season_table import (
    add_batter_metrics,
    add_pitcher_metrics,
    load_batter_table,
    load_pitcher_table,
)

# 이 파일의 표(tests/data/*.csv)는 직접 만든 가상 값이다. 실제 KBO 기록이 아니다.
DATA = Path(__file__).parent / "data"


@pytest.fixture
def batters():
    return add_batter_metrics(load_batter_table(DATA / "batters_sample.csv"))


@pytest.fixture
def pitchers():
    return add_pitcher_metrics(load_pitcher_table(DATA / "pitchers_sample.csv"))


def row(table, player_id):
    return table[table["player_id"] == player_id].iloc[0]


# ---------- 타자 ----------


def test_batter_metrics_match_hand_calculation(batters):
    # B001: AB 400, H 100, TB 154, HR 10, BB 60, HBP 5, SF 5, SO 80 (tests/test_batting.py와 같은 선수)
    b001 = row(batters, "B001")
    assert b001["avg"] == pytest.approx(0.25)  # 100 / 400
    assert b001["obp"] == pytest.approx(165 / 470)  # (100+60+5) / (400+60+5+5)
    assert b001["slg"] == pytest.approx(0.385)  # 154 / 400
    assert b001["ops"] == pytest.approx(165 / 470 + 0.385)
    assert b001["babip"] == pytest.approx(2 / 7)  # (100-10) / (400-80-10+5) = 90/315


def test_batter_missing_hits_gives_nan_only_where_needed(batters):
    # B002는 안타(hits) 칸이 비어 있다. 안타가 필요한 OBP, OPS, BABIP는 NaN,
    # 루타와 타수만 쓰는 SLG는 계산된다: 120 / 300 = 0.4
    b002 = row(batters, "B002")
    assert b002["slg"] == pytest.approx(0.4)
    assert pd.isna(b002["obp"])
    assert pd.isna(b002["ops"])
    assert pd.isna(b002["babip"])


def test_batter_walk_only_player(batters):
    # B003: 타수 0, 볼넷 2. OBP = 2/2 = 1.0, SLG는 타수 0이라 NaN, 그래서 OPS도 NaN,
    # BABIP 분모 = 0 - 0 - 0 + 0 = 0이라 NaN
    b003 = row(batters, "B003")
    assert b003["obp"] == 1.0
    assert pd.isna(b003["slg"])
    assert pd.isna(b003["ops"])
    assert pd.isna(b003["babip"])


@pytest.mark.parametrize("missing", [None, float("nan"), pd.NA])
def test_batter_missing_value_kinds_are_all_handled(missing):
    # None, NaN, pd.NA 어느 것이어도 오류 없이 NaN이 된다 (pd.NA는 비교 연산에서 오류를 낸다)
    table = pd.DataFrame(
        {
            "season": [2025],
            "player_id": ["B001"],
            "at_bats": [400],
            "hits": [missing],
            "total_bases": [154],
            "home_runs": [10],
            "walks": [60],
            "hit_by_pitch": [5],
            "sacrifice_flies": [5],
            "strikeouts": [80],
        },
        dtype=object,
    )
    result = add_batter_metrics(table)
    assert pd.isna(result.loc[0, "obp"])
    assert result.loc[0, "slg"] == pytest.approx(0.385)


def test_input_table_is_not_modified():
    # 지표를 붙인 뒤에도 입력 표에는 새 열이 생기지 않는다. (원본을 바꾸지 않는다)
    table = load_batter_table(DATA / "batters_sample.csv")
    columns_before = list(table.columns)
    add_batter_metrics(table)
    assert list(table.columns) == columns_before


def test_missing_column_is_reported():
    # 필요한 열이 없으면 어느 열인지 알려 주는 ValueError.
    table = load_batter_table(DATA / "batters_sample.csv").drop(columns=["hits"])
    with pytest.raises(ValueError, match="hits"):
        add_batter_metrics(table)


def test_existing_output_column_is_not_overwritten():
    # 이미 있는 열 이름(obp)을 조용히 덮어쓰지 않고 오류로 알린다.
    table = load_batter_table(DATA / "batters_sample.csv")
    table["obp"] = 0.0
    with pytest.raises(ValueError, match="obp"):
        add_batter_metrics(table)


def test_non_integer_count_is_rejected():
    # 안타 100.5처럼 정수가 아닌 횟수는 반올림하지 않고 ValueError.
    table = load_batter_table(DATA / "batters_sample.csv").astype({"hits": object})
    table.loc[0, "hits"] = 100.5
    with pytest.raises(ValueError):
        add_batter_metrics(table)


def test_csv_without_required_column_is_rejected(tmp_path):
    # CSV에 필요한 열이 없으면 읽는 단계에서 바로 알린다.
    path = tmp_path / "bad.csv"
    path.write_text("season,player_id\n2025,B001\n", encoding="utf-8")
    with pytest.raises(ValueError, match="at_bats"):
        load_batter_table(path)


# ---------- 투수 ----------


def test_pitcher_innings_formats_are_read_as_text(pitchers):
    # "180"=540아웃, "120.2"=362, "100 1/3"=301, "50.1"=151, "-"=기록 없음, "5.1"=16
    outs = dict(zip(pitchers["player_id"], pitchers["outs"], strict=True))
    assert outs["P001"] == 540
    assert outs["P002"] == 362
    assert outs["P101"] == 301
    assert outs["P102"] == 151
    assert pd.isna(outs["P201"])
    assert outs["P202"] == 16


def test_fip_constant_is_computed_per_season(pitchers):
    # 2025 리그 합계: ER 90+60+50=200, HR 15+12+9=36, BB 50+40+30=120, HBP 5+4+3=12,
    #   SO 160+100+60=320, 아웃 540+362+270=1172
    #   리그 ERA = 27*200/1172, FIP 본체 = 3*(13*36 + 3*(120+12) - 2*320)/1172
    #   = 3*(468 + 396 - 640)/1172 = 3*224/1172 = 672/1172
    #   상수 = (5400 - 672) / 1172 = 4728/1172
    assert row(pitchers, "P001")["fip_constant"] == pytest.approx(4728 / 1172)
    # 2026 리그 합계: ER 60, HR 15, BB 30+15=45, HBP 2+1=3, SO 130, 아웃 301+151=452
    #   FIP 본체 = 3*(13*15 + 3*(45+3) - 2*130)/452 = 3*(195 + 144 - 260)/452 = 237/452
    #   상수 = (27*60 - 237) / 452 = 1383/452
    assert row(pitchers, "P101")["fip_constant"] == pytest.approx(1383 / 452)
    assert 4728 / 1172 != pytest.approx(1383 / 452)


def test_season_with_a_missing_value_has_no_fip_constant(pitchers):
    # 2027의 P201은 이닝이 "-"라서 그 시즌 리그 합계를 믿을 수 없다. 상수와 FIP 모두 NaN
    for player_id in ("P201", "P202"):
        assert pd.isna(row(pitchers, player_id)["fip_constant"])
        assert pd.isna(row(pitchers, player_id)["fip"])


@pytest.mark.parametrize("season", [2025, 2026])
def test_league_fip_equals_league_era_in_each_season(season):
    # 그 시즌 리그 합계로 계산한 FIP는 정의상 리그 ERA와 같아야 한다
    table = add_pitcher_metrics(load_pitcher_table(DATA / "pitchers_sample.csv"))
    league = table[table["season"] == season]
    outs = int(league["outs"].sum())
    totals = {
        c: int(league[c].sum())
        for c in ("earned_runs", "home_runs", "walks", "hit_by_pitch", "strikeouts")
    }
    constant = league["fip_constant"].iloc[0]
    league_fip = pitching.fip(
        totals["home_runs"],
        totals["walks"],
        totals["hit_by_pitch"],
        totals["strikeouts"],
        outs,
        constant,
    )
    assert league_fip == pytest.approx(pitching.era(totals["earned_runs"], outs))


def test_pitcher_metrics_match_hand_calculation(pitchers):
    # P001: 540아웃, ER 90, TBF 750, H 170, HR 15, BB 50, HBP 5, SO 160, SH 8
    p001 = row(pitchers, "P001")
    assert p001["era"] == pytest.approx(4.5)  # 27*90/540
    assert p001["k_rate"] == pytest.approx(160 / 750)
    assert p001["bb_rate"] == pytest.approx(50 / 750)
    # FIP 본체 = 3*(13*15 + 3*55 - 2*160)/540 = 3*40/540 = 120/540
    expected_fip = 120 / 540 + 4728 / 1172
    assert p001["fip"] == pytest.approx(expected_fip)
    assert p001["era_minus_fip"] == pytest.approx(4.5 - expected_fip)
    # 피BABIP = (170-15) / (750-50-5-8-160-15) = 155/512
    assert p001["babip_against"] == pytest.approx(155 / 512)


def test_pitcher_missing_value_only_hurts_what_needs_it(pitchers):
    # P002는 희생번트(SH) 칸이 비어 있다: 피BABIP만 NaN, ERA와 K%는 계산된다.
    # SH는 FIP 상수에 쓰이지 않으므로 2025 상수도 그대로다.
    p002 = row(pitchers, "P002")
    assert pd.isna(p002["babip_against"])
    assert p002["era"] == pytest.approx(27 * 60 / 362)
    assert p002["k_rate"] == pytest.approx(100 / 520)
    assert p002["fip_constant"] == pytest.approx(4728 / 1172)


def test_pitcher_without_innings_still_gets_rates(pitchers):
    # P201: 이닝이 "-". ERA는 NaN, 상대 타자 수로 나누는 비율은 계산된다.
    p201 = row(pitchers, "P201")
    assert pd.isna(p201["era"])
    assert p201["k_rate"] == pytest.approx(0.2)  # 20/100
    assert p201["bb_rate"] == pytest.approx(0.1)  # 10/100
    # 피BABIP = (30-3) / (100-10-1-1-20-3) = 27/65
    assert p201["babip_against"] == pytest.approx(27 / 65)
    # P202: "5.1" = 16아웃, ERA = 27*2/16 = 3.375, 피BABIP = 5 / (25-2-0-0-5-1) = 5/17
    p202 = row(pitchers, "P202")
    assert p202["era"] == pytest.approx(3.375)
    assert p202["babip_against"] == pytest.approx(5 / 17)


def test_float_innings_are_rejected():
    # 이닝을 숫자(5.1)로 넣으면 표 계산 단계에서도 TypeError로 막는다.
    # 표를 직접 만들 때 이닝을 숫자 5.1로 넣으면 5이닝 1아웃인지 알 수 없어 오류로 알린다
    table = load_pitcher_table(DATA / "pitchers_sample.csv").astype({"innings": object})
    table.loc[0, "innings"] = 5.1
    with pytest.raises(TypeError):
        add_pitcher_metrics(table)
