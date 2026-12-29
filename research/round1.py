import sys, itertools, numpy as np, pandas as pd, lib
P = lib.panel("spot"); C = P["c"]; B = "BTCUSDT"; btc = lib.hold1(P)
def tranche(S, H): return sum(S.shift(i).fillna(0) for i in range(H)) / H
def eqw(m, K=None):
    m = m.astype(float); return m.div(m.sum(axis=1).clip(lower=K or 1), axis=0)
def c1(N):
    W = pd.DataFrame(0.0, C.index, C.columns)
    for s in (B, "ETHUSDT"): W[s] = 0.5 * (C[s] > C[s].rolling(N).mean())
    return W
U = lib.uni(P, 100)
def c2(L, K, f):
    m = (C / C.shift(L) - 1).where(U); S = eqw(m.rank(axis=1, ascending=False) <= K, K)
    if f: S = S.mul((C[B] > C[B].rolling(100).mean()).astype(float), axis=0)
    return tranche(S, 7)
def c3(X, H):
    U0 = lib.uni(P); ret = C / C.shift(1) - 1
    s = ((ret < -X) & U0).astype(float); held = s.rolling(H, min_periods=1).max()
    return held.div(held.sum(axis=1).clip(lower=10), axis=0)
if __name__ == "__main__":
    c = sys.argv[1]
    grid = {"c1": (c1, [(n,) for n in (20, 50, 100, 150, 200)]),
            "c2": (c2, list(itertools.product((7, 14, 30, 60), (5, 10, 20), (0, 1)))),
            "c3": (c3, list(itertools.product((.10, .15, .20, .30), (1, 3, 5))))}
    f, ps = grid[c]; rows = {}
    Ws = {p: f(*p) for p in ps}
    for p, W in Ws.items(): rows[p] = lib.log(c, str(p), lib.bt(W, P))
    T = pd.DataFrame(rows).T; print(f"== {c} 탐색 구간"); print(T.to_string())
    print("이웃 수익비율", (T.mult > 1).mean())
    best = T.sharpe.idxmax(); lib.log(c, str(best), lib.bt(Ws[best], P), "VAL")
    print("선택:", best); A, top = lib.attack(Ws[best], P, lib.VAL, btc); print("== 검증+반례"); print(A.to_string())
    print("수익 기여 상위", top.head(4).round(3).to_dict(), "하위", top.tail(4).round(3).to_dict())
    print("참고 BTC 탐색구간", lib.stats(lib.cut(btc, lib.DISC)))
