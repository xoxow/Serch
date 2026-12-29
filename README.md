# 소액 → 고액 매매법 연구

가설을 세우고 → 기각 조건을 먼저 커밋하고 → 검증하고 → 반례로 공격하는 과정을 10번 돌린 기록.
실제 돈은 쓰지 않은 백테스트이며 투자 권유가 아니다.

## 결론
- **소액을 짧은 기간에 고액으로 만드는, 검증을 통과한 매매법은 찾지 못했다.** 탐색 구간에서 16~20배였던 두 전략은 봉인 구간에서 0.42배, 0.79배였다.
- 남은 것은 C7(BTC·ETH 추세 + 변동성 조절)이다. 2025-01~2026-11에 BTC 보유가 0.63배일 때 1.08배, 최대낙폭은 -53% 대 -22%. **돈을 불리는 도구보다 크게 잃지 않는 도구**에 가깝고, 통계적으로 운과 구별되지 않는다.

## 파일
- `CYCLES.md` 사이클별 기록 / `PROTOCOL.md` 사전 규약 / `cycles/` 사전 등록 가설과 원출력 / `trials.csv` 시도한 설정 전부

## 실행
```
pip install pandas numpy requests
for k in spot fund fut; do python3 research/fetch.py $k & done; wait
cd research
python3 round1.py c1        # c1~c3, round2.py c4~c6, round3.py c7~c9, round4.py c9b|c10|dsr
HOLD=1 python3 final.py     # 봉인 구간
python3 signal_today.py 1000000   # C7의 오늘 목표비중 (주문은 내지 않음)
```
재실행하면 `trials.csv`에 줄이 추가된다(중복은 DSR 계산에서 제거).

## C7 모의 기록 (자동)
`.github/workflows/paper.yml`이 매일 00:17 UTC(09:17 KST)에 `research/paper.py`를 실행해 `paper/ledger.csv`에 한 줄을 추가하고 `paper/SUMMARY.md`를 갱신한다.
첫 신호일은 2026-12-28. 기록 중에는 규칙을 바꾸지 않으며, 바꾸면 새 기록으로 다시 시작한다. 예약 실행은 기본 브랜치에 있을 때만 작동한다.
