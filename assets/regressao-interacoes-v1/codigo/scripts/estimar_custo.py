"""Projeção de custo a partir do piloto técnico (só tempos e memória; não lê previsões nem listas).

Medições do piloto (partição r1f1, fold interno 1):
- seleção interna: tempo de ajuste + previsão nas configurações extremas da grade, no treino interno;
  RSRF com 10 árvores (x10); iRF: um ajuste dá as 5 iterações.
- extração no treino externo: IF com EIM de 2.000 árvores (x10 para 20.000), iRF com 3 bootstraps (x10 para
  30), RF com importância nos 3 folds internos.
Extrapolações (registradas): custo linear no número de árvores/bootstraps; ajuste final no treino externo =
custo interno x (n_externo/n_interno)^1,2; estabilidade = 22 extrações por método e conjunto; margem de 15 %
para início do R e fila. Uso: python3 scripts/estimar_custo.py [--alternativas]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from importlib import import_module  # noqa: E402

T = import_module("03_tarefas")
CFG = T.CFG
BR = RAIZ / "resultados" / "brutos" / "piloto"
ESC = 1.5 ** 1.2
MARGEM = 1.15
linhas = []
for c in CFG["conjuntos"]:
    for m in ["media", "rf", "if", "rsrf", "irf"]:
        inf = json.load(open(BR / f"{c}__{m}__interno" / "info.json"))
        t = inf["tempos"]
        G = len(T.grade(m, c))
        if m == "irf":
            por_fit = list(t.values())[0]["segundos_ajuste_compartilhado"] + sum(v["segundos_previsao"] for v in t.values())
            interno = por_fit * 3 * 10
            final = por_fit * ESC
        else:
            fator = 10 if m == "rsrf" else 1
            por_cfg = np.mean([v["segundos_ajuste"] * fator + v["segundos_previsao"] * fator for v in t.values()])
            interno = por_cfg * G * 3 * 10
            final = por_cfg * ESC
        ext_cfg = 0.0
        extr = BR / f"{c}__{m}__extracao" / "info.json"
        mem = None
        if extr.exists():
            e = json.load(open(extr))
            if m == "if":
                ext_cfg = e["segundos_extracao"] * 10
            elif m == "irf":
                ext_cfg = e["segundos_extracao"] * 10
            elif m == "rf":
                ext_cfg = e["segundos_extracao"]
            mem = e.get("memoria_R_mb")
        externo = (final + ext_cfg) * 10
        estab = ext_cfg * 22 + (final * 22 if m == "irf" else 0)
        linhas.append(dict(conjunto=c, metodo=m, configuracoes=G, segundos_selecao_interna=interno, segundos_ajustes_finais=final * 10,
                           segundos_extracao_por_ajuste=ext_cfg, segundos_externo=externo, segundos_estabilidade=estab,
                           memoria_R_mb_extracao=mem, rss_kb_interno=None))
D = pd.DataFrame(linhas)
for col in ["segundos_selecao_interna", "segundos_externo", "segundos_estabilidade"]:
    D[col.replace("segundos", "cpu_h")] = D[col] / 3600 * MARGEM
D["cpu_h_total"] = D[["cpu_h_selecao_interna", "cpu_h_externo", "cpu_h_estabilidade"]].sum(axis=1)
D.to_csv(RAIZ / "auditoria" / "custo_projetado.csv", index=False)
pd.set_option("display.width", 200)
print(D[["conjunto", "metodo", "configuracoes", "cpu_h_selecao_interna", "cpu_h_externo", "cpu_h_estabilidade", "cpu_h_total"]].round(2).to_string(index=False))
print("\npor método:\n", D.groupby("metodo")[["cpu_h_selecao_interna", "cpu_h_externo", "cpu_h_estabilidade", "cpu_h_total"]].sum().round(2))
print("\npor conjunto:\n", D.groupby("conjunto")["cpu_h_total"].sum().round(2))
print("\nTOTAL projetado (CPU-h, com margem):", round(D.cpu_h_total.sum(), 1))
