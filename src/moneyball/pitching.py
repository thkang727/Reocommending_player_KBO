"""투수 지표: 입출력 없는 순수 함수.

이닝은 오차를 피하려고 아웃카운트(outs)로 받는다. 이닝 = outs / 3.
분모가 0이거나 입력이 결측(None)이면 None을 돌려준다. 반올림하지 않는다.
walks는 고의4구를 포함한다.
"""

import re

_INNINGS = re.compile(
    r"(?P<whole>\d+)(?:\.(?P<dec>[0-2])| (?P<frac>[12])/3)?|(?P<only>[12])/3"
)


def ip_to_outs(text: str | None) -> int | None:
    """이닝 표기("5", "5.1", "5 1/3", "1/3")를 아웃카운트로 바꾼다.

    "5.1"은 5와 1/3이닝이다. 형식이 다르면 ValueError, 빈 값과 "-"는 None.
    """
    if text is None or text.strip() in ("", "-"):
        return None
    match = _INNINGS.fullmatch(text.strip())
    if match is None:
        raise ValueError(f"이닝 형식이 아닙니다: {text!r}")
    if match["only"]:
        return int(match["only"])
    return int(match["whole"]) * 3 + int(match["dec"] or match["frac"] or 0)


def _ratio(numerator: float, denominator: float) -> float | None:
    return None if denominator == 0 else numerator / denominator


def era(earned_runs: int | None, outs: int | None) -> float | None:
    """ERA = 9 * ER / IP = 27 * ER / outs."""
    if None in (earned_runs, outs):
        return None
    return _ratio(27 * earned_runs, outs)


def strikeout_rate(strikeouts: int | None, batters_faced: int | None) -> float | None:
    """K% = SO / TBF. 0~1 사이 비율."""
    if None in (strikeouts, batters_faced):
        return None
    return _ratio(strikeouts, batters_faced)


def walk_rate(walks: int | None, batters_faced: int | None) -> float | None:
    """BB% = BB / TBF. 0~1 사이 비율."""
    if None in (walks, batters_faced):
        return None
    return _ratio(walks, batters_faced)


def _fip_core(
    home_runs: int, walks: int, hit_by_pitch: int, strikeouts: int, outs: int
) -> float | None:
    """(13*HR + 3*(BB+HBP) - 2*SO) / IP."""
    weighted = 13 * home_runs + 3 * (walks + hit_by_pitch) - 2 * strikeouts
    return _ratio(3 * weighted, outs)


def fip_constant(
    league_earned_runs: int | None,
    league_home_runs: int | None,
    league_walks: int | None,
    league_hit_by_pitch: int | None,
    league_strikeouts: int | None,
    league_outs: int | None,
) -> float | None:
    """시즌별 FIP 상수 = 리그 ERA - (13*HR + 3*(BB+HBP) - 2*SO) / IP (리그 합계)."""
    values = (
        league_earned_runs,
        league_home_runs,
        league_walks,
        league_hit_by_pitch,
        league_strikeouts,
        league_outs,
    )
    if None in values:
        return None
    league_era = era(league_earned_runs, league_outs)
    core = _fip_core(
        league_home_runs,
        league_walks,
        league_hit_by_pitch,
        league_strikeouts,
        league_outs,
    )
    if league_era is None or core is None:
        return None
    return league_era - core


def fip(
    home_runs: int | None,
    walks: int | None,
    hit_by_pitch: int | None,
    strikeouts: int | None,
    outs: int | None,
    constant: float | None,
) -> float | None:
    """FIP = (13*HR + 3*(BB+HBP) - 2*SO) / IP + 상수."""
    if None in (home_runs, walks, hit_by_pitch, strikeouts, outs, constant):
        return None
    core = _fip_core(home_runs, walks, hit_by_pitch, strikeouts, outs)
    return None if core is None else core + constant


def era_minus_fip(era_value: float | None, fip_value: float | None) -> float | None:
    """ERA - FIP. 양수면 수비 무관 성적보다 ERA가 나쁘다."""
    if None in (era_value, fip_value):
        return None
    return era_value - fip_value


def babip_against(
    hits: int | None,
    home_runs: int | None,
    batters_faced: int | None,
    walks: int | None,
    hit_by_pitch: int | None,
    sacrifice_hits: int | None,
    strikeouts: int | None,
) -> float | None:
    """피BABIP = (H - HR) / (TBF - BB - HBP - SH - SO - HR).

    표준식 (H - HR) / (AB - SO - HR + SF)에 AB = TBF - BB - HBP - SH - SF를
    대입한 것이다. 타격방해는 무시한다.
    """
    values = (
        hits,
        home_runs,
        batters_faced,
        walks,
        hit_by_pitch,
        sacrifice_hits,
        strikeouts,
    )
    if None in values:
        return None
    in_play = (
        batters_faced - walks - hit_by_pitch - sacrifice_hits - strikeouts - home_runs
    )
    return _ratio(hits - home_runs, in_play)
