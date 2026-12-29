import numpy as np, pandas as pd, lib, round3 as r3, sys
from math import e
from statistics import NormalDist as ND
def c9b():
    print("== C9b 탐색: 상한 300%, T=25%")
    for n, a in {"BTC만": ("BTCUSDT",), "ETH만": ("ETHUSDT",), "QQQ만": ("QQQ",), "GLD만": ("GLD",), "코인2": ("BTCUSDT", "ETHUSDT"),
                 "코인2+QQQ": ("BTCUSDT", "ETHUSDT", "QQQ"), "전부": ("BTCUSDT", "ETHUSDT", "QQQ", "GLD")}.items():
        W, M = r3.c9(a, 25, cap=3); print(n, lib.log("c9b", n, lib.bt(W, M)))
def base():
    P = lib.panel("spot"); W = r3.c7(P, 2, 40); r = lib.bt(W, P)
    low = (W * (P["l"].shift(-1) / P["o"].shift(-1) - 1).fillna(0)).sum(axis=1)
    return tuple(x.loc["2018-07-01":"2024-12-31"] for x in (r, low, W.sum(axis=1)))
def paths(x, low, ex, L, n=5000, T=1095, B=20, seed=0, k=1.0):
    """k: 남길 엣지 비율. 반환: 경로별 최종배수, 최저배수"""
    rng = np.random.default_rng(seed); m = x.mean(); y = x - (1 - k) * m
    s = rng.integers(0, len(x), (n, T // B + 1)); i = ((s[:, :, None] + np.arange(B)) % len(x)).reshape(n, -1)[:, :T]
    g = np.maximum(L * y[i] - np.maximum(L * ex[i] - 1, 0) * .11 / 365, -.999); g[L * low[i] < -.95] = -1
    eq = np.cumprod(1 + g, axis=1); return eq[:, -1], eq.min(axis=1)
def c10():
    r, low, ex = (v.values for v in base()); print("기준 전략 2018.7~2024", lib.stats(pd.Series(r)), "평균노출", ex.mean().round(2), "최악 장중", low.min().round(3)); rows = []
    for k in (1, .5, 0):
        for L in (.5, 1, 1.5, 2, 3, 4, 6, 10):
            f, m = paths(r, low, ex, L, k=k)
            rows.append(dict(엣지=k, L=L, 중앙값배수=round(np.median(f), 2), 평균배수=round(f.mean(), 1), P_10배=(f >= 10).mean(), P_2배=(f >= 2).mean(), P_원금손실=(f < 1).mean(), P_70퍼손실=(m <= .3).mean(), P_청산=(m <= .001).mean()))
    print(pd.DataFrame(rows).round(3).to_string(index=False))
def dsr():
    t = pd.read_csv(lib.ROOT / "trials.csv"); t = t[t.period == "DISC"].drop_duplicates(["cycle", "config"]); N = len(t); v = (t.sharpe / 365 ** .5).var()
    z = ND().inv_cdf; x = base()[0]; sr = x.mean() / x.std(); sr0 = v ** .5 * ((1 - .5772) * z(1 - 1 / N) + .5772 * z(1 - 1 / (N * e)))
    g3, g4 = x.skew(), x.kurt() + 3
    p = ND().cdf((sr - sr0) * (len(x) - 1) ** .5 / (1 - g3 * sr + (g4 - 1) / 4 * sr ** 2) ** .5)
    print(f"시도 {N}개, C7 연샤프 {sr*365**.5:.2f}, 운만으로 기대되는 최고 샤프 {sr0*365**.5:.2f}, DSR 확률 {p:.3f}")
if __name__ == "__main__": globals()[sys.argv[1]]()
