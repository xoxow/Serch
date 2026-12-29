"""C7 모의 기록기. 마감된 일봉마다 한 줄씩 paper/ledger.csv 에 추가한다. 기존 줄은 고치지 않는다.
신호일 종가로 비중을 정하고 다음날 시가(00:00 UTC)에 체결한 것으로 친다. 비용은 편도 0.20%.
실행을 며칠 놓치면 빠진 날을 채우고 late=1 로 표시한다. 주문은 내지 않는다."""
import csv, json, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from signal_today import weight
START, COST, SYMS = "2026-12-28", 0.0020, ("BTCUSDT", "ETHUSDT")     # START = 첫 신호일
OUT = Path(__file__).resolve().parent.parent / "paper"
COLS = "signal_date fill_date btc_open eth_open w_btc w_eth turnover equity btc_hold recorded_at late".split()

def klines(s):
    u = f"https://data-api.binance.vision/api/v3/klines?symbol={s}&interval=1d&limit=1000"
    for i in range(5):
        try: k = json.loads(urllib.request.urlopen(u, timeout=30).read()); break
        except Exception:
            if i == 4: raise
            time.sleep(2 ** i)
    d = pd.DataFrame(k).iloc[:, [0, 1, 4]]; d.index = pd.to_datetime(d[0].astype("int64"), unit="ms")
    return d[1].astype(float), d[4].astype(float)

def step(prev, d, O, C):
    """prev: 직전 줄(없으면 None), d: 신호일. 체결은 d+1 시가."""
    f = d + pd.Timedelta(days=1); o = [float(O[s][f]) for s in SYMS]; w = [weight(C[s].loc[:d]) for s in SYMS]
    if prev is None: eq, drift, hold = 1.0, [0, 0], 1 - COST
    else:
        g = [a / float(prev[k]) for a, k in zip(o, ("btc_open", "eth_open"))]; pw = [float(prev["w_btc"]), float(prev["w_eth"])]
        port = 1 + sum(x * (y - 1) for x, y in zip(pw, g))
        eq, drift, hold = float(prev["equity"]) * port, [x * y / port for x, y in zip(pw, g)], float(prev["btc_hold"]) * g[0]
    to = sum(abs(a - b) for a, b in zip(w, drift))
    return dict(signal_date=str(d.date()), fill_date=str(f.date()), btc_open=o[0], eth_open=o[1], w_btc=round(w[0], 6), w_eth=round(w[1], 6),
                turnover=round(to, 6), equity=round(eq * (1 - to * COST), 8), btc_hold=round(hold, 8))

def main():
    L = OUT / "ledger.csv"; rows = list(csv.DictReader(open(L))) if L.exists() else []
    O, C = {}, {}
    for s in SYMS: O[s], C[s] = klines(s)
    now = datetime.now(timezone.utc); today = pd.Timestamp(now.date())
    if any(O[s].index[-1] != today for s in SYMS): raise SystemExit("오늘 일봉이 아직 없음: 데이터 지연")
    first = pd.Timestamp(rows[-1]["signal_date"]) + pd.Timedelta(days=1) if rows else pd.Timestamp(START)
    new = []
    for d in pd.date_range(first, today - pd.Timedelta(days=1)):
        r = step((rows + new)[-1] if rows or new else None, d, O, C)
        r |= dict(recorded_at=now.strftime("%Y-%m-%dT%H:%MZ"), late=int(d + pd.Timedelta(days=1) != today)); new.append(r)
    if not new: print("새로 기록할 날 없음"); return
    OUT.mkdir(exist_ok=True)
    with open(L, "a", newline="") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        if not rows: w.writeheader()
        w.writerows(new)
    t = pd.DataFrame(rows + new); e, b = t.equity.astype(float), t.btc_hold.astype(float); dd = lambda x: (x / x.cummax().clip(lower=1) - 1).min()
    x = t.iloc[-1]; n = len(t)
    (OUT / "SUMMARY.md").write_text(f"""# C7 모의 기록 ({x.fill_date} 시가 기준, {n}일째)

| | 자본 배수 | 최대낙폭 |
|---|---|---|
| C7 | {e.iloc[-1]:.4f} | {dd(e):.1%} |
| BTC 보유 | {b.iloc[-1]:.4f} | {dd(b):.1%} |

현재 비중: BTC {float(x.w_btc):.1%}, ETH {float(x.w_eth):.1%}, 현금 {1-float(x.w_btc)-float(x.w_eth):.1%}
늦게 채운 날: {int(t.late.astype(int).sum())}일. 실제 주문 없음. 180일 전에는 성패를 판단하지 않는다.
""")
    print(f"{len(new)}줄 추가, 마지막 {x.signal_date}, 자본 {e.iloc[-1]:.4f}")
if __name__ == "__main__": main()
