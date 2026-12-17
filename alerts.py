"""Búsquedas diarias de bolsa -> Telegram + listas en la app.
Compra: acciones del S&P 500, Nasdaq 100, bolsa española y alemana (divergencia alcista en valles del MACD).
Venta: valores de tus listas de favoritos (rotura bajista tras 2 días de MACD bajando)."""
import io, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests

MADRID = ZoneInfo("Europe/Madrid")
MAX_WORKERS = int(os.environ.get("MAX_WORKERS", 6))
LISTA_BUSQUEDA = re.compile(r"(Compra|Venta) - \d{4}-\d{2}-\d{2}")
WORKER = os.environ.get("WORKER_URL", "").strip().rstrip("/")
if WORKER and not WORKER.startswith("http"): WORKER = "https://" + WORKER
KEY = os.environ.get("APP_KEY", "").strip()
S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0"})

# ---------- datos ----------
def datos(sym):
    for intento in range(3):
        try:
            r = S.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}",
                      params={"range": "2y", "interval": "1d"}, timeout=20)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(2 * (intento + 1)); continue
            if r.status_code != 200: return None
            res = r.json()["chart"]["result"][0]
            q = res["indicators"]["quote"][0]
            filas = [(t, q["open"][i], q["high"][i], q["low"][i], q["close"][i])
                     for i, t in enumerate(res["timestamp"])
                     if None not in (q["open"][i], q["high"][i], q["low"][i], q["close"][i])]
            return {"f": [datetime.utcfromtimestamp(x[0]).strftime("%Y-%m-%d") for x in filas],
                    "h": [x[2] for x in filas], "l": [x[3] for x in filas], "c": [x[4] for x in filas],
                    "meta": res["meta"]}
        except Exception:
            time.sleep(1)
    return None

def tabla_wiki(url, col):
    import pandas as pd
    html = S.get(url, timeout=60).text
    for t in pd.read_html(io.StringIO(html)):
        if col in t.columns:
            return {str(x).strip().replace(".", "-") for x in t[col].dropna()}
    return set()

def universo_indices():
    """S&P 500 y Nasdaq 100 (solo acciones) desde Wikipedia."""
    out = set()
    for url, col in (("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", "Symbol"),
                     ("https://en.wikipedia.org/wiki/Nasdaq-100", "Ticker")):
        try: out |= tabla_wiki(url, col)
        except Exception as e: print("Wikipedia no disponible:", url, e)
    return {x for x in out if re.fullmatch(r"[A-Z0-9-]+", x)}

def universo_screener():
    """Acciones (el screener de equity excluye ETF y fondos) de Madrid (MCE), XETRA (GER) y BME Growth (MAB)."""
    out = set()
    try:
        import yfinance as yf
    except Exception as e:
        print("yfinance no disponible:", e); return out
    for bolsa in ("MCE", "GER", "MAB"):
        antes = len(out)
        try:
            off = 0
            while True:
                r = yf.screen(yf.EquityQuery("eq", ["exchange", bolsa]), offset=off, size=250,
                              sortField="intradaymarketcap", sortAsc=False)
                qs = r.get("quotes", [])
                out |= {x["symbol"] for x in qs if x.get("symbol")}
                off += 250
                if len(qs) < 250 or off >= r.get("total", 0): break
        except Exception as e:
            print(f"Screener {bolsa} no disponible:", e)
        print(f"  {bolsa}: {len(out) - antes} valores nuevos", flush=True)
    return out

def universo_extra():
    with open(os.path.join(os.path.dirname(__file__), "universo_extra.txt")) as f:
        return {l.strip() for l in f if l.strip() and not l.startswith("#")}

# ---------- MACD y búsquedas ----------
def ema(v, n):
    k, out = 2 / (n + 1), [None] * len(v)
    e = sum(v[:n]) / n
    out[n - 1] = e
    for i in range(n, len(v)):
        e = v[i] * k + e * (1 - k)
        out[i] = e
    return out

def macd(c):
    e12, e26 = ema(c, 12), ema(c, 26)
    return [None] * 25 + [a - b for a, b in zip(e12[25:], e26[25:])]

def scan1(m, lo):
    """Valle = tramo continuo con MACD < 0. Hoy: MACD < 0 y subiendo. Divergencia alcista:
    el valle anterior tiene un MACD mínimo MÁS BAJO que el actual, pero un precio mínimo MÁS ALTO."""
    if len(m) < 80 or m[-1] is None or m[-2] is None: return None
    if not (m[-1] < 0 and m[-1] > m[-2]): return None
    n = len(m)
    i = n - 1
    while i >= 0 and m[i] is not None and m[i] < 0: i -= 1       # i = último día fuera del valle actual
    while i >= 0 and m[i] is not None and m[i] >= 0: i -= 1      # saltar la onda positiva
    if i < 0 or m[i] is None: return None
    j = i
    while j >= 0 and m[j] is not None and m[j] < 0: j -= 1       # valle anterior = j+1 .. i
    a = n - 1
    while m[a - 1] is not None and m[a - 1] < 0: a -= 1          # valle actual = a .. n-1
    mp, mc = min(m[j + 1:i + 1]), min(m[a:])
    lp, lc = min(lo[j + 1:i + 1]), min(lo[a:])
    return (mp, mc, lp, lc) if mp < mc and lp > lc else None

def scan2(m, hi, lo, f):
    """2 días seguidos con el MACD bajando; hoy (1 a 4 días después) el máximo < mínimo de esos 2 días."""
    hoy = len(m) - 1
    for d2 in range(hoy - 4, hoy):
        d1 = d2 - 1
        if d1 < 1 or m[d1 - 1] is None: continue
        if not (m[d1] < m[d1 - 1] and m[d2] < m[d1]): continue
        piso = min(lo[d1], lo[d2])
        if hi[hoy] < piso and all(hi[k] >= piso for k in range(d2 + 1, hoy)):
            return f[d1], f[d2], piso, hi[hoy]
    return None

def procesar(arg):
    sym, h1, h2 = arg
    d = datos(sym)
    if not d or len(d["c"]) < 90: return ("__SIN_DATOS__", sym)
    m = macd(d["c"])
    r1 = scan1(m, d["l"]) if h1 else None
    r2 = scan2(m, d["h"], d["l"], d["f"]) if h2 else None
    if not (r1 or r2): return None
    return sym, d["meta"].get("shortName") or sym, d["c"][-1], d["meta"].get("currency", ""), r1, r2

# ---------- salida ----------
def telegram(texto):
    t, c = os.environ["TELEGRAM_TOKEN"], os.environ["TELEGRAM_CHAT_ID"]
    def enviar(x):
        if x.strip():
            requests.post(f"https://api.telegram.org/bot{t}/sendMessage",
                          json={"chat_id": c, "text": x}, timeout=30).raise_for_status()
    bloque = ""
    for l in texto.split("\n"):
        if len(bloque) + len(l) > 3800: enviar(bloque); bloque = ""
        bloque += l + "\n"
    enviar(bloque)

def api(metodo, ruta, **kw):
    r = requests.request(metodo, WORKER + ruta, headers={"x-key": KEY}, timeout=30, **kw)
    r.raise_for_status()
    return r.json()

def main():
    if "--test" in sys.argv:
        telegram("Prueba: los avisos de bolsa funcionan."); return
    ahora = datetime.now(MADRID)
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and ahora.hour != 22:
        print("No son las 22:xx en Madrid; salgo."); return
    hoy = ahora.date().isoformat()
    listas = api("GET", "/lists") if WORKER else {}
    favs = sorted({s for n, v in listas.items() if not LISTA_BUSQUEDA.fullmatch(n) for s in v})
    h1 = "--favoritas" not in sys.argv
    uni = set()
    if h1:
        idx, scr, extra = universo_indices(), universo_screener(), universo_extra()
        print(f"S&P500+Nasdaq100: {len(idx)} · Madrid+XETRA: {len(scr)} · extra: {len(extra)}", flush=True)
        uni = idx | scr | extra
    tareas = [(s, s in uni, s in favs) for s in sorted(uni | set(favs))]
    print(f"{len(tareas)} valores ({len(favs)} favoritos)", flush=True)
    res1, res2, sin_datos = [], [], []
    with ThreadPoolExecutor(MAX_WORKERS) as ex:
        for i, r in enumerate(ex.map(procesar, tareas), 1):
            if i % 500 == 0: print(f"{i}/{len(tareas)}", flush=True)
            if not r: continue
            if r[0] == "__SIN_DATOS__": sin_datos.append(r[1]); continue
            if r[4]: res1.append(r)
            if r[5]: res2.append(r)

    de = [x[0] for x in tareas if x[0].endswith(".DE")]; de_mal = [x for x in sin_datos if x.endswith(".DE")]
    print(f"Sin datos: {len(sin_datos)} valores. Xetra (.DE): {len(de) - len(de_mal)} con datos de {len(de)}.", flush=True)
    if de_mal: print("Xetra sin datos (puedes quitarlos de universo_extra.txt):", " ".join(de_mal[:60]), flush=True)
    if h1:
        txt = f"Compra - {hoy} (divergencia alcista en el MACD)\n" + ("\n".join(
            f"{r[0]} – {r[1]} · {r[2]:.2f} {r[3]} · mín. precio {r[4][2]:.2f} → {r[4][3]:.2f}" for r in res1)
            if res1 else "Sin resultados hoy.")
        telegram(txt)
    txt = f"Venta - {hoy} (rotura bajista en tus favoritos)\n" + ("\n".join(
        f"{r[0]} – {r[1]}: MACD bajó el {r[5][0]} y el {r[5][1]}; mínimo {r[5][2]:.2f}, hoy máximo {r[5][3]:.2f}"
        for r in res2) if res2 else "Sin resultados hoy.")
    telegram(txt)

    if WORKER:
        listas = api("GET", "/lists")                      # releer por si cambió mientras corría
        corte = (ahora.date() - timedelta(days=14)).isoformat()
        for n in list(listas):                              # borrar listas de búsqueda con más de 14 días
            if LISTA_BUSQUEDA.fullmatch(n) and n[-10:] < corte: del listas[n]
        if h1 and res1: listas[f"Compra - {hoy}"] = [r[0] for r in res1]
        if res2: listas[f"Venta - {hoy}"] = [r[0] for r in res2]
        api("PUT", "/lists", json=listas)

if __name__ == "__main__":
    main()
