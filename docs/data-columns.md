# 수집 컬럼 명세

수집 코드와 DB 스키마를 만들기 전에 필요한 항목을 정리한 목록이다.

**데이터 출처는 아직 정해지지 않았다.** KBO 공식 사이트의 이용약관 제14조 차항과
robots.txt는 사전 서면 동의나 공식 API 없이 하는 자동 수집을 금지한다(2026-12-27 확인).
서면 동의 또는 다른 출처가 정해지면 그 출처에서 아래 항목이 있는지 확인한다.
**"출처 확인" 칸은 아직 아무도 확인하지 않았다.** 항목 목록 자체는 어느 출처든 필요하다.

"코드 인자"는 지표 함수의 인자 이름이다. 타자는 `src/moneyball/batting.py`,
투수는 `src/moneyball/pitching.py`에 있다. "-"는 지표 함수가 받지 않는 항목이다.

## 공통

| 항목 | 용도 | 출처 확인 |
|---|---|---|
| 시즌(연도) | 시즌별 FIP 상수, 다음 해 반등 검증 | [ ] |
| 선수 식별자 | 시즌 간 같은 선수 연결(동명이인 구분) | [ ] |
| 선수 이름, 팀 | 화면 표시 | [ ] |

## 타자

| 항목 | 코드 인자 | 쓰는 곳 | 출처 확인 |
|---|---|---|---|
| 타석 (PA) | plate_appearances (`sample_filter.qualified_batters`) | 최소 표본 기준(100타석) | [ ] |
| 타수 (AB) | at_bats | OBP, SLG, BABIP | [ ] |
| 안타 (H) | hits | OBP, BABIP | [ ] |
| 루타 (TB) | total_bases | SLG, OPS | [ ] |
| 홈런 (HR) | home_runs | BABIP | [ ] |
| 볼넷 (BB, 고의4구 포함) | walks | OBP | [ ] |
| 사구 (HBP) | hit_by_pitch | OBP | [ ] |
| 희생플라이 (SF) | sacrifice_flies | OBP, BABIP | [ ] |
| 삼진 (SO) | strikeouts | BABIP | [ ] |
| 타율 (AVG) | at_bats, hits로 계산(`avg` 열) | 저평가 점수의 순위 비교 | [ ] |
| 타점 (RBI) | runs_batted_in (`undervalue`) | 저평가 점수의 순위 비교 | [ ] |

TB가 없으면 2루타·3루타·홈런으로 계산한다: `TB = H + 2B + 2*3B + 3*HR`

## 투수

| 항목 | 코드 인자 | 쓰는 곳 | 출처 확인 |
|---|---|---|---|
| 이닝 (IP) | outs (`ip_to_outs`로 변환) | ERA, FIP, 최소 표본 기준(30이닝 = 90아웃, `sample_filter.qualified_pitchers`) | [ ] |
| 자책점 (ER) | earned_runs | ERA, FIP 상수 | [ ] |
| 상대 타자 수 (TBF) | batters_faced | K%, BB%, 피BABIP | [ ] |
| 피안타 (H) | hits | 피BABIP | [ ] |
| 피홈런 (HR) | home_runs | FIP, 피BABIP | [ ] |
| 볼넷 (BB, 고의4구 포함) | walks | BB%, FIP, 피BABIP | [ ] |
| 사구 (HBP) | hit_by_pitch | FIP, 피BABIP | [ ] |
| 삼진 (SO) | strikeouts | K%, FIP, 피BABIP | [ ] |
| 희생번트 (SH) | sacrifice_hits | 피BABIP | [ ] |

FIP 상수(`fip_constant`)는 같은 시즌, 같은 범위(1군 정규시즌)의 **리그 전체** 합계로
계산한다. 인자는 `league_earned_runs`, `league_home_runs`, `league_walks`,
`league_hit_by_pitch`, `league_strikeouts`, `league_outs`이고, 위 투수 항목을 리그 전체
선수에 대해 더한 값이다. 그래서 리그 전체 합계 또는 모든 투수의 기록이 필요하다.

## 표기 확인

- [ ] 이닝이 `5.1` 또는 `5 1/3`으로 표기되는가 (둘 다 16아웃). `5⅓` 같은 형식이면 변환 함수를 고쳐야 한다.
- [ ] 빈 값은 어떻게 표시되는가 (`-`, 공백 등)

## 코드가 기대하는 입력 형식

- `ip_to_outs(text)`의 인자 이름은 `text`이고 **문자열만** 받는다. 출처에서 읽은 이닝 문자열을
  숫자(float)로 바꾸지 말고 그대로 넘긴다. 숫자를 넘기면 `TypeError`가 난다.
  `""`, `"-"`, `None`은 `None`(기록 없음)을 돌려준다.
- 나머지 지표 함수의 입력은 정수 또는 `None`이다. 빈 값은 `None`으로 바꿔서 넘긴다.
  pandas의 `NaN`은 처리하지 않는다.
- 분모가 0 이하이거나 기록끼리 모순되어도 `None`이 나온다. `None`을 0으로 바꾸지 않는다.
