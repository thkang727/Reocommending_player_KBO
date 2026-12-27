-- 머니볼 선수 추천: 초기 스키마 초안 (PostgreSQL)
--
-- 이 파일은 초안이다. 실제 PostgreSQL에서 실행해 보지 않았다(이 환경에 DB가 없음).
-- 열 이름은 파이썬 코드(src/moneyball/season_table.py, undervalue.py)와 같고,
-- tests/test_db_schema.py가 둘이 어긋나면 실패하도록 지킨다.
--
-- 구조
--   players          선수 식별자(출처가 정해지면 이름 등을 더한다)
--   batter_seasons   타자 시즌 누적 기록 (입력)   한 줄 = 선수 한 명의 한 시즌
--   pitcher_seasons  투수 시즌 누적 기록 (입력)
--   batter_scores    타자 지표와 저평가 점수 (미리 계산한 결과, API는 이것만 읽는다)
--   pitcher_scores   투수 지표와 저평가 점수
--
-- 가정 (확인 필요)
--   - 시즌 중 팀을 옮긴 선수도 시즌 합계 한 줄로 둔다(팀별 기록은 다루지 않는다).
--   - 1군 정규시즌 기록만 넣는다. 포스트시즌과 2군은 넣지 않는다.
--   - 점수 테이블에는 최소 표본(타자 100타석, 투수 30이닝)을 채운 선수만 들어간다.
--   - 기록 열은 NULL을 허용한다(출처에 값이 없는 칸이 있다). 음수는 허용하지 않는다.

CREATE TABLE players (
    player_id text PRIMARY KEY
);

CREATE TABLE batter_seasons (
    season integer NOT NULL,
    player_id text NOT NULL REFERENCES players (player_id),
    plate_appearances integer CHECK (plate_appearances >= 0),
    runs_batted_in integer CHECK (runs_batted_in >= 0),
    at_bats integer CHECK (at_bats >= 0),
    hits integer CHECK (hits >= 0),
    total_bases integer CHECK (total_bases >= 0),
    home_runs integer CHECK (home_runs >= 0),
    walks integer CHECK (walks >= 0),
    hit_by_pitch integer CHECK (hit_by_pitch >= 0),
    sacrifice_flies integer CHECK (sacrifice_flies >= 0),
    strikeouts integer CHECK (strikeouts >= 0),
    PRIMARY KEY (season, player_id)
);

CREATE TABLE pitcher_seasons (
    season integer NOT NULL,
    player_id text NOT NULL REFERENCES players (player_id),
    -- 이닝은 "5.1", "5 1/3" 같은 문자열 그대로 둔다(숫자 5.1로 바꾸면 의미가 모호해진다).
    innings text,
    earned_runs integer CHECK (earned_runs >= 0),
    batters_faced integer CHECK (batters_faced >= 0),
    hits integer CHECK (hits >= 0),
    home_runs integer CHECK (home_runs >= 0),
    walks integer CHECK (walks >= 0),
    hit_by_pitch integer CHECK (hit_by_pitch >= 0),
    strikeouts integer CHECK (strikeouts >= 0),
    sacrifice_hits integer CHECK (sacrifice_hits >= 0),
    PRIMARY KEY (season, player_id)
);

CREATE TABLE batter_scores (
    season integer NOT NULL,
    player_id text NOT NULL,
    avg double precision,
    obp double precision,
    slg double precision,
    ops double precision,
    babip double precision,
    surface_pct double precision,
    underlying_pct double precision,
    batter_score double precision,
    computed_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (season, player_id),
    FOREIGN KEY (season, player_id) REFERENCES batter_seasons (season, player_id)
);

CREATE TABLE pitcher_scores (
    season integer NOT NULL,
    player_id text NOT NULL,
    outs integer,
    era double precision,
    k_rate double precision,
    bb_rate double precision,
    fip_constant double precision,
    fip double precision,
    era_minus_fip double precision,
    babip_against double precision,
    pitcher_score double precision,
    computed_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (season, player_id),
    FOREIGN KEY (season, player_id) REFERENCES pitcher_seasons (season, player_id)
);

-- 시즌별 상위 N명 조회(저평가 점수가 큰 순서)를 빠르게 하기 위한 색인
CREATE INDEX batter_scores_by_score ON batter_scores (season, batter_score DESC);
CREATE INDEX pitcher_scores_by_score ON pitcher_scores (season, pitcher_score DESC);
