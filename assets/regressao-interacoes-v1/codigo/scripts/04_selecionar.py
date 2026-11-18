"""Seleção de hiperparâmetros por partição externa: RMSE médio nos 3 folds internos (só observações internas
ao treino externo). Empate: primeira configuração da grade. Nunca lê o teste externo.
Saídas: configs/selecao_externa.json e resultados/tabelas/selecao_interna.csv (RMSE interno de cada
configuração e a escolhida). Uso: python3 scripts/04_selecionar.py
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
BR = RAIZ / "resultados" / "brutos" / "interno"
linhas, sel, faltas = [], {}, []
for c in CFG["conjuntos"]:
    sel[c] = {}
    for m in ["media", "rf", "if", "rsrf", "irf", "prf"]:
        g = T.grade(m, c)
        sel[c][m] = {}
        for r in range(1, CFG["particoes"]["repeticoes"] + 1):
            for f in range(1, CFG["particoes"]["folds_externos"] + 1):
                rm = []
                for cfg in g:
                    erros, ok = [], True
                    for j in range(1, CFG["particoes"]["folds_internos"] + 1):
                        p = BR / f"{c}__{m}__r{r}f{f}__i{j}" / f"pred_{cfg['cfg_id']}.csv"
                        if not p.exists():
                            ok = False
                            faltas.append(str(p.relative_to(RAIZ)))
                            continue
                        d = pd.read_csv(p)
                        erros.append(np.sqrt(np.mean((d["y"] - d["previsao"]) ** 2)))
                    v = float(np.mean(erros)) if ok else np.nan
                    rm.append(v)
                    linhas.append(dict(conjunto=c, metodo=m, repeticao=r, fold=f, cfg_id=cfg["cfg_id"], rmse_interno=v,
                                       rmse_folds=";".join(f"{e:.6g}" for e in erros), completo=ok))
                if all(np.isfinite(rm)):
                    i = int(np.argmin(rm))  # primeira ocorrência do mínimo
                    sel[c][m][f"r{r}f{f}"] = g[i]
                    linhas[-len(g) + i]["escolhida"] = True
d = pd.DataFrame(linhas)
d["escolhida"] = d.get("escolhida", False)
d["escolhida"] = d["escolhida"].fillna(False).astype(bool)
(RAIZ / "resultados" / "tabelas").mkdir(parents=True, exist_ok=True)
d.to_csv(RAIZ / "resultados" / "tabelas" / "selecao_interna.csv", index=False)
json.dump(sel, open(RAIZ / "configs" / "selecao_externa.json", "w"), indent=1)
print("faltando:", len(faltas))
for x in faltas[:20]:
    print("  ", x)
print(d[d.escolhida].groupby(["conjunto", "metodo"])["cfg_id"].agg(lambda s: ", ".join(s)).to_string())
