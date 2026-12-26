"""투수 지표: 입출력 없는 순수 함수.

이 모듈의 역할
    투수 한 명(또는 리그 전체)의 한 시즌 누적 기록을 받아 투수 지표 하나를 계산한다.
    사이트에서 기록을 가져오는 일(수집)이나 DB 저장, 순위·점수 계산은 하지 않는다.

저평가 점수에서 쓰는 위치 (프로젝트 배경 기준)
    - K%, BB%: 삼진을 잘 잡고 볼넷을 적게 주는 투수인지 본다.
    - FIP, ERA-FIP: 수비와 운의 영향을 줄이고 투수가 직접 통제하는 결과(삼진, 볼넷,
      사구, 피홈런)만으로 계산한 평균자책점. ERA가 FIP보다 훨씬 높으면 투수의 실력보다
      운이나 수비 때문에 성적이 나빠 보인 것일 수 있다.
    - 피BABIP: 인플레이 타구가 안타가 된 비율. 리그 평균보다 크게 낮으면 운이 좋았을
      가능성이, 크게 높으면 나빴을 가능성이 있다.

공통 규칙
    - 이닝은 소수 오차를 피하려고 아웃카운트(outs)로 받는다. 이닝 = outs / 3.
      (문자열 이닝 표기는 ip_to_outs로 먼저 바꾼다.)
    - 분모가 0 이하이거나 입력 중 하나라도 결측(None)이면 None을 돌려준다.
    - 반올림하지 않는다. 소수점 자리는 화면에 보일 때 정한다.
    - 볼넷(walks)은 고의4구를 포함한 값이다.
    - 결측은 None만 처리한다. pandas의 NaN은 다루지 않는다(호출하기 전에 바꿔야 한다).
"""

import re

# 이닝 표기 3가지를 한 정규식으로 받는다 (아래 ip_to_outs 참고).
#   "5", "5.0", "5.1", "5.2" : whole(정수) + 선택적 .dec(0~2). ".3" 이상은 불가능한 표기라 거부
#   "5 1/3", "5 2/3"         : whole + 공백 + frac(1 또는 2)/3
#   "1/3", "2/3"             : 정수 없이 분수만 (only)
_INNINGS = re.compile(
    r"(?P<whole>\d+)(?:\.(?P<dec>[0-2])| (?P<frac>[12])/3)?|(?P<only>[12])/3"
)


def ip_to_outs(text: str | None) -> int | None:
    """이닝 표기를 아웃카운트(정수)로 바꾼다.

    야구의 "5.1"은 소수 5.1이 아니라 "5이닝과 아웃 1개", 즉 5와 1/3이닝이다.
    소수로 그대로 계산하면 ERA와 FIP가 틀려지므로 아웃 수로 먼저 바꾼다.

    받는 표기와 결과
        "5" 또는 "5.0" -> 15,  "5.1" 또는 "5 1/3" -> 16,
        "5.2" 또는 "5 2/3" -> 17,  "2/3" -> 2

    반환
        None: 빈 문자열, 공백, "-"(기록 없음 표시), None
        ValueError: 위 형식이 아닌 문자열. 예) "5.3"(1이닝이 되어야 하는 표기),
        "abc", "-1". 잘못된 값을 조용히 0으로 처리하지 않으려고 오류로 알린다.
        TypeError: 문자열이 아닌 값. 특히 float 5.1은 "5이닝 1아웃"인지 소수 5.1인지
        구분할 수 없어 받지 않는다. 사이트에서 읽은 문자열을 그대로 넘긴다.

    주의: 수집 사이트의 실제 이닝 표기는 아직 확인하지 않았다. "5⅓" 같은 다른
    표기가 나오면 이 함수에 추가해야 한다.
    """
    if text is None:
        return None
    if not isinstance(text, str):
        # 5.1 같은 float이 들어오면 5.1이닝(=15.3아웃)으로 잘못 읽힐 수 있어 거부한다.
        raise TypeError(f"이닝은 문자열로 받습니다: {text!r} ({type(text).__name__})")
    if text.strip() in ("", "-"):
        return None
    match = _INNINGS.fullmatch(text.strip())
    if match is None:
        raise ValueError(f"이닝 형식이 아닙니다: {text!r}")
    if match["only"]:
        # "1/3", "2/3": 정수 이닝 없이 분수만 있는 경우. 분자가 곧 아웃 수.
        return int(match["only"])
    # 정수 이닝 * 3 + 남은 아웃 (소수 자리 또는 분수 중 있는 쪽, 둘 다 없으면 0)
    return int(match["whole"]) * 3 + int(match["dec"] or match["frac"] or 0)


def _ratio(numerator: float, denominator: float) -> float | None:
    """나눗셈 도우미. 분모가 0 이하이면 None을 돌려준다.

    0은 ZeroDivisionError를 피하기 위해서다. 음수는 기록끼리 모순될 때(예: 삼진·볼넷의
    합이 상대 타자 수보다 큼) 생기는데, 이때 음수 비율을 돌려주면 틀린 값이 조용히
    쓰이므로 계산할 수 없는 값으로 취급한다.
    """
    return None if denominator <= 0 else numerator / denominator


def era(earned_runs: int | None, outs: int | None) -> float | None:
    """평균자책점(ERA): 9이닝을 던졌다면 내줄 자책점.

    ERA = 9 * ER / IP = 27 * ER / outs   (IP = outs / 3 이므로 9 / (outs/3) = 27 / outs)

    인자
        earned_runs: 자책점(ER)
        outs: 잡은 아웃카운트 (ip_to_outs로 얻는다)

    반환: 9이닝당 자책점. 아웃을 하나도 못 잡았으면(outs=0) 자책점이 있어도
    정의할 수 없으므로 None. 입력에 None이 있어도 None.
    """
    if None in (earned_runs, outs):
        return None
    return _ratio(27 * earned_runs, outs)


def strikeout_rate(strikeouts: int | None, batters_faced: int | None) -> float | None:
    """삼진율(K%): 상대한 타자 중 삼진으로 잡은 비율.

    K% = SO / TBF

    인자
        strikeouts: 삼진(SO)
        batters_faced: 상대 타자 수(TBF). 타석에 들어선 모든 타자

    이닝 대신 상대 타자 수로 나누므로 많이 출루시킨 투수도 공정하게 비교된다.
    반환: 0~1 사이 비율(0.25면 25%). TBF가 0이거나 입력에 None이 있으면 None.
    """
    if None in (strikeouts, batters_faced):
        return None
    return _ratio(strikeouts, batters_faced)


def walk_rate(walks: int | None, batters_faced: int | None) -> float | None:
    """볼넷률(BB%): 상대한 타자 중 볼넷을 내준 비율. 낮을수록 제구가 좋다.

    BB% = BB / TBF

    인자
        walks: 볼넷(BB), 고의4구 포함
        batters_faced: 상대 타자 수(TBF)

    반환: 0~1 사이 비율. TBF가 0이거나 입력에 None이 있으면 None.
    """
    if None in (walks, batters_faced):
        return None
    return _ratio(walks, batters_faced)


def _fip_core(
    home_runs: int, walks: int, hit_by_pitch: int, strikeouts: int, outs: int
) -> float | None:
    """FIP 식의 상수를 뺀 부분. fip와 fip_constant가 같은 계산을 쓰도록 한 곳에 둔다.

    core = (13*HR + 3*(BB+HBP) - 2*SO) / IP

    가중치의 뜻: 피홈런은 크게 불리하고(13), 볼넷·사구는 불리하며(3), 삼진은
    유리하다(-2). IP = outs / 3 이므로 weighted / (outs/3) = 3 * weighted / outs.
    (outs가 0이면 None)
    """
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
    """시즌별 FIP 상수: FIP 값을 그 시즌 리그 ERA와 같은 눈금으로 맞추는 보정값.

    상수 = 리그 ERA - (13*HR + 3*(BB+HBP) - 2*SO) / IP   (모두 리그 전체 합계)

    프로젝트 규칙: MLB의 상수(약 3.1)를 쓰지 않는다. KBO는 득점 환경이 달라서
    KBO 리그 전체 성적으로 시즌마다 직접 계산한다.

    인자: 해당 시즌 리그 전체 투수의 합계. 자책점, 피홈런, 볼넷, 사구, 삼진,
    아웃카운트. 같은 시즌, 같은 범위(예: 1군 정규시즌)의 합계를 써야 한다.

    이렇게 만들면 리그 합계로 계산한 FIP가 정의상 리그 ERA와 같아진다
    (tests/test_pitching.py의 test_league_fip_equals_league_era가 확인한다).

    반환: 상수. 리그 아웃카운트가 0이거나 입력에 None이 있으면 None.
    """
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
    """수비 무관 평균자책점(FIP): 투수가 직접 통제하는 결과만으로 추정한 ERA.

    FIP = (13*HR + 3*(BB+HBP) - 2*SO) / IP + 상수

    인자
        home_runs, walks(고의4구 포함), hit_by_pitch, strikeouts: 투수의 시즌 누적
        outs: 잡은 아웃카운트
        constant: 같은 시즌의 FIP 상수 (fip_constant로 구한다)

    인플레이 타구의 결과(안타가 될지)는 수비와 운의 영향이 커서 식에서 뺐다.
    반환: ERA와 같은 눈금의 값. 아웃카운트가 0이거나 입력에 None이 있으면 None.
    """
    if None in (home_runs, walks, hit_by_pitch, strikeouts, outs, constant):
        return None
    core = _fip_core(home_runs, walks, hit_by_pitch, strikeouts, outs)
    return None if core is None else core + constant


def era_minus_fip(era_value: float | None, fip_value: float | None) -> float | None:
    """ERA - FIP: 실제 성적과 수비 무관 성적의 차이.

    양수: ERA가 FIP보다 높다(실제 실점이 더 많았다). 운이나 수비 때문에 성적이
    나빠 보였을 수 있어, 앞으로 좋아질 가능성이 있는 저평가 후보의 신호가 된다.
    음수: 반대로 운이 따랐을 가능성이 있다.

    이 함수는 차이만 계산한다. 저평가 점수를 어떻게 정의할지는 별도로 정한다.
    반환: 둘 중 하나라도 None이면 None.
    """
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
    """피BABIP: 상대 타자의 인플레이 타구가 안타가 된 비율 (투수 쪽 BABIP).

    피BABIP = (H - HR) / (TBF - BB - HBP - SH - SO - HR)

    인자
        hits: 피안타(H)
        home_runs: 피홈런(HR). 수비가 개입할 수 없어 분자와 분모에서 모두 뺀다
        batters_faced: 상대 타자 수(TBF)
        walks, hit_by_pitch: 볼넷(고의4구 포함), 사구. 타구가 아니므로 뺀다
        sacrifice_hits: 희생번트(SH)
        strikeouts: 삼진(SO). 타구가 아니므로 뺀다

    유도: 표준식은 (H - HR) / (AB - SO - HR + SF)이다. 투수 기록에는 타수(AB)가
    없을 수 있어 AB = TBF - BB - HBP - SH - SF 로 바꿔 넣으면 SF가 서로 사라지고
    위 식이 된다. 타격방해는 무시한다.

    반환: 0~1 사이 비율. 분모(필드에 들어간 타구 수)가 0이거나 입력에 None이
    있으면 None. 표본이 작으면 크게 흔들리므로 최소 이닝 기준과 함께 써야 한다.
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
