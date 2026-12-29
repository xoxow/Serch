import sys, itertools, numpy as np, pandas as pd, lib
F = lib.panel("fut"); C = F["c"]; B = "BTCUSDT"; btc = lib.hold1(F)
vol = np.log(C / C.shift()).rolling(30, min_periods=20).std().clip(lower=.02)
def tranche(S, H): return sum(S.shift(i).fillna(0) for i in range(H)) / H
def norm(m, gross, cap=.05):               # 변동성 역비례, 종목당 상한
    w = (1 / vol).where(m); w = w.div(w.sum(axis=1), axis=0) * gross
    return w.clip(upper=cap).fillna(0)
def c4(A, q, hedge):
    U = lib.uni(F, minqv=q * 1e6); age = C.notna().cumsum()
    m = U & (age <= A); m[[B, "ETHUSDT"]] = False
    s = tranche(norm(m, .5), 7); W = -s
    if hedge: W[B] = W[B] + s.sum(axis=1)
    return W
def c6(L, q):
    U = lib.uni(F, minqv=q * 1e6); k = (C / C.shift(L) - 1).where(U).rank(axis=1, pct=True)
    return tranche(norm(k > .8, .5) - norm(k <= .2, .5), 7)
def c5_run(X, Y, mult=1, lag=0, drop=()):
    S = lib.panel("spot"); cols = [s for s in C.columns if s in S["c"].columns and s not in drop]
    ann = F["F"][cols].rolling(7).mean() * 365
    U = lib.uni(F)[cols] & lib.uni(S).reindex(C.index)[cols]
    st = pd.DataFrame(np.nan, ann.index, cols); st = st.mask((ann > X / 100) & U, 1).mask((ann < Y / 100) | ~U, 0).ffill().fillna(0)
    w = st.where(st > 0); rk = ann.where(w > 0).rank(axis=1, ascending=False)
    W = (.07 * (rk <= 10)).astype(float).shift(lag).fillna(0)
    PS = {k: S[k].reindex(C.index)[cols] for k in ("o", "R")}; PF = {k: F[k][cols] for k in ("o", "R", "RF")}
    ok = PS["R"].notna() & PF["R"].notna(); W = W.where(ok, 0)
    a, na = lib.bt(W, PS, lib.SPOT_COST * mult, True); b, nb = lib.bt(-W, PF, lib.FUT_COST * mult, True)
    return a + b, na + nb
if __name__ == "__main__":
    c = sys.argv[1]
    grid = {"c4": list(itertools.product((180, 365, 9999), (5, 20), (0, 1))), "c6": list(itertools.product((7, 14, 30, 60), (5, 20))),
            "c5": list(itertools.product((15, 30, 50), (0, 10)))}[c]
    rows, Ws = {}, {}
    for p in grid:
        if c == "c5": r = Ws[p] = c5_run(*p)[0]
        else: Ws[p] = {"c4": c4, "c6": c6}[c](*p); r = lib.bt(Ws[p], F)
        rows[p] = lib.log(c, str(p), r.loc["2020-03-01":])
    T = pd.DataFrame(rows).T; print(f"== {c} 탐색 구간"); print(T.to_string()); print("이웃 수익비율", (T.mult > 1).mean())
    best = T.sharpe.idxmax(); print("선택:", best)
    if c == "c5":
        r, N = c5_run(*best); lib.log(c, str(best), r, "VAL"); n = N.loc["2023":"2024"]; top = n.sum().sort_values(ascending=False)
        o = {"기본": r, "비용2배": c5_run(*best, mult=2)[0], "상위3종목 제거": c5_run(*best, drop=tuple(top.index[:3]))[0], "하루 늦은 체결": c5_run(*best, lag=1)[0]}
        A = pd.DataFrame({k: lib.stats(lib.cut(v, lib.VAL)) for k, v in o.items()}).T
    else:
        lib.log(c, str(best), lib.bt(Ws[best], F), "VAL"); A, top = lib.attack(Ws[best], F, lib.VAL, btc); r = lib.bt(Ws[best], F)
    print("== 검증+반례"); print(A.to_string()); print("상위", top.head(4).round(3).to_dict(), "하위", top.tail(4).round(3).to_dict())
    print("탐색 연도별", {y: lib.stats(g)["mult"] for y, g in lib.cut(r, ("2020-03-01", lib.DISC[1])).groupby(lambda d: d.year)}, "최악 하루", r.nsmallest(3).round(3).to_dict())
    r.to_pickle(lib.D / f"ret_{c}.pkl")
