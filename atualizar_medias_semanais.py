#!/usr/bin/env python3
"""Baixa candles semanais dos ETFs internacionais e calcula as médias de 50/100/200 semanas.
Salva em data/medias_semanais.json (lido por analista_medias.html)."""
import json, sys
from datetime import datetime, timezone
from pathlib import Path

# (ETF para ler o gráfico, símbolo no Yahoo, ETF da B3 para comprar/alertar)
PARES = [
    ("SPY", "SPY", "GPUS11 / SPYI11"),
    ("VT", "VT", "MUND11"),
    ("TECK11", "TECK11.SA", "TECK11"),
    ("QQQ", "QQQ", "QQQI11"),
    ("SMH", "SMH", "CHIP11"),
]
PERIODOS = (50, 100, 200)


def rsi(c, n=14):
    """IFR de Wilder (14)."""
    out = [None] * len(c)
    if len(c) <= n:
        return out
    g = [max(c[i] - c[i - 1], 0) for i in range(1, len(c))]
    l = [max(c[i - 1] - c[i], 0) for i in range(1, len(c))]
    ag, al = sum(g[:n]) / n, sum(l[:n]) / n
    out[n] = 100 if al == 0 else 100 - 100 / (1 + ag / al)
    for i in range(n + 1, len(c)):
        ag, al = (ag * (n - 1) + g[i - 1]) / n, (al * (n - 1) + l[i - 1]) / n
        out[i] = 100 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def estocastico(h, l, c, n=14, s=3):
    """Estocástico lento (14,3,3): %K suavizado por média de 3."""
    raw = [None] * len(c)
    for i in range(n - 1, len(c)):
        hh, ll = max(h[i - n + 1:i + 1]), min(l[i - n + 1:i + 1])
        raw[i] = 50 if hh == ll else (c[i] - ll) / (hh - ll) * 100
    out = [None] * len(c)
    for i in range(n + s - 2, len(c)):
        out[i] = sum(raw[i - s + 1:i + 1]) / s
    return out


def freq(r, k, limite=35):
    """% das semanas do histórico com RSI e Estoc. ambos <= aos atuais.
    Só calcula se os dois estiverem abaixo do limite; senão devolve None."""
    pares = [(a, b) for a, b in zip(r, k) if a is not None and b is not None]
    if not pares or not (pares[-1][0] < limite and pares[-1][1] < limite):
        return None
    ra, ka = pares[-1]
    return round(100 * sum(1 for a, b in pares if a <= ra and b <= ka) / len(pares), 1)


def calcular(ref, b3, datas, fechos, maximas, minimas):
    """fechos: fechamentos semanais (o último é a semana em andamento)."""
    n, preco = len(fechos), fechos[-1]
    ma = {p: (sum(fechos[-p:]) / p if n >= p else None) for p in PERIODOS}
    dist = {p: (round((preco / m - 1) * 100, 2) if m else None) for p, m in ma.items()}
    topo = max(fechos[-52:])
    r, k = rsi(fechos), estocastico(maximas, minimas, fechos)
    return {"rsi": round(r[-1], 1) if r[-1] is not None else None,
            "stoch": round(k[-1], 1) if k[-1] is not None else None,
            "freq": freq(r, k),
            "ref": ref, "b3": b3, "preco": round(preco, 2), "data": datas[-1], "semanas": n,
            "ma": {str(p): (round(m, 2) if m else None) for p, m in ma.items()},
            "dist": {str(p): d for p, d in dist.items()},
            "queda52": round((preco / topo - 1) * 100, 2)}


def main():
    import yfinance as yf
    ativos, falhou = [], []
    for ref, sym, b3 in PARES:
        try:
            df = yf.Ticker(sym).history(period="max", interval="1wk", auto_adjust=False, actions=False)
            df = df.dropna(subset=["Close"])
            if df.empty:
                raise ValueError("sem dados")
            datas = [d.strftime("%Y-%m-%d") for d in df.index]
            ativos.append(calcular(ref, b3, datas, [float(c) for c in df["Close"]],
                                   [float(x) for x in df["High"]], [float(x) for x in df["Low"]]))
        except Exception as e:
            print(f"falhou {ref}: {e}", file=sys.stderr)
            falhou.append(ref)
    Path("data").mkdir(exist_ok=True)
    Path("data/medias_semanais.json").write_text(json.dumps(
        {"updated": datetime.now(timezone.utc).isoformat(), "ativos": ativos, "falhou": falhou},
        ensure_ascii=False))
    print(f"ok: {len(ativos)} | falhou: {falhou}")
    if not ativos:
        sys.exit(1)


if __name__ == "__main__":
    main()
