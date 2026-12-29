"""봉인 개봉 후 해석용 진단(선택에는 쓰지 않음)."""
import sys, numpy as np, pandas as pd, lib
def c1n():
    import round1 as r1
    print("== C1 이웃 파라미터, 봉인 구간")
    for n in (20, 30, 40, 50, 60, 80, 100, 150, 200): print(n, lib.stats(lib.cut(lib.bt(r1.c1(n), r1.P), lib.HOLD)))
def save():
    import round4 as r4
    r, low, ex = (v.values for v in r4.base()); rng = np.random.default_rng(1); T, B, n = 1825, 20, 5000
    print("== 5년, 시작 100만원, 엣지 절반, C7 1배 (만원)")
    for add in (0, 10, 30, 50):
        for k in (0, .5):
            x = r - (1 - k) * r.mean(); i = ((rng.integers(0, len(x), (n, T // B + 1))[:, :, None] + np.arange(B)) % len(x)).reshape(n, -1)[:, :T]
            v = np.full(n, 100.)
            for t in range(T):
                v *= 1 + x[i[:, t]]
                if t % 30 == 29: v += add
            q = np.percentile(v, [5, 50, 95]).round(0); print(f"월적립 {add:>2} 엣지 {k}: 납입 {100+add*(T//30)}  5%/50%/95% = {q}  1000만원 이상 {np.mean(v>=1000):.1%}")
def sig():
    import round3 as r3, signal_today as s
    P = lib.panel("spot", True); W = r3.c7(P, 2, 40); print("C7이 보유한 종목", W.loc["2018":].gt(0).any().pipe(lambda x: list(x[x].index)))
    U = lib.uni(P, 2).loc["2020":]; print("유니버스가 BTC·ETH가 아닌 날(2020~)", int((~(U["BTCUSDT"] & U["ETHUSDT"])).sum()), "/", len(U))
    for d in ("2026-11-20", "2026-10-05"): print(d, "백테스트", W.loc[d, ["BTCUSDT", "ETHUSDT"]].round(4).tolist(), "신호기", [round(s.weight(P["c"][x].loc[:d]), 4) for x in ("BTCUSDT", "ETHUSDT")])
globals()[sys.argv[1]]()
