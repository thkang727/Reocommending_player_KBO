# 수집 컬럼 명세

크롤러와 DB 스키마를 만들기 전에 필요한 항목을 정리한 목록이다.
**"사이트 확인" 칸은 아직 아무도 확인하지 않았다.** 약관·robots.txt를 확인할 때 함께 체크한다.

"코드 인자"는 지표 함수의 인자 이름이다(지표 PR이 merge되기 전에는 main에 없다).
"-"는 지표 함수가 받지 않는 항목이다.

## 공통

| 항목 | 용도 | 사이트 확인 |
|---|---|---|
| 시즌(연도) | 시즌별 FIP 상수, 다음 해 반등 검증 | [ ] |
| 선수 식별자 | 시즌 간 같은 선수 연결(동명이인 구분) | [ ] |
| 선수 이름, 팀 | 화면 표시 | [ ] |

## 타자

| 항목 | 코드 인자 | 쓰는 곳 | 사이트 확인 |
|---|---|---|---|
| 타석 (PA) | - | 최소 표본 기준(미정) | [ ] |
| 타수 (AB) | at_bats | OBP, SLG, BABIP | [ ] |
| 안타 (H) | hits | OBP, BABIP | [ ] |
| 루타 (TB) | total_bases | SLG, OPS | [ ] |
| 홈런 (HR) | home_runs | BABIP | [ ] |
| 볼넷 (BB, 고의4구 포함) | walks | OBP | [ ] |
| 사구 (HBP) | hit_by_pitch | OBP | [ ] |
| 희생플라이 (SF) | sacrifice_flies | OBP, BABIP | [ ] |
| 삼진 (SO) | strikeouts | BABIP | [ ] |
| 타율 (AVG) | - | 저평가 점수의 순위 비교 | [ ] |
| 타점 (RBI) | - | 저평가 점수의 순위 비교 | [ ] |

TB가 없으면 2루타·3루타·홈런으로 계산한다: `TB = H + 2B + 2*3B + 3*HR`

## 투수

| 항목 | 코드 인자 | 쓰는 곳 | 사이트 확인 |
|---|---|---|---|
| 이닝 (IP) | outs (`ip_to_outs`로 변환) | ERA, FIP | [ ] |
| 자책점 (ER) | earned_runs | ERA, FIP 상수 | [ ] |
| 상대 타자 수 (TBF) | batters_faced | K%, BB%, 피BABIP | [ ] |
| 피안타 (H) | hits | 피BABIP | [ ] |
| 피홈런 (HR) | home_runs | FIP, 피BABIP | [ ] |
| 볼넷 (BB, 고의4구 포함) | walks | BB%, FIP, 피BABIP | [ ] |
| 사구 (HBP) | hit_by_pitch | FIP, 피BABIP | [ ] |
| 삼진 (SO) | strikeouts | K%, FIP, 피BABIP | [ ] |
| 희생번트 (SH) | sacrifice_hits | 피BABIP | [ ] |

FIP 상수는 같은 시즌 **리그 전체** 합계(ER, HR, BB, HBP, SO, 아웃카운트)로 계산한다.

## 표기 확인

- [ ] 이닝이 `5.1` 또는 `5 1/3`으로 표기되는가 (둘 다 16아웃). `5⅓` 같은 형식이면 변환 함수를 고쳐야 한다.
- [ ] 빈 값은 어떻게 표시되는가 (`-`, 공백 등)
