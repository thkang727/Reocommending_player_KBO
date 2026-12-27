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
    # OBP = (H+BB+HBP) / (AB+BB+HBP+SF). 위 가상 타자의 손계산 값과 비교한다.
    # (100 + 60 + 5) / (400 + 60 + 5 + 5) = 165 / 470
    assert on_base_percentage(100, 60, 5, 400, 5) == pytest.approx(165 / 470)


def test_slugging_percentage():
    # SLG = TB / AB. 루타는 1루타 + 2*2루타 + 3*3루타 + 4*홈런이다.
    # 154 / 400 = 0.385
    assert slugging_percentage(154, 400) == pytest.approx(0.385)


def test_ops():
    # OPS는 정수 기록이 아니라 이미 계산한 OBP와 SLG를 받아 더하기만 한다.
    # 165/470 + 0.385 = 0.351063... + 0.385 = 0.736063...
    assert ops(165 / 470, 0.385) == pytest.approx(0.7360638, abs=1e-6)


def test_babip():
    # BABIP = (H-HR) / (AB-SO-HR+SF). 홈런과 삼진은 인플레이 타구가 아니라서 뺀다.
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
    # 분모가 0이면 ZeroDivisionError 대신 None(계산 불가)을 돌려준다.
    assert on_base_percentage(0, 0, 0, 0, 0) is None
    # 타수 3, 삼진 3: 인플레이 타구 0개
    assert babip(0, 0, 3, 3, 0) is None


def test_contradictory_records_return_none():
    # 기록끼리 모순되어 분모가 음수가 되면 음수 비율을 돌려주지 않고 None. (틀린 값이 조용히 쓰이는 것을 막는다)
    # 타수 10인데 삼진 30: 분모 = 10 - 30 - 0 + 0 = -20 (음수). 음수 비율 대신 None
    assert babip(5, 0, 10, 30, 0) is None
    # 타수 -5 같은 불가능한 입력: 분모 = -5 + 1 + 0 + 0 = -4. None
    assert on_base_percentage(0, 1, 0, -5, 0) is None


@pytest.mark.parametrize("index", range(5))
def test_missing_input_returns_none(index):
    # 다섯 인자 중 어느 하나(index 위치)가 None이어도 OBP와 BABIP는 모두 None이다.
    obp_args = [100, 60, 5, 400, 5]
    babip_args = [100, 10, 400, 80, 5]
    obp_args[index] = None
    babip_args[index] = None
    assert on_base_percentage(*obp_args) is None
    assert babip(*babip_args) is None


def test_missing_slg_or_ops_input_returns_none():
    # SLG와 OPS도 입력에 None이 하나라도 있으면 None이다.
    assert slugging_percentage(None, 400) is None
    assert slugging_percentage(154, None) is None
    assert ops(None, 0.4) is None
    assert ops(0.3, None) is None


def test_batting_average():
    # AVG = H / AB = 100 / 400 = 0.25
    assert batting_average(100, 400) == pytest.approx(0.25)


def test_batting_average_edge_cases():
    # 무안타는 0.0, 타수 0과 결측과 모순된 입력은 None으로 구분한다.
    assert batting_average(0, 400) == 0.0  # 무안타는 0이지 None이 아니다
    assert batting_average(0, 0) is None  # 타수 0: 계산할 수 없다
    assert batting_average(None, 400) is None
    assert batting_average(100, None) is None
    assert batting_average(10, -1) is None  # 모순된 기록
