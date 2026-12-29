import sys, itertools, json, numpy as np, pandas as pd, lib
B, E = "BTCUSDT", "ETHUSDT"
def ens(C): return sum((C > C.rolling(n).mean()).astype(float).where(C.rolling(n).mean().notna(), 0) for n in (20, 50, 100, 200)) / 4
def avol(C, k=365): return np.log(C / C.shift()).rolling(30, min_periods=20).std() * k ** .5
def c7(P, K, T):
    C = P["c"]; return (ens(C) * (T / 100 / avol(C)).clip(upper=1) / K).where(lib.uni(P, K), 0).fillna(0)
def c8(P, N, k, n):
    C, H, L = P["c"], P["h"], P["l"]; pc = C.shift()
    tr = np.maximum(H, pc) - np.minimum(L, pc); atr = tr.rolling(20).mean()
    ent = ((C >= C.rolling(N).max()) & lib.uni(P, n)).values & (C[B] > C[B].rolling(100).mean()).values[:, None]
    c, a = C.values, atr.values; W = np.zeros(c.shape); on = np.zeros(c.shape[1], bool); pk = np.zeros(c.shape[1]); sz = np.zeros(c.shape[1])
    for t in range(len(c)):
        pk = np.fmax(pk, c[t]); on &= ~((c[t] < pk - k * a[t]) | np.isnan(c[t]))
        new = ent[t] & ~on & np.isfinite(a[t]); on |= new; pk[new] = c[t][new]
        sz[new] = np.minimum(.10, .01 / (k * a[t][new] / c[t][new])); W[t] = sz * on
        g = W[t].sum(); W[t] /= max(1, g)
    return pd.DataFrame(W, C.index, C.columns)
def multi(hold=False):
    """BTC·ETH(바이낸스) + QQQ·GLD(야후, 배당조정)를 한 패널로."""
    P = lib.panel("spot", hold); out = {k: P[k][[B, E]].copy() for k in ("o", "c", "R")}; end = P["c"].index[-1]
    for s in ("QQQ", "GLD"):
        f = lib.D / f"{s}.json"
        if not f.exists():
            import requests
            f.write_text(requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=1420000000&period2=1796000000&interval=1d", headers={"User-Agent": "Mozilla/5.0"}, timeout=30).text)
        j = json.loads(f.read_text())["chart"]["result"][0]; q = j["indicators"]["quote"][0]; adj = j["indicators"]["adjclose"][0]["adjclose"]
        d = pd.DataFrame({"o": q["open"], "c": q["close"], "a": adj}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna()
        d = d[d.index <= end]; o = d.o * d.a / d.c
        # 거래일 기준 신호·변동성, 이후 달력일로 확장
        out[s] = dict(sig=ens(d.a.to_frame(s))[s], vol=avol(d.a.to_frame(s), 252)[s], o=o)
    return out, P["c"].index
def c9(assets, T, hold=False, cap=1.0, lag=0):
    M, idx = multi(hold); sig, vol, R, O = {}, {}, {}, {}
    for s in assets:
        if s in (B, E): sig[s], vol[s], R[s], O[s] = ens(M["c"][[s]])[s], avol(M["c"][[s]])[s], M["R"][s], M["o"][s]
        else:
            m = M[s]; x = lambda v: v.reindex(idx).ffill()
            sig[s], vol[s] = x(m["sig"]), x(m["vol"]); O[s] = m["o"].reindex(idx).bfill().ffill()  # 휴장일 신호는 다음 거래일 시가 체결
            R[s] = O[s].shift(-2) / O[s].shift(-1) - 1
    sig, vol, R, O = map(pd.DataFrame, (sig, vol, R, O))
    W = sig * (T / 100 / len(assets) ** .5 / vol); W = W.div((W.sum(axis=1) / cap).clip(lower=1), axis=0).fillna(0)
    return W.shift(lag).fillna(0), {"R": R, "o": O}
def run(c):
    P = lib.panel("spot"); btc = lib.hold1(P)
    sets = {"코인2": (B, E), "코인2+QQQ": (B, E, "QQQ"), "전부": (B, E, "QQQ", "GLD")}
    grid = {"c7": list(itertools.product((2, 5, 10, 20), (40, 60, 80))), "c8": list(itertools.product((20, 50, 100), (2, 3, 5), (50, 150))),
            "c9": list(itertools.product(sets, (15, 25, 40)))}[c]
    WP = {p: c9(sets[p[0]], p[1]) if c == "c9" else ({"c7": c7, "c8": c8}[c](P, *p), P) for p in grid}
    T = pd.DataFrame({p: lib.log(c, str(p), lib.bt(*wp)) for p, wp in WP.items()}).T
    print(f"== {c} 탐색 구간"); print(T.to_string()); print("이웃 수익비율", (T.mult > 1).mean())
    best = T.sharpe.idxmax(); lib.log(c, str(best), lib.bt(*WP[best]), "VAL")
    A, top = lib.attack(*WP[best], lib.VAL, btc); print("선택:", best, "\n== 검증+반례"); print(A.to_string())
    print("상위", top.head(4).round(3).to_dict(), "하위", top.tail(3).round(3).to_dict())
    r = lib.bt(*WP[best]); print("탐색 연도별", {y: lib.stats(g)["mult"] for y, g in lib.cut(r, lib.DISC).groupby(lambda d: d.year)})
    if c == "c9":
        x = pd.concat({s: lib.bt(*c9((s,), 25)) for s in sets["전부"]}, axis=1).loc["2018":"2024"]
        print("자산별 추세수익 상관(주간)\n", x.resample("W").sum().corr().round(2).to_string())
if __name__ == "__main__": run(sys.argv[1])
