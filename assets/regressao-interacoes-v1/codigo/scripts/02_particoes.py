"""Partições compartilhadas por todos os métodos (salvas e com hash ANTES de qualquer ajuste).

- Externas: 5 folds x 2 repetições, por grupo (data/processed/<conjunto>.csv, coluna "grupo").
- Internas: 3 folds por grupo dentro de cada treino externo (seleção de hiperparâmetros e validação do
  controle de importância).
- Estabilidade: no treino externo designado (repetição 1, fold 1), 20 subamostras de 80 % dos grupos,
  sem reposição.
Índices de linha 1-based (R). Saída: data/processed/particoes/<conjunto>.json e manifesto de hashes.
Uso: python3 scripts/02_particoes.py
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
CFG = json.load(open(RAIZ / "configs" / "estudo.json"))
OUT = RAIZ / "data" / "processed" / "particoes"
OUT.mkdir(parents=True, exist_ok=True)


def dividir_grupos(grupos_linhas, idx_linhas, k, rng):
    """Embaralha os grupos e corta a sequência acumulada de linhas em k partes quase iguais."""
    g = np.unique(grupos_linhas[idx_linhas])
    rng.shuffle(g)
    tam = pd.Series(grupos_linhas[idx_linhas]).value_counts().reindex(g).to_numpy()
    acum = np.cumsum(tam)
    total = acum[-1]
    corte = np.minimum((acum - tam / 2) * k // total, k - 1).astype(int)  # fold pelo ponto médio do grupo
    folds = []
    for j in range(k):
        gj = set(g[corte == j])
        folds.append(np.sort(idx_linhas[np.isin(grupos_linhas[idx_linhas], list(gj))]))
    return folds


manifesto = {}
for ic, nm in enumerate(CFG["conjuntos"]):
    d = pd.read_csv(RAIZ / "data" / "processed" / f"{nm}.csv")
    grupos = d["grupo"].to_numpy()
    n = len(d)
    todas = np.arange(n)
    P = CFG["particoes"]
    res = {"conjunto": nm, "n": n, "n_grupos": int(len(np.unique(grupos))), "base": "1-based", "externas": []}
    for r in range(1, P["repeticoes"] + 1):
        rng = np.random.default_rng([P["semente"], ic, r])
        folds = dividir_grupos(grupos, todas, P["folds_externos"], rng)
        for f, teste in enumerate(folds, start=1):
            treino = np.setdiff1d(todas, teste)
            rng_i = np.random.default_rng([P["semente"], ic, r, f])
            internos = dividir_grupos(grupos, treino, P["folds_internos"], rng_i)
            # verificações: nenhum grupo dividido
            assert not set(grupos[teste]) & set(grupos[treino])
            for j in range(len(internos)):
                tr_j = np.setdiff1d(treino, internos[j])
                assert not set(grupos[internos[j]]) & set(grupos[tr_j])
            res["externas"].append({"repeticao": r, "fold": f, "teste": (teste + 1).tolist(),
                                    "internos_validacao": [(v + 1).tolist() for v in internos]})
    # estabilidade
    E = CFG["estabilidade"]
    des = next(e for e in res["externas"] if e["repeticao"] == E["particao_designada"]["repeticao"] and e["fold"] == E["particao_designada"]["fold"])
    treino_des = np.setdiff1d(todas, np.array(des["teste"]) - 1)
    g_des = np.unique(grupos[treino_des])
    m = int(round(E["fracao_grupos"] * len(g_des)))
    subs = []
    for s in range(1, E["subamostras"] + 1):
        rng_s = np.random.default_rng([E["semente"], ic, s])
        gs = rng_s.choice(g_des, size=m, replace=False)
        linhas = np.sort(treino_des[np.isin(grupos[treino_des], gs)])
        subs.append((linhas + 1).tolist())
    res["estabilidade"] = {"particao_designada": E["particao_designada"], "fracao_grupos": E["fracao_grupos"],
                           "grupos_treino": int(len(g_des)), "grupos_por_subamostra": m, "subamostras": subs}
    p = OUT / f"{nm}.json"
    json.dump(res, open(p, "w"))
    tam = [len(e["teste"]) for e in res["externas"]]
    manifesto[nm] = {"arquivo": str(p.relative_to(RAIZ)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                     "tamanhos_teste": tam, "linhas_por_subamostra": [len(s) for s in subs][:3]}
    print(nm, n, res["n_grupos"], tam, len(subs[0]))

json.dump(manifesto, open(OUT / "manifesto_particoes.json", "w"), indent=1)
