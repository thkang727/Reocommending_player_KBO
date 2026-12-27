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
    # 이닝 표기 여러 가지가 같은 아웃카운트가 되는지 확인한다. (5.1과 5 1/3은 둘 다 16아웃 = 5이닝 1아웃)
    assert ip_to_outs(text) == outs


@pytest.mark.parametrize("text", ["5.3", "5 3/3", "abc", "-1"])
def test_ip_to_outs_rejects_bad_format(text):
    # 형식이 틀린 이닝(.3 이상, 글자, 음수)은 조용히 넘기지 않고 ValueError로 알린다.
    with pytest.raises(ValueError):
        ip_to_outs(text)


@pytest.mark.parametrize("value", [5.1, 5, 16])
def test_ip_to_outs_rejects_non_string(value):
    # 숫자로 들어온 이닝은 해석이 둘로 갈려 TypeError. 이닝은 항상 문자열로 받는다.
    # float 5.1은 "5와 1/3이닝"인지 소수 5.1인지 알 수 없어서 거부한다
    with pytest.raises(TypeError):
        ip_to_outs(value)


def test_ip_to_outs_ignores_surrounding_spaces():
    # CSV에서 앞뒤 공백이 붙어 와도 같은 값으로 읽는다.
    assert ip_to_outs(" 5 1/3 ") == 16


def test_contradictory_records_return_none():
    # 기록끼리 모순되어 분모가 0 이하가 되면 None. (음수 비율이 조용히 쓰이는 것을 막는다)
    # TBF 10인데 BB 5 + HBP 0 + SH 0 + SO 10 + HR 0: 분모 = 10 - 5 - 0 - 0 - 10 - 0 = -5
    assert babip_against(3, 0, 10, 5, 0, 0, 10) is None
    # 음수 아웃카운트 같은 불가능한 입력
    assert era(3, -3) is None


@pytest.mark.parametrize("text", [None, "", "-"])
def test_ip_to_outs_missing(text):
    # 빈 칸 표기(None, 빈 문자열, "-")는 오류가 아니라 '기록 없음'(None)으로 본다.
    assert ip_to_outs(text) is None


def test_era():
    # ERA = 27 * ER / 아웃카운트 (= 9 * ER / 이닝). 이닝 대신 아웃카운트로 계산하는 식을 확인한다.
    # 9 * 90 / 180 = 4.5
    assert era(90, 540) == pytest.approx(4.5)


def test_strikeout_and_walk_rate():
    # K%와 BB%는 이닝이 아니라 상대한 타자 수(TBF)로 나눈다.
    # 160 / 750, 50 / 750
    assert strikeout_rate(160, 750) == pytest.approx(160 / 750)
    assert walk_rate(50, 750) == pytest.approx(50 / 750)


def test_fip_constant():
    # FIP 상수 = 리그 ERA - FIP 본체. 리그 합계로 계산한 값이 손계산과 같은지 확인한다.
    assert fip_constant(*LEAGUE) == pytest.approx(CONSTANT)


def test_league_fip_equals_league_era():
    # FIP 상수가 맞는지 확인하는 불변식: 리그 전체의 FIP는 정의상 리그 ERA와 같다.
    # 리그 합계에 자기 상수를 쓰면 정의상 FIP = ERA = 4.0
    assert fip(80, 300, 40, 700, 2700, fip_constant(*LEAGUE)) == pytest.approx(4.0)


def test_fip_and_era_minus_fip():
    # FIP와 ERA-FIP(양수면 ERA가 FIP보다 나빠 운이 나빴다는 뜻)를 손계산 값과 비교한다.
    # 가중합 = 13*15 + 3*(50+5) - 2*160 = 195 + 165 - 320 = 40
    # FIP = 40/180 + 3.2666... = 0.2222... + 3.2666... = 3.4888...
    value = fip(15, 50, 5, 160, 540, CONSTANT)
    assert value == pytest.approx(40 / 180 + CONSTANT)
    # ERA - FIP = 4.5 - 3.4888... = 1.0111...
    assert era_minus_fip(4.5, value) == pytest.approx(1.011111, abs=1e-6)


def test_babip_against():
    # 피BABIP = (H-HR) / (TBF-BB-HBP-SH-SO-HR). 인플레이 타구 수가 분모다.
    # 분모 = 750 - 50 - 5 - 8 - 160 - 15 = 512, 분자 = 170 - 15 = 155
    assert babip_against(170, 15, 750, 50, 5, 8, 160) == pytest.approx(155 / 512)


def test_zero_denominator_returns_none():
    # 분모가 0인 경우(아웃 0, 타자 0, 인플레이 타구 0)는 None.
    # 아웃을 하나도 못 잡고 자책점만 있는 경우
    assert era(3, 0) is None
    assert strikeout_rate(0, 0) is None
    assert walk_rate(0, 0) is None
    assert fip(1, 0, 0, 0, 0, CONSTANT) is None
    assert fip_constant(0, 0, 0, 0, 0, 0) is None
    # 타자 1명을 삼진: 인플레이 타구 0개
    assert babip_against(0, 0, 1, 0, 0, 0, 1) is None


def test_missing_input_returns_none():
    # 입력에 None이 하나라도 있으면 어떤 지표 함수든 None.
    assert era(None, 540) is None
    assert strikeout_rate(160, None) is None
    assert walk_rate(None, 750) is None
    assert fip(15, 50, 5, 160, 540, None) is None
    assert fip_constant(400, 80, 300, None, 700, 2700) is None
    assert era_minus_fip(None, 3.0) is None
    assert babip_against(170, 15, 750, 50, 5, None, 160) is None
