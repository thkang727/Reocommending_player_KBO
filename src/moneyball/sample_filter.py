"""순위 대상에서 표본이 너무 작은 선수를 거르는 함수.

이 모듈의 역할
    출루율, 삼진율 같은 비율 지표는 타석이나 이닝이 적으면 극단값이 나온다
    (2타석 2볼넷이면 OBP 1.000). 그래서 저평가 순위를 만들기 전에 최소 타석·이닝을
    채운 선수만 남긴다.

기준 (사용자가 2026-12-27에 정함)
    - 타자: 100타석 이상
    - 투수: 30이닝 이상 (= 90아웃카운트)
    - 범위: 1군 정규시즌, 시즌 단위(한 시즌의 기록 한 줄마다 따로 따진다)
    기준값은 함수 인자라서 지난 시즌 검증 때 바꿔 가며 비교할 수 있다.

사용 순서
    1. add_pitcher_metrics(season_table.py)로 지표를 먼저 붙인다.
       FIP 상수는 그 시즌 리그 전체 투수로 계산해야 하므로, 거르는 것은 반드시 그 뒤에 한다.
    2. 이 모듈의 함수로 거른다.

경계 규칙
    - 기준과 같은 값(정확히 100타석, 90아웃)은 통과한다(이상).
    - 타석(plate_appearances)이나 아웃카운트(outs)가 비어 있으면 표본 크기를 알 수 없으므로
      제외한다.
    - 입력 표는 바꾸지 않고, 걸러낸 새 표를 돌려준다. 행 번호(index)는 그대로 둔다.
"""

import pandas as pd

MIN_PLATE_APPEARANCES = 100
MIN_INNINGS = 30
MIN_OUTS = MIN_INNINGS * 3  # 이닝 = 아웃카운트 / 3


def _numbers(table: pd.DataFrame, column: str) -> pd.Series:
    """열이 있는지 확인하고 숫자로 읽는다. 빈 값(None, NaN, pd.NA)은 NaN이 된다.

    숫자로 바꿀 수 없는 값(예: "abc")이 있으면 ValueError로 알린다. 문자열 열을 그대로 비교하면
    "'>=' not supported between 'str' and 'int'" 같은 알아보기 어려운 오류가 나기 때문이다.
    """
    if column not in table.columns:
        raise ValueError(f"필요한 열이 없습니다: {column}")
    try:
        return pd.to_numeric(table[column], errors="raise")
    except (ValueError, TypeError) as error:
        raise ValueError(f"{column} 열에 숫자가 아닌 값이 있습니다: {error}") from error


def qualified_batters(
    table: pd.DataFrame, min_plate_appearances: int = MIN_PLATE_APPEARANCES
) -> pd.DataFrame:
    """타석(plate_appearances 열)이 기준 이상인 타자만 남긴다.

    타석은 타수 + 볼넷 + 사구 + 희생플라이 + 희생번트(+타격방해)로, 기록 표에 따로 있는 값을
    그대로 쓴다. 이 값은 지표 계산에는 쓰이지 않아 add_batter_metrics의 필수 열이 아니다.
    """
    keep = _numbers(table, "plate_appearances").ge(min_plate_appearances)
    return table[keep].copy()


def qualified_pitchers(table: pd.DataFrame, min_outs: int = MIN_OUTS) -> pd.DataFrame:
    """아웃카운트(outs 열)가 기준 이상인 투수만 남긴다. 기본은 30이닝 = 90아웃.

    outs 열은 add_pitcher_metrics가 이닝 문자열("30.1" 등)에서 만든다.
    """
    keep = _numbers(table, "outs").ge(min_outs)
    return table[keep].copy()
