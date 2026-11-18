"""Listas de pares de variáveis ORIGINAIS por método, desempates, top-k, sobreposição e referência aleatória.

Regras fixadas em configs/estudo.json (antes dos rankings):
- Colunas -> variáveis pelo mapa de configs/mapa_variaveis.json; pares de colunas do MESMO atributo (indicadores
  do sexo no Abalone) são descartados; IF: escore do par de variáveis = máximo (principal) ou média
  (sensibilidade) entre os pares de colunas que o representam.
- iRF: lista principal = pares (conjuntos de tamanho 2) retornados diretamente; projeção secundária = cada
  conjunto de ordem > 2 vira os seus pares, com escore = máxima estabilidade entre os conjuntos que contêm o par.
- Controle de importância: soma dos postos individuais (1 = maior aumento de MSE); desempate pelo menor posto
  mínimo, depois pela ordem das variáveis.
- Controle de correlação: |Spearman| no treino, sem a resposta; multicoluna: máximo entre as colunas.
- Ordenação: escore decrescente; empate -> ordem lexicográfica dos índices das variáveis (reprodutível).
  iRF: estabilidade decrescente, depois prevalência decrescente (saída de summarizeInteract do iRF 2.0.0),
  depois ordem das variáveis. Regra fixada em 17/11/2026 após os testes sintéticos (estabilidade satura em 1
  com poucos preditores) e antes de qualquer ranking real. Sensibilidade: desempates aleatórios entre pares
  de mesma estabilidade, ignorando a prevalência.
"""
import itertools
import json
import re
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

RAIZ = Path(__file__).resolve().parents[1]
MAPA = json.load(open(RAIZ / "configs" / "mapa_variaveis.json"))


def variaveis(conjunto):
    return MAPA[conjunto]["variaveis_originais"]


def coluna_para_variavel(conjunto):
    cols = MAPA[conjunto]["colunas"]
    vo = MAPA[conjunto]["variavel_original"]
    out = {f"c{i + 1:02d}": vo[c] for i, c in enumerate(cols)}
    vs = variaveis(conjunto)
    out.update({f"v{i + 1}": v for i, v in enumerate(vs)})
    return out


def universo(conjunto):
    vs = variaveis(conjunto)
    return [tuple(p) for p in itertools.combinations(vs, 2)]


def chave(conjunto, a, b):
    vs = variaveis(conjunto)
    i, j = sorted([vs.index(a), vs.index(b)])
    return (vs[i], vs[j])


def ordenar(conjunto, escores, secundario=None):
    """escores: dict par -> escore (maior = mais prioritário); secundario: dict par -> desempate (maior primeiro).
    Retorna DataFrame ordenado com posto e número de pares com o mesmo escore principal."""
    vs = variaveis(conjunto)
    sec = secundario or {}
    linhas = [dict(par=p, escore=s, sec=sec.get(p, 0.0), i=vs.index(p[0]), j=vs.index(p[1])) for p, s in escores.items() if np.isfinite(s)]
    if not linhas:
        return pd.DataFrame(columns=["par", "escore", "secundario", "posto", "n_empatados"])
    d = pd.DataFrame(linhas).sort_values(["escore", "sec", "i", "j"], ascending=[False, False, True, True]).reset_index(drop=True)
    d["posto"] = np.arange(1, len(d) + 1)
    d["n_empatados"] = d.groupby("escore")["par"].transform("size")
    d = d.rename(columns={"sec": "secundario"})
    return d[["par", "escore", "secundario", "posto", "n_empatados"]]


# ---------------- leitores das saídas nativas
def _cols_rotulo_if(rot):
    return re.findall(r"c\d{2}", rot)


def lista_if(conjunto, dir_nativo, tipo="quant", agregacao="max"):
    p = Path(dir_nativo) / f"eim_{tipo}.csv"
    if not p.exists():
        return None
    d = pd.read_csv(p)
    c2v = coluna_para_variavel(conjunto)
    acum = {}
    for rot, val in zip(d["rotulo"], d["valor"]):
        cs = _cols_rotulo_if(rot)
        assert len(cs) == 2, rot
        a, b = c2v[cs[0]], c2v[cs[1]]
        if a == b:
            continue  # duas colunas do mesmo atributo
        acum.setdefault(chave(conjunto, a, b), []).append(val)
    f = np.max if agregacao == "max" else np.mean
    return ordenar(conjunto, {k: float(f(v)) for k, v in acum.items()})


def lista_irf(conjunto, dir_nativo, faixa="todas", projecao=False):
    p = Path(dir_nativo) / f"irf_interacoes_{faixa}.csv"
    if not p.exists():
        return None
    d = pd.read_csv(p)
    c2v = coluna_para_variavel(conjunto)
    esc, prev = {}, {}
    for rot, st, pv in zip(d["interacao"], d["estabilidade"], d["prevalencia"]):
        vs = [c2v[x] for x in str(rot).split("_")]
        if len(set(vs)) < len(vs):
            raise ValueError(f"conjunto com variável repetida: {rot}")
        if len(vs) == 2 and not projecao:
            k = chave(conjunto, *vs)
            if (st, pv) > (esc.get(k, -1), prev.get(k, -1)):
                esc[k], prev[k] = st, pv
        elif projecao and len(vs) >= 2:
            for a, b in itertools.combinations(vs, 2):
                k = chave(conjunto, a, b)
                if (st, pv) > (esc.get(k, -1), prev.get(k, -1)):
                    esc[k], prev[k] = st, pv
    return ordenar(conjunto, esc, prev)


def conjuntos_irf(conjunto, dir_nativo, faixa="todas"):
    p = Path(dir_nativo) / f"irf_interacoes_{faixa}.csv"
    d = pd.read_csv(p)
    c2v = coluna_para_variavel(conjunto)
    d["variaveis"] = [" & ".join(c2v[x] for x in str(r).split("_")) for r in d["interacao"]]
    return d


def lista_importancia(conjunto, csv_importancia):
    d = pd.read_csv(csv_importancia)
    c2v = coluna_para_variavel(conjunto)
    imp = d.groupby("variavel")["aumento_mse"].mean()
    imp.index = [c2v[v] for v in imp.index]
    vs = variaveis(conjunto)
    imp = imp.reindex(vs)
    # posto 1 = mais importante; empates de importância (raros) pela ordem das variáveis
    ordem = sorted(vs, key=lambda v: (-imp[v], vs.index(v)))
    posto = {v: r + 1 for r, v in enumerate(ordem)}
    linhas = []
    for a, b in itertools.combinations(vs, 2):
        linhas.append(dict(par=(a, b), soma=posto[a] + posto[b], minimo=min(posto[a], posto[b]), i=vs.index(a), j=vs.index(b)))
    d2 = pd.DataFrame(linhas).sort_values(["soma", "minimo", "i", "j"]).reset_index(drop=True)
    d2["posto"] = np.arange(1, len(d2) + 1)
    d2["escore"] = -d2["soma"]
    d2["n_empatados"] = d2.groupby(["soma", "minimo"])["par"].transform("size")  # empates após a regra fixa
    d2["n_empatados_soma"] = d2.groupby("soma")["par"].transform("size")
    return d2[["par", "escore", "posto", "n_empatados", "n_empatados_soma"]], imp


def lista_correlacao(conjunto, X_treino):
    """X_treino: DataFrame com as colunas originais da matriz (nomes do arquivo dos autores)."""
    cols = MAPA[conjunto]["colunas"]
    vo = MAPA[conjunto]["variavel_original"]
    rho = spearmanr(X_treino[cols].to_numpy(), axis=0).statistic
    rho = np.atleast_2d(rho)
    acum = {}
    for i, j in itertools.combinations(range(len(cols)), 2):
        a, b = vo[cols[i]], vo[cols[j]]
        if a == b:
            continue
        k = chave(conjunto, a, b)
        v = abs(rho[i, j]) if np.isfinite(rho[i, j]) else 0.0
        acum[k] = max(acum.get(k, 0.0), v)
    return ordenar(conjunto, acum)


# ---------------- top-k e concordância
def topk(lista, k):
    """Conjunto dos k primeiros pares, ou None se a lista tem menos de k pares (métrica indisponível)."""
    if lista is None or len(lista) < k:
        return None
    return set(lista["par"].iloc[:k])


def fronteira_empatada(lista, k):
    """True se o k-ésimo par está empatado (mesmo escore principal) com algum par fora do top-k."""
    if lista is None or len(lista) <= k:
        return False
    return bool(lista["escore"].iloc[k - 1] == lista["escore"].iloc[k])


def topk_aleatorio(lista, k, rng):
    """Top-k com desempate aleatório entre os pares empatados com o k-ésimo (sensibilidade)."""
    if lista is None or len(lista) < k:
        return None
    e = lista["escore"].to_numpy()
    fronteira = e[k - 1]
    certos = list(lista["par"][e > fronteira])
    empatados = list(lista["par"][e == fronteira])
    faltam = k - len(certos)
    esc = [empatados[i] for i in rng.choice(len(empatados), size=faltam, replace=False)]
    return set(certos) | set(esc)


def jaccard(a, b):
    if a is None or b is None:
        return np.nan
    return len(a & b) / len(a | b) if (a | b) else np.nan


def sobreposicao(a, b):
    if a is None or b is None:
        return np.nan
    return len(a & b)


def jaccard_aleatorio(N, ka, kb):
    """Distribuição e média exatas do Jaccard entre dois subconjuntos aleatórios independentes de tamanhos
    ka e kb de um universo de N pares (hipergeométrica). Referência combinatória, não validação."""
    dist = {}
    for x in range(max(0, ka + kb - N), min(ka, kb) + 1):
        p = comb(ka, x) * comb(N - ka, kb - x) / comb(N, kb)
        dist[x] = p
    media_j = sum(p * x / (ka + kb - x) for x, p in dist.items())
    media_x = sum(p * x for x, p in dist.items())
    return dict(media_jaccard=media_j, media_sobreposicao=media_x, distribuicao_sobreposicao=dist)


def jaccard_medio_par_a_par(listas):
    """Média do Jaccard entre todos os pares de listas (estabilidade interna de um método)."""
    vals = [jaccard(a, b) for a, b in itertools.combinations(listas, 2)]
    vals = [v for v in vals if np.isfinite(v)]
    return (float(np.mean(vals)) if vals else np.nan), len(vals)
