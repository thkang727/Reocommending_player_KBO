"""시즌별 저평가 상위 N명을 뽑는다.

이 모듈의 역할
    undervalue.py가 붙인 점수 열(batter_score 또는 pitcher_score)을 기준으로, 시즌마다
    점수가 높은(= 더 저평가인) 선수를 N명 골라 순서대로 돌려준다. 점수 계산은 하지 않는다.

사용 순서
    지표 -> 최소 표본 필터 -> 점수 -> 이 모듈. 필터를 거치지 않은 표를 넣으면 표본이 작은
    선수가 상위에 오를 수 있다.

규칙
    - 점수가 NaN인 선수는 후보에서 뺀다(기록이 비어 순위를 매길 수 없는 선수).
    - 점수가 같으면 player_id가 앞선 선수가 먼저다(실행할 때마다 결과가 같도록).
    - 점수가 0 이하인 선수도 후보에는 들어간다. "저평가인 선수만"으로 자르려면 min_score를
      쓴다(예: min_score=0.0이면 0보다 큰 선수만).
    - 순위(rank)는 시즌 안에서 1부터 매긴다. 입력 표는 바꾸지 않는다.
"""

import pandas as pd


def top_undervalued(
    table: pd.DataFrame,
    score_column: str,
    n: int = 10,
    min_score: float | None = None,
) -> pd.DataFrame:
    """시즌별로 score_column이 큰 선수 n명을 골라 rank 열을 붙여 돌려준다.

    결과는 season 오름차순, 같은 시즌 안에서는 rank 오름차순이다.
    min_score를 주면 그 값보다 큰 점수만 후보가 된다(같은 값은 제외).
    """
    if n < 0:
        raise ValueError(f"n은 0 이상이어야 합니다: {n}")
    for column in ("season", "player_id", score_column):
        if column not in table.columns:
            raise ValueError(f"필요한 열이 없습니다: {column}")
    if "rank" in table.columns:
        raise ValueError("이미 있는 열 이름이라 덮어쓰지 않습니다: rank")
    try:
        scores = pd.to_numeric(table[score_column], errors="raise").astype("float64")
    except (ValueError, TypeError) as error:
        raise ValueError(
            f"{score_column} 열에 숫자가 아닌 값이 있습니다: {error}"
        ) from error
    keep = scores.notna()
    if min_score is not None:
        keep &= scores > min_score
    candidates = table[keep].assign(_score=scores[keep])
    ordered = candidates.sort_values(
        ["season", "_score", "player_id"], ascending=[True, False, True], kind="stable"
    )
    top = ordered.groupby("season", sort=False).head(n).copy()
    top["rank"] = top.groupby("season", sort=False).cumcount() + 1
    return top.drop(columns="_score")
