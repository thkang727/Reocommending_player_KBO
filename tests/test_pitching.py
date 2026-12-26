import pytest

from moneyball.pitching import (
    babip_against,
    era,
    era_minus_fip,
    fip,
    fip_constant,
    ip_to_outs,
    strikeout_rate,
    walk_rate,
)

# 가상의 리그 합계: 900이닝(2700아웃), ER 400, HR 80, BB 300, HBP 40, SO 700
# 리그 ERA = 9 * 400 / 900 = 4.0
# 가중합 = 13*80 + 3*(300+40) - 2*700 = 1040 + 1020 - 1400 = 660
# FIP 상수 = 4.0 - 660/900 = 4.0 - 0.7333... = 3.2666...
LEAGUE = (400, 80, 300, 40, 700, 2700)
CONSTANT = 4.0 - 660 / 900

# 가상의 투수: 180이닝(540아웃), ER 90, TBF 750, H 170, HR 15, BB 50, HBP 5, SO 160, SH 8


@pytest.mark.parametrize(
    ("text", "outs"),
    [("5", 15), ("5.0", 15), ("5.1", 16), ("5.2", 17), ("5 1/3", 16), ("2/3", 2)],
)
def test_ip_to_outs(text, outs):
    assert ip_to_outs(text) == outs


@pytest.mark.parametrize("text", ["5.3", "5 3/3", "abc", "-1"])
def test_ip_to_outs_rejects_bad_format(text):
    with pytest.raises(ValueError):
        ip_to_outs(text)


@pytest.mark.parametrize("value", [5.1, 5, 16])
def test_ip_to_outs_rejects_non_string(value):
    # float 5.1은 "5와 1/3이닝"인지 소수 5.1인지 알 수 없어서 거부한다
    with pytest.raises(TypeError):
        ip_to_outs(value)


def test_ip_to_outs_ignores_surrounding_spaces():
    assert ip_to_outs(" 5 1/3 ") == 16


def test_contradictory_records_return_none():
    # TBF 10인데 BB 5 + HBP 0 + SH 0 + SO 10 + HR 0: 분모 = 10 - 5 - 0 - 0 - 10 - 0 = -5
    assert babip_against(3, 0, 10, 5, 0, 0, 10) is None
    # 음수 아웃카운트 같은 불가능한 입력
    assert era(3, -3) is None


@pytest.mark.parametrize("text", [None, "", "-"])
def test_ip_to_outs_missing(text):
    assert ip_to_outs(text) is None


def test_era():
    # 9 * 90 / 180 = 4.5
    assert era(90, 540) == pytest.approx(4.5)


def test_strikeout_and_walk_rate():
    # 160 / 750, 50 / 750
    assert strikeout_rate(160, 750) == pytest.approx(160 / 750)
    assert walk_rate(50, 750) == pytest.approx(50 / 750)


def test_fip_constant():
    assert fip_constant(*LEAGUE) == pytest.approx(CONSTANT)


def test_league_fip_equals_league_era():
    # 리그 합계에 자기 상수를 쓰면 정의상 FIP = ERA = 4.0
    assert fip(80, 300, 40, 700, 2700, fip_constant(*LEAGUE)) == pytest.approx(4.0)


def test_fip_and_era_minus_fip():
    # 가중합 = 13*15 + 3*(50+5) - 2*160 = 195 + 165 - 320 = 40
    # FIP = 40/180 + 3.2666... = 0.2222... + 3.2666... = 3.4888...
    value = fip(15, 50, 5, 160, 540, CONSTANT)
    assert value == pytest.approx(40 / 180 + CONSTANT)
    # ERA - FIP = 4.5 - 3.4888... = 1.0111...
    assert era_minus_fip(4.5, value) == pytest.approx(1.011111, abs=1e-6)


def test_babip_against():
    # 분모 = 750 - 50 - 5 - 8 - 160 - 15 = 512, 분자 = 170 - 15 = 155
    assert babip_against(170, 15, 750, 50, 5, 8, 160) == pytest.approx(155 / 512)


def test_zero_denominator_returns_none():
    # 아웃을 하나도 못 잡고 자책점만 있는 경우
    assert era(3, 0) is None
    assert strikeout_rate(0, 0) is None
    assert walk_rate(0, 0) is None
    assert fip(1, 0, 0, 0, 0, CONSTANT) is None
    assert fip_constant(0, 0, 0, 0, 0, 0) is None
    # 타자 1명을 삼진: 인플레이 타구 0개
    assert babip_against(0, 0, 1, 0, 0, 0, 1) is None


def test_missing_input_returns_none():
    assert era(None, 540) is None
    assert strikeout_rate(160, None) is None
    assert walk_rate(None, 750) is None
    assert fip(15, 50, 5, 160, 540, None) is None
    assert fip_constant(400, 80, 300, None, 700, 2700) is None
    assert era_minus_fip(None, 3.0) is None
    assert babip_against(170, 15, 750, 50, 5, None, 160) is None
