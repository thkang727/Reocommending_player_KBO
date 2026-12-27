import pytest

from moneyball.batting import (
    babip,
    batting_average,
    on_base_percentage,
    ops,
    slugging_percentage,
)

# 가상의 타자: AB 400, H 100 (2B 20, 3B 2, HR 10), BB 60, HBP 5, SF 5, SO 80
# TB = 1루타 68 + 2루타 20*2 + 3루타 2*3 + 홈런 10*4 = 68 + 40 + 6 + 40 = 154


def test_on_base_percentage():
    # (100 + 60 + 5) / (400 + 60 + 5 + 5) = 165 / 470
    assert on_base_percentage(100, 60, 5, 400, 5) == pytest.approx(165 / 470)


def test_slugging_percentage():
    # 154 / 400 = 0.385
    assert slugging_percentage(154, 400) == pytest.approx(0.385)


def test_ops():
    # 165/470 + 0.385 = 0.351063... + 0.385 = 0.736063...
    assert ops(165 / 470, 0.385) == pytest.approx(0.7360638, abs=1e-6)


def test_babip():
    # (100 - 10) / (400 - 80 - 10 + 5) = 90 / 315 = 2 / 7
    assert babip(100, 10, 400, 80, 5) == pytest.approx(2 / 7)


def test_walk_only_batter_has_obp_but_no_slg_or_ops():
    # 타석 2번 모두 볼넷: OBP = 2 / 2 = 1.0, AB가 0이라 SLG와 OPS는 없음
    obp = on_base_percentage(0, 2, 0, 0, 0)
    slg = slugging_percentage(0, 0)
    assert obp == 1.0
    assert slg is None
    assert ops(obp, slg) is None


def test_zero_denominator_returns_none():
    assert on_base_percentage(0, 0, 0, 0, 0) is None
    # 타수 3, 삼진 3: 인플레이 타구 0개
    assert babip(0, 0, 3, 3, 0) is None


def test_contradictory_records_return_none():
    # 타수 10인데 삼진 30: 분모 = 10 - 30 - 0 + 0 = -20 (음수). 음수 비율 대신 None
    assert babip(5, 0, 10, 30, 0) is None
    # 타수 -5 같은 불가능한 입력: 분모 = -5 + 1 + 0 + 0 = -4. None
    assert on_base_percentage(0, 1, 0, -5, 0) is None


@pytest.mark.parametrize("index", range(5))
def test_missing_input_returns_none(index):
    obp_args = [100, 60, 5, 400, 5]
    babip_args = [100, 10, 400, 80, 5]
    obp_args[index] = None
    babip_args[index] = None
    assert on_base_percentage(*obp_args) is None
    assert babip(*babip_args) is None


def test_missing_slg_or_ops_input_returns_none():
    assert slugging_percentage(None, 400) is None
    assert slugging_percentage(154, None) is None
    assert ops(None, 0.4) is None
    assert ops(0.3, None) is None


def test_batting_average():
    # AVG = H / AB = 100 / 400 = 0.25
    assert batting_average(100, 400) == pytest.approx(0.25)


def test_batting_average_edge_cases():
    assert batting_average(0, 400) == 0.0  # 무안타는 0이지 None이 아니다
    assert batting_average(0, 0) is None  # 타수 0: 계산할 수 없다
    assert batting_average(None, 400) is None
    assert batting_average(100, None) is None
    assert batting_average(10, -1) is None  # 모순된 기록
