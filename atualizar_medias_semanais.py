#!/usr/bin/env python3
"""Baixa candles semanais dos ETFs internacionais e calcula as médias de 50/100/200 semanas.
Salva em data/medias_semanais.json (lido por analista_medias.html)."""
import json, sys
from datetime import datetime, timezone
from pathlib import Path

# (ETF para ler o gráfico, símbolo no Yahoo, ETF da B3 para comprar/alertar)
PARES = [
    ("SPY", "SPY", "GPUS11"),
    ("VT", "VT", "MUND11"),
    ("TECK11", "TECK11.SA", "TECK11"),
    ("QQQI", "QQQI", "QQQI11"),
    ("SPYI", "SPYI", "SPYI11"),
    ("SMH", "SMH", "CHIP11"),
]
PERIODOS = (50, 100, 200)


def calcular(ref, b3, datas, fechos):
    """fechos: fechamentos semanais (o último é a semana em andamento)."""
    n, preco = len(fechos), fechos[-1]
    ma = {p: (sum(fechos[-p:]) / p if n >= p else None) for p in PERIODOS}
    dist = {p: (round((preco / m - 1) * 100, 2) if m else None) for p, m in ma.items()}
    topo = max(fechos[-52:])
    return {"ref": ref, "b3": b3, "preco": round(preco, 2), "data": datas[-1], "semanas": n,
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
            ativos.append(calcular(ref, b3, datas, [float(c) for c in df["Close"]]))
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
