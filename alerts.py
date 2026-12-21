"""Búsqueda diaria de ondas negativas del histograma MACD -> Telegram + lista en la app."""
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

def histograma_macd(c):
    e12, e26 = ema(c, 12), ema(c, 26)
    linea = [a - b for a, b in zip(e12[25:], e26[25:])]
    senal = ema(linea, 9)
    h = [None] * len(c)
    for i, (m, s) in enumerate(zip(linea, senal), 25):
        if s is not None: h[i] = m - s
    return h

def scan1(h, lo, fechas):
    """Busca el giro alcista en la onda negativa actual y lo compara con la anterior."""
    if len(h) < 80 or any(x is None for x in h[-3:]): return None
    d = len(h) - 1
    # El giro debe seguir dentro de la onda negativa, y ayer debe ser un mínimo local.
    if not (h[d] < 0 and h[d - 1] < 0 and h[d] > h[d - 1] and h[d - 1] < h[d - 2]): return None

    ondas, inicio, signo = [], None, 0
    for i, valor in enumerate(h):
        s = 0 if valor is None or valor == 0 else (1 if valor > 0 else -1)
        if s != signo:
            if signo: ondas.append((signo, inicio, i - 1))
            inicio, signo = (i, s) if s else (None, 0)
    if signo: ondas.append((signo, inicio, len(h) - 1))
    actual_i = next((i for i in range(len(ondas) - 1, -1, -1)
                     if ondas[i][0] == -1 and ondas[i][1] <= d <= ondas[i][2]), None)
    if actual_i is None: return None
    prev_i = next((i for i in range(actual_i - 1, -1, -1) if ondas[i][0] == -1), None)
    if prev_i is None or sum(1 for w in ondas[prev_i + 1:actual_i] if w[0] == 1) != 1: return None

    _, prev_a, prev_b = ondas[prev_i]
    _, cur_a, cur_b = ondas[actual_i]
    minimo_hist_anterior = min(h[prev_a:prev_b + 1])
    minimo_precio_anterior = min(lo[prev_a:prev_b + 1])
    minimo_precio_actual = min(lo[cur_a:cur_b + 1])
    if not (h[d] > minimo_hist_anterior and minimo_precio_actual < minimo_precio_anterior): return None
    return {"fecha": fechas[d], "hist": h[d], "hist_min_anterior": minimo_hist_anterior,
            "precio_min_actual": minimo_precio_actual, "precio_min_anterior": minimo_precio_anterior,
            "onda_actual": fechas[cur_a], "onda_anterior": fechas[prev_a]}

def procesar(sym):
    d = datos(sym)
    if not d or len(d["c"]) < 90: return ("__SIN_DATOS__", sym)
    h = histograma_macd(d["c"])
    r = scan1(h, d["l"], d["f"])
    if not r: return None
    return sym, d["meta"].get("shortName") or sym, d["c"][-1], d["meta"].get("currency", ""), r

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
    idx, scr, extra = universo_indices(), universo_screener(), universo_extra()
    uni = idx | scr | extra | set(favs)
    print(f"S&P500+Nasdaq100: {len(idx)} · Madrid+XETRA+BME Growth: {len(scr)} · extra: {len(extra)} · favoritos añadidos: {len(favs)}", flush=True)
    tareas = sorted(uni)
    print(f"{len(tareas)} valores", flush=True)
    resultados, sin_datos = [], []
    with ThreadPoolExecutor(MAX_WORKERS) as ex:
        for i, r in enumerate(ex.map(procesar, tareas), 1):
            if i % 500 == 0: print(f"{i}/{len(tareas)}", flush=True)
            if not r: continue
            if r[0] == "__SIN_DATOS__": sin_datos.append(r[1]); continue
            resultados.append(r)

    de = [x[0] for x in tareas if x[0].endswith(".DE")]; de_mal = [x for x in sin_datos if x.endswith(".DE")]
    print(f"Sin datos: {len(sin_datos)} valores. Xetra (.DE): {len(de) - len(de_mal)} con datos de {len(de)}.", flush=True)
    if de_mal: print("Xetra sin datos (puedes quitarlos de universo_extra.txt):", " ".join(de_mal[:60]), flush=True)
    txt = f"Compra - {hoy} (giro del histograma MACD en onda negativa)\n" + ("\n".join(
        f"{r[0]} – {r[1]} · {r[2]:.2f} {r[3]} · histograma {r[4]['hist']:.4f} > mínimo anterior {r[4]['hist_min_anterior']:.4f} · mínimo precio onda actual {r[4]['precio_min_actual']:.2f} < anterior {r[4]['precio_min_anterior']:.2f} · onda actual desde {r[4]['onda_actual']}"
        for r in resultados) if resultados else "Sin resultados hoy.")
    telegram(txt)

    if WORKER:
        listas = api("GET", "/lists")                      # releer por si cambió mientras corría
        corte = (ahora.date() - timedelta(days=14)).isoformat()
        for n in list(listas):                              # borrar listas de búsqueda con más de 14 días
            if LISTA_BUSQUEDA.fullmatch(n) and n[-10:] < corte: del listas[n]
        # Guardar también una lista vacía: distingue una búsqueda terminada sin señales
        # de una búsqueda que todavía no ha acabado o que falló.
        listas[f"Compra - {hoy}"] = [r[0] for r in resultados]
        api("PUT", "/lists", json=listas)

if __name__ == "__main__":
    main()
