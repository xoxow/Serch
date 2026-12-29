"""C7 오늘의 목표비중 출력. 주문은 내지 않는다. 사용: python3 research/signal_today.py [총자본]"""
import json, sys, time, urllib.request
import numpy as np, pandas as pd
def weight(c, T=.40, K=2):
    s = np.mean([c.iloc[-1] > c.iloc[-n:].mean() for n in (20, 50, 100, 200)])
    v = np.log(c / c.shift()).iloc[-30:].std() * 365 ** .5
    return float(s * min(1, T / v) / K)
if __name__ == "__main__":
    cap = float(sys.argv[1]) if len(sys.argv) > 1 else 1000
    for s in ("BTCUSDT", "ETHUSDT"):
        k = json.loads(urllib.request.urlopen(f"https://data-api.binance.vision/api/v3/klines?symbol={s}&interval=1d&limit=300", timeout=30).read())
        k = [x for x in k if x[6] < time.time() * 1000]                 # 마감된 봉만
        c = pd.Series([float(x[4]) for x in k]); w = weight(c)
        print(f"{s} 기준일 {pd.to_datetime(k[-1][0], unit='ms').date()} 종가 {c.iloc[-1]:.2f} 목표비중 {w:.1%} → {cap*w:,.2f}")
