"""타자 지표: 입출력 없는 순수 함수.

모든 함수는 분모가 0이거나 입력이 결측(None)이면 None을 돌려준다. 반올림하지 않는다.
"""


def _ratio(numerator: float, denominator: float) -> float | None:
    return None if denominator == 0 else numerator / denominator


def on_base_percentage(
    hits: int | None,
    walks: int | None,
    hit_by_pitch: int | None,
    at_bats: int | None,
    sacrifice_flies: int | None,
) -> float | None:
    """OBP = (H + BB + HBP) / (AB + BB + HBP + SF). walks는 고의4구를 포함한다."""
    if None in (hits, walks, hit_by_pitch, at_bats, sacrifice_flies):
        return None
    return _ratio(
        hits + walks + hit_by_pitch,
        at_bats + walks + hit_by_pitch + sacrifice_flies,
    )


def slugging_percentage(total_bases: int | None, at_bats: int | None) -> float | None:
    """SLG = TB / AB."""
    if None in (total_bases, at_bats):
        return None
    return _ratio(total_bases, at_bats)


def ops(obp: float | None, slg: float | None) -> float | None:
    """OPS = OBP + SLG. 둘 중 하나라도 None이면 None."""
    if None in (obp, slg):
        return None
    return obp + slg


def babip(
    hits: int | None,
    home_runs: int | None,
    at_bats: int | None,
    strikeouts: int | None,
    sacrifice_flies: int | None,
) -> float | None:
    """BABIP = (H - HR) / (AB - SO - HR + SF)."""
    if None in (hits, home_runs, at_bats, strikeouts, sacrifice_flies):
        return None
    return _ratio(hits - home_runs, at_bats - strikeouts - home_runs + sacrifice_flies)
