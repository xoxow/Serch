"""바이낸스 공개 데이터 수집: 현물 일봉(상폐 포함), USDT 무기한선물 일봉, 펀딩비."""
import concurrent.futures as cf, io, json, re, sys, threading, time, urllib.parse, zipfile
from pathlib import Path
import pandas as pd, requests
D = Path(__file__).resolve().parent.parent / "data"
D.mkdir(exist_ok=True)
API = "https://data-api.binance.vision/api/v3/"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"

_tl = threading.local()                        # 스레드마다 연결을 재사용

def get(url, tries=6):
    if not hasattr(_tl, "s"): _tl.s = requests.Session()
    for i in range(tries):
        try:
            r = _tl.s.get(url, timeout=60); r.raise_for_status()
            return r.content
        except Exception as e:
            if i == tries - 1: raise
            time.sleep(2 ** i)

def ls(prefix, delim=True):
    out, marker = [], ""
    while True:
        q = {"prefix": prefix, "marker": marker}
        if delim: q["delimiter"] = "/"
        t = get(S3 + "?" + urllib.parse.urlencode(q)).decode()
        items = re.findall(r"<CommonPrefixes><Prefix>(.*?)</Prefix>" if delim else r"<Key>(.*?)</Key>", t)
        out += items
        if "<IsTruncated>true" not in t or not items: return out
        marker = items[-1]

def spot(sym):
    rows, start = [], 0
    while True:
        k = json.loads(get(f"{API}klines?symbol={urllib.parse.quote(sym)}&interval=1d&startTime={start}&limit=1000"))
        rows += k
        if len(k) < 1000: break
        start = k[-1][0] + 1
    return pd.DataFrame([[sym, r[0]] + [float(x) for x in r[1:5]] + [float(r[7]), float(r[10])] for r in rows],
                        columns=["sym", "t", "o", "h", "l", "c", "qv", "tbqv"])

def zcsv(key, cols, names):
    z = zipfile.ZipFile(io.BytesIO(get(S3 + "/" + urllib.parse.quote(key))))
    d = pd.read_csv(z.open(z.namelist()[0]), header=None, low_memory=False)
    if not str(d.iloc[0, 0]).isdigit(): d = d.iloc[1:]
    d = d[cols].astype(float); d.columns = names
    d.insert(0, "sym", key.split("/")[5])
    return d

def pool(f, xs, n=48):
    out = []
    with cf.ThreadPoolExecutor(n) as ex:
        for i, r in enumerate(ex.map(f, xs)):
            out.append(r)
            if i % 2000 == 0: print(f.__name__, i, len(xs), flush=True)
    return pd.concat(out, ignore_index=True)

def fund(k): return zcsv(k, [0, 2], ["t", "rate"])
def fut(k): return zcsv(k, [0, 1, 2, 3, 4, 7], ["t", "o", "h", "l", "c", "qv"])

def futures(name):
    base, f, tail = {"fund": ("data/futures/um/monthly/fundingRate/", fund, ""),
                     "fut": ("data/futures/um/monthly/klines/", fut, "1d/")}[name]
    ss = [p for p in ls(base) if p.endswith("USDT/")]
    with cf.ThreadPoolExecutor(24) as ex:
        keys = [k for l in ex.map(lambda p: ls(p + tail, False), ss) for k in l if k.endswith(".zip")]
    print(name, "files", len(keys), flush=True)
    pool(f, keys).to_pickle(D / f"{name}.pkl")

if __name__ == "__main__":  # python3 fetch.py spot|fund|fut  (셋을 동시에 실행 가능)
    name = sys.argv[1]
    if name == "spot":
        ei = json.loads(get(API + "exchangeInfo"))
        pool(spot, [s["symbol"] for s in ei["symbols"] if s["quoteAsset"] == "USDT"], 16).to_pickle(D / "spot.pkl")
    else:
        futures(name)
    print(name, "done", flush=True)
