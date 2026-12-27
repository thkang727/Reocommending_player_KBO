"""타자 지표: 입출력 없는 순수 함수.

이 모듈의 역할
    선수 한 명의 한 시즌 누적 기록(안타, 볼넷 등 정수)을 받아 타자 지표 하나를 계산한다.
    사이트에서 기록을 가져오는 일(수집)이나 DB 저장, 순위·점수 계산은 하지 않는다.
    그래서 수집 사이트가 바뀌어도 계산은 영향을 받지 않는다.

저평가 점수에서 쓰는 위치 (프로젝트 배경 기준)
    - OBP, OPS: 타율·타점은 평범한데 출루 능력(OBP)이나 장타 포함 생산력(OPS)이
      좋은 타자를 찾는 데 쓴다.
    - BABIP: 인플레이 타구가 안타가 된 비율. 리그 평균보다 크게 낮으면 운이 나빴을
      가능성이 있어 "반등 후보"를 가리는 데 쓴다.

공통 규칙
    - 분모가 0 이하이거나 입력 중 하나라도 결측(None)이면 None을 돌려준다.
      0을 돌려주면 "기록이 없음"과 "실제로 0"이 섞이기 때문이다.
    - 반올림하지 않는다. 소수점 자리는 화면에 보일 때 정한다.
    - 볼넷(walks)은 고의4구를 포함한 값이다.
    - 결측은 None만 처리한다. pandas의 NaN은 다루지 않는다(호출하기 전에 바꿔야 한다).
"""


def _ratio(numerator: float, denominator: float) -> float | None:
    """나눗셈 도우미. 분모가 0 이하이면 None을 돌려준다.

    0은 ZeroDivisionError를 피하기 위해서다. 음수는 기록끼리 모순될 때(예: 삼진이
    타수보다 많음) 생기는데, 이때 음수 비율을 돌려주면 틀린 값이 조용히 쓰이므로
    계산할 수 없는 값으로 취급한다.
    """
    return None if denominator <= 0 else numerator / denominator


def on_base_percentage(
    hits: int | None,
    walks: int | None,
    hit_by_pitch: int | None,
    at_bats: int | None,
    sacrifice_flies: int | None,
) -> float | None:
    """출루율(OBP): 타석에 들어서서 아웃당하지 않고 1루에 나간 비율.

    OBP = (H + BB + HBP) / (AB + BB + HBP + SF)

    인자 (모두 한 시즌 누적 횟수)
        hits: 안타(H)
        walks: 볼넷(BB), 고의4구 포함
        hit_by_pitch: 몸에 맞는 공(HBP)
        at_bats: 타수(AB). 볼넷·사구·희생타를 뺀 공식 타수
        sacrifice_flies: 희생플라이(SF)

    분모는 "출루 기회가 있었던 타석"이다. 희생번트(SH)는 일부러 아웃을 내주는
    타격이라 분모에 넣지 않는다. 타율과 달리 볼넷·사구가 반영되므로 타율은 낮아도
    볼을 잘 골라내는 타자의 가치를 보여 준다.

    반환: 0~1 사이 비율. 분모가 0(타석 기회 없음)이거나 입력에 None이 있으면 None.
    """
    if None in (hits, walks, hit_by_pitch, at_bats, sacrifice_flies):
        return None
    return _ratio(
        hits + walks + hit_by_pitch,
        at_bats + walks + hit_by_pitch + sacrifice_flies,
    )


def batting_average(hits: int | None, at_bats: int | None) -> float | None:
    """타율(AVG): 타수당 안타 비율.

    AVG = H / AB

    인자
        hits: 안타(H)
        at_bats: 타수(AB). 볼넷, 사구, 희생플라이는 타수에 들어가지 않는다.

    볼넷으로 나간 것은 반영하지 않아 출루 능력을 못 보여 준다. 그래서 "표면 성적"의 한 축으로
    쓰고 OBP와 비교한다.

    반환: 0~1 사이 값. 타수가 0이거나 입력에 None이 있으면 None.
    """
    if None in (hits, at_bats):
        return None
    return _ratio(hits, at_bats)


def slugging_percentage(total_bases: int | None, at_bats: int | None) -> float | None:
    """장타율(SLG): 타수당 몇 루를 얻었는가. 장타를 얼마나 치는지 보여 준다.

    SLG = TB / AB

    인자
        total_bases: 루타(TB) = 1루타 + 2*2루타 + 3*3루타 + 4*홈런
            (안타 H + 2루타 + 2*3루타 + 3*홈런으로 계산해도 같다)
        at_bats: 타수(AB)

    볼넷이나 사구로 나간 것은 반영하지 않는다. 그래서 OBP와 함께 봐야 하고,
    둘을 더한 것이 OPS다.

    반환: 0~4 사이 값(안타가 전부 홈런이면 4). 타수가 0이거나 입력에 None이 있으면 None.
    볼넷만 얻은 선수는 OBP는 있지만 SLG는 None이다.
    """
    if None in (total_bases, at_bats):
        return None
    return _ratio(total_bases, at_bats)


def ops(obp: float | None, slg: float | None) -> float | None:
    """OPS = OBP + SLG. 출루 능력과 장타력을 한 숫자로 합친 생산력 지표.

    OBP와 SLG는 분모가 서로 달라(타석 기회 vs 타수) 두 값을 단순히 더한 것이다.
    그래서 정수 기록이 아니라 이미 계산한 OBP와 SLG를 받는다.
    (먼저 on_base_percentage와 slugging_percentage를 호출해서 넘긴다.)

    반환: 둘 중 하나라도 None이면 None. 그렇지 않으면 합계.
    """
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
    """인플레이 타구 타율(BABIP): 필드 안으로 들어간 타구가 안타가 된 비율.

    BABIP = (H - HR) / (AB - SO - HR + SF)

    인자
        hits: 안타(H)
        home_runs: 홈런(HR). 홈런은 수비가 개입할 수 없어 분자와 분모에서 모두 뺀다
        at_bats: 타수(AB)
        strikeouts: 삼진(SO). 공이 필드에 들어가지 않으므로 분모에서 뺀다
        sacrifice_flies: 희생플라이(SF). 공이 필드에 들어갔지만 타수에서
            빠져 있으므로 분모에 더해 준다

    분모 AB - SO - HR + SF 는 "홈런을 제외하고 필드에 들어간 타구의 수"이다.
    선수의 실력(타구 질)과 운, 수비·구장 영향이 섞여 있어 시즌이 지나면 선수마다
    리그 평균 부근으로 모이는 경향이 있다. 한 선수의 BABIP가 리그 평균보다 크게 낮으면 운이 나빴을
    가능성이 있어 반등 후보로 본다. 표본이 작으면 값이 크게 흔들리므로 최소 타석
    기준과 함께 써야 한다.

    반환: 0~1 사이 비율. 분모가 0(필드에 들어간 타구가 없음)이거나
    입력에 None이 있으면 None.
    """
    if None in (hits, home_runs, at_bats, strikeouts, sacrifice_flies):
        return None
    return _ratio(hits - home_runs, at_bats - strikeouts - home_runs + sacrifice_flies)
