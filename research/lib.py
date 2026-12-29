"""공용 엔진: 데이터 패널, 백테스트, 통계, 시도 기록."""
import csv, json, os, re
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data"
DISC = ("2018-01-01", "2022-12-31"); VAL = ("2023-01-01", "2024-12-31"); HOLD = ("2025-01-01", "2026-11-30")
SPOT_COST, FUT_COST, DELIST = 0.0020, 0.0015, -0.50
STABLE = set("USDC BUSD TUSD FDUSD USDP PAX USDS USDSB SUSD UST USTC DAI AEUR EUR EURI GBP AUD TRY BRL RUB UAH NGN "
             "XUSD USD1 USDE BFUSD PAXG XAUT WBTC WBETH BNSOL USDD GUSD LUSD FRAX PYUSD RLUSD U VAI WBNB BTCST BULL BEAR".split())
bad = lambda s: (b := s[:-4]) in STABLE or bool(re.search(r".(UP|DOWN|BULL|BEAR)$", b) and b not in ("JUP", "SYRUP"))

def panel(kind="spot", hold=None):
    """날짜×종목 패널 dict. hold=False면 봉인 구간을 아예 읽지 않는다."""
    hold = os.environ.get("HOLD") == "1" if hold is None else hold   # HOLD=1 일 때만 봉인 해제
    cache = D / f"panel_{kind}_{'full' if hold else 'sealed'}.pkl"
    if cache.exists(): return pd.read_pickle(cache)
    d = pd.read_pickle(D / f"{kind}.pkl")
    d["date"] = pd.to_datetime(d.t.astype("int64"), unit="ms").dt.normalize()
    d = d[(d.date <= (HOLD if hold else VAL)[1]) & ~d.sym.map({s: bad(s) for s in d.sym.unique()})]
    d = d.drop_duplicates(["sym", "date"]).sort_values(["sym", "date"])
    # 선물은 월별 아카이브에 며칠씩 빠진 날이 있어 10일까지는 공백을 직전값으로 메운다
    # 2일 이상 공백이나 하룻밤 3배 초과 점프 = 다른 자산(교체상장·액면변경)으로 보고 분리
    g = d.groupby("sym")
    brk = (g.date.diff().dt.days > (2 if kind == "spot" else 10)) | (np.log(d.o / g.c.shift()).abs() > np.log(3))
    n = brk.groupby(d.sym).cumsum()
    d["sym"] = np.where(n > 0, d.sym + "#" + n.astype(int).astype(str), d.sym)
    idx = pd.date_range(d.date.min(), d.date.max())
    P = {k: d.pivot(index="date", columns="sym", values=k).reindex(idx) for k in ("o", "h", "l", "c", "qv")}
    if kind == "fut":
        c = P["c"].ffill().where(P["c"].bfill().notna())
        for k in "ohl": P[k] = P[k].fillna(c)
        P["qv"] = P["qv"].ffill().where(c.notna()); P["c"] = c
    # 보유수익: t일 종가 신호 → o[t+1] 진입 → o[t+2]. 끊기면 마지막 종가(현물은 추가 -50%)
    o1, o2, c1 = P["o"].shift(-1), P["o"].shift(-2), P["c"].shift(-1)
    R = o2 / o1 - 1
    dead = o1.notna() & o2.isna(); dead.iloc[-2:] = False
    pen = 1 + (DELIST if kind == "spot" else 0)
    P["R"] = R.where(~dead, c1 * pen / o1 - 1)
    if kind == "fut":
        f = pd.read_pickle(D / "fund.pkl")
        f["date"] = pd.to_datetime(f.t.astype("int64") - 60000, unit="ms").dt.normalize()
        f = f.groupby(["date", "sym"]).rate.sum().unstack().reindex(idx)
        base = [s.split("#")[0] for s in P["c"].columns]
        F = f.reindex(columns=base); F.columns = P["c"].columns
        P["F"] = F                                   # t일 하루 동안 정산된 펀딩 합
        P["RF"] = F.shift(-1).fillna(0)              # 보유구간에 롱이 내는 펀딩
    pd.to_pickle(P, cache)
    return P

def bt(W, P, cost=None, detail=False):
    """W[t]: t일 종가에 정한 목표비중(총자본 대비, 음수=숏). 반환: 날짜별 순수익."""
    cost = (FUT_COST if "RF" in P else SPOT_COST) if cost is None else cost
    ok = P["R"].notna()
    W = W.where(ok, 0).fillna(0); Rr = P["R"].fillna(0)
    G = W * Rr - (W * P["RF"] if "RF" in P else 0)
    pre = W * (1 + Rr)
    port = 1 + G.sum(axis=1)
    drift = pre.div(port.where(port > 0.01, 0.01), axis=0).shift(1).fillna(0)
    alive = P["o"].shift(-1).notna()               # 이미 강제청산된 포지션에는 매도비용 없음
    TC = (W - drift).where(alive, 0).abs() * cost
    N = G - TC
    r = N.sum(axis=1).clip(lower=-1)
    return (r, N) if detail else r

def cut(r, per): return r.loc[per[0]:per[1]]

def stats(r):
    r = r.dropna(); eq = (1 + r).cumprod(); n = len(r)
    return dict(sharpe=round(float(r.mean() / r.std() * 365 ** .5) if r.std() > 0 else 0, 2),
                cagr=round(float(eq.iloc[-1] ** (365 / n) - 1), 3), mdd=round(float((eq / eq.cummax().clip(lower=1) - 1).min()), 3),
                mult=round(float(eq.iloc[-1]), 2), expo=round(float((r != 0).mean()), 2))

def log(cycle, name, r, per="DISC"):
    p = ROOT / "trials.csv"; new = not p.exists()
    s = stats(cut(r, globals()[per]))
    with open(p, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["cycle", "config", "period", *s])
        w.writerow([cycle, name, per, *s.values()])
    return s

def attack(W, P, per, bench=None):
    """반례 공격 모음."""
    r, N = bt(W, P, detail=True); base = SPOT_COST if "RF" not in P else FUT_COST
    x = cut(r, per); n = N.loc[per[0]:per[1]]
    top = n.sum().sort_values(ascending=False)
    out = {"기본": stats(x), "비용2배": stats(cut(bt(W, P, base * 2), per)),
           "상위3종목 제거": stats(x - n[top.index[:3]].sum(axis=1)),
           "최고수익 10일 제거": stats(x.drop(x.nlargest(10).index)),
           "하루 늦은 체결": stats(cut(bt(W.shift(1), P), per))}
    for y, g in x.groupby(x.index.year): out[str(y)] = stats(g)
    if bench is not None: out["비교: BTC 보유"] = stats(cut(bench, per))
    return pd.DataFrame(out).T, top

def uni(P, n=None, minqv=5e6, age=30):
    """t일까지 정보로 고른 거래가능 유니버스 마스크."""
    q = P["qv"].rolling(30, min_periods=20).median()
    m = (q > minqv) & (P["c"].notna().cumsum() >= age) & P["c"].notna()
    return m & (q.where(m).rank(axis=1, ascending=False) <= n) if n else m

def hold1(P, s="BTCUSDT"):
    W = pd.DataFrame(0.0, P["c"].index, P["c"].columns); W[s] = 1.0
    return bt(W, P)
