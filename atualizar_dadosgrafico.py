#!/usr/bin/env python3
"""Baixa candles de 1h do Yahoo Finance e salva em data/<ATIVO>.json.
Cada execução soma os candles novos aos que já estão salvos."""
import json, sys, time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

# Edite aqui a sua lista de ativos.
LISTA = {
    "Ações": ["PSSA3", "AXIA3", "BBSE3", "ITSA4", "BBDC4", "BBDC3", "ABCB4", "EGIE3", "CPFE3", "ALOS3", "ISAE4",
              "ALUP4", "SAPR4", "KLBN4", "PETR4", "VALE3", "WEGE3", "SUZB3", "ITUB4", "B3SA3", "PRIO3", "BPAC3", "JHSF3"],
    "FIIs": ["HGLG11", "BTLG11", "GGRC11", "XPML11", "MXRF11", "KNUQ11", "PMLL11"],
    "ETFs": ["XBCI11", "SPYI11", "GDIV11", "QQQI11", "GPUS11", "TECK11", "MUND11", "AURO11", "CHIP11"],
    "Cripto": ["BTC/USD", "ETH/USD"],
}
DATA = Path("data")
PERIODO = "700d"  # o Yahoo só entrega 1h dos últimos ~730 dias


def simbolo_yahoo(s):
    return s.replace("/", "-") if "/" in s else s + ".SA"


def baixar(sym):
    df = yf.Ticker(sym).history(period=PERIODO, interval="1h", auto_adjust=False, actions=False)
    if df.empty:  # alguns ativos não têm candles de 1h no Yahoo: usa os diários
        df = yf.Ticker(sym).history(period="max", interval="1d", auto_adjust=False, actions=False)
        print(f"{sym}: sem candles de 1h, usando diários ({len(df)} candles)")
    linhas = []
    for ts, r in df.iterrows():
        if pd.isna(r["Open"]) or pd.isna(r["Close"]):
            continue
        v = 0 if pd.isna(r["Volume"]) else int(r["Volume"])
        linhas.append([int(ts.timestamp()), round(float(r["Open"]), 4), round(float(r["High"]), 4),
                       round(float(r["Low"]), 4), round(float(r["Close"]), 4), v])
    return linhas


def mesclar(antigo, novo):
    m = {l[0]: l for l in antigo}
    m.update({l[0]: l for l in novo})  # o candle mais novo substitui o parcial salvo antes
    return [m[k] for k in sorted(m)]


def main():
    DATA.mkdir(exist_ok=True)
    ok, falhou = [], []
    for lista in LISTA.values():
        for s in lista:
            arq = DATA / (s.replace("/", "-") + ".json")
            try:
                novo = baixar(simbolo_yahoo(s))
                if not novo:
                    raise ValueError("sem dados")
                antigo = json.loads(arq.read_text()) if arq.exists() else []
                arq.write_text(json.dumps(mesclar(antigo, novo), separators=(",", ":")))
                ok.append(s)
            except Exception as e:
                print(f"falhou {s}: {e}", file=sys.stderr)
                falhou.append(s)
            time.sleep(0.5)
    meta = {"updated": datetime.now(timezone.utc).isoformat(), "ok": ok, "falhou": falhou}
    (DATA / "meta.json").write_text(json.dumps(meta, ensure_ascii=False))
    print(f"ok: {len(ok)} | falhou: {len(falhou)} {falhou}")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
