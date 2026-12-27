import re
from pathlib import Path

from moneyball import season_table, undervalue

SCHEMA = Path(__file__).parent.parent / "db" / "migrations" / "0001_init.sql"
NOT_COLUMNS = ("primary", "foreign", "check", "unique", "constraint")


def table_columns(sql: str, table: str) -> list[str]:
    """CREATE TABLE <table> ( ... ); 안의 열 이름을 순서대로 돌려준다."""
    block = re.search(rf"CREATE TABLE {table} \((.*?)\n\);", sql, re.DOTALL)
    assert block, f"{table} 테이블 정의를 찾지 못했습니다"
    names = []
    for line in block.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("--"):
            continue
        word = line.split()[0]
        if word.lower() not in NOT_COLUMNS:
            names.append(word)
    return names


def sql() -> str:
    return SCHEMA.read_text(encoding="utf-8")


def test_batter_seasons_columns_match_code_inputs():
    # 코드가 읽는 입력 열(필수 열 + 선택 열 타석·타점)이 모두 있고, 그 밖의 열은 없어야 한다
    expected = set(season_table.BATTER_INPUT_COLUMNS) | {
        "plate_appearances",
        "runs_batted_in",
    }
    assert set(table_columns(sql(), "batter_seasons")) == expected


def test_pitcher_seasons_columns_match_code_inputs():
    assert set(table_columns(sql(), "pitcher_seasons")) == set(
        season_table.PITCHER_INPUT_COLUMNS
    )


def test_batter_scores_columns_match_code_outputs():
    # 키(season, player_id) + 지표 열 + 점수 열 + 계산 시각
    expected = (
        {"season", "player_id", "computed_at"}
        | set(season_table.BATTER_OUTPUT_COLUMNS)
        | set(undervalue.BATTER_SCORE_OUTPUT_COLUMNS)
    )
    assert set(table_columns(sql(), "batter_scores")) == expected


def test_pitcher_scores_columns_match_code_outputs():
    expected = (
        {"season", "player_id", "computed_at"}
        | set(season_table.PITCHER_OUTPUT_COLUMNS)
        | set(undervalue.PITCHER_SCORE_OUTPUT_COLUMNS)
    )
    assert set(table_columns(sql(), "pitcher_scores")) == expected


def test_every_table_has_a_season_player_key():
    # 한 줄 = 선수 한 명의 한 시즌. 기본키가 (season, player_id)여야 중복 줄이 못 들어온다
    text = sql()
    for table in (
        "batter_seasons",
        "pitcher_seasons",
        "batter_scores",
        "pitcher_scores",
    ):
        block = re.search(rf"CREATE TABLE {table} \((.*?)\n\);", text, re.DOTALL).group(
            1
        )
        assert "PRIMARY KEY (season, player_id)" in block, table
