"""고른 설정 전부를 한 번에 평가. HOLD=1 이면 봉인 구간, 아니면 검증 구간(회귀 확인용)."""
import os, sys, pandas as pd, lib, round1 as r1, round2 as r2, round3 as r3
per = lib.HOLD if os.environ.get("HOLD") == "1" else lib.VAL; tag = "HOLD" if per is lib.HOLD else "VAL"
P, F = r1.P, r2.F; btc = lib.hold1(P)
W7 = r3.c7(P, 2, 40); r7 = lib.bt(W7, P); ex = W7.sum(axis=1); L = 1.5
R = {"C1 추세 SMA50": lib.bt(r1.c1(50), P), "C2 알트 모멘텀": lib.bt(r1.c2(14, 20, 1), P), "C3 폭락 매수": lib.bt(r1.c3(.10, 1), P),
     "C4 알트 숏/BTC 롱": lib.bt(r2.c4(365, 20, 1), F), "C5 펀딩 차익": r2.c5_run(50, 10)[0], "C6 롱숏 모멘텀": lib.bt(r2.c6(30, 20), F),
     "C7 속도평균 추세(주 후보)": r7, "C8 돌파+추적손절": lib.bt(r3.c8(P, 50, 2, 150), P), "C9 코인2 목표변동성15": lib.bt(*r3.c9(("BTCUSDT", "ETHUSDT"), 15)),
     "C10 = C7×1.5": L * r7 - (L * ex - 1).clip(lower=0) * .11 / 365, "BTC 보유": btc}
T = pd.DataFrame({k: lib.stats(lib.cut(v, per)) for k, v in R.items()}).T; print(f"== {tag} {per}"); print(T.to_string())
if tag == "HOLD":
    for k in list(R)[:-1]: lib.log(k.split()[0].lower(), "final:" + k, R[k], "HOLD")
    A, top = lib.attack(W7, P, per, btc); print("\nC7 반례 공격"); print(A.to_string()); print(top.head(2).round(3).to_dict())
    m = lib.cut(r7, per); print("월별", (m.resample("ME").apply(lambda x: (1 + x).prod() - 1) * 100).round(1).tolist())
    pd.DataFrame(R).to_pickle(lib.D / "final_returns.pkl")
