"""Parte II: listas de pares por método, top-k, concordância entre métodos, frequência de seleção,
estabilidade (sementes e subamostras), empates e referência aleatória.

Listas (pares de variáveis originais):
  if_quant, if_qual         EIM do IF (floresta própria da EIM; Abalone: máximo entre colunas)
  irf                       pares retornados diretamente pelo iRF, faixa 'todas' (principal)
  irf_superior, irf_inferior  faixas da resposta (saídas separadas)
  irf_proj                  projeção secundária dos conjuntos de ordem > 2 (faixa 'todas')
  ctrl_importancia          soma dos postos da importância por permutação do RF (validação interna)
  ctrl_correlacao           |Spearman| entre preditores no treino
Sensibilidades: if_quant_media / if_qual_media no Abalone; desempates aleatórios na fronteira.
Uso: python3 scripts/06_analisar_interacoes.py
"""
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
import pares as PR  # noqa: E402

CFG = json.load(open(RAIZ / "configs" / "estudo.json"))
BR = RAIZ / "resultados" / "brutos"
TAB = RAIZ / "resultados" / "tabelas"
TAB.mkdir(parents=True, exist_ok=True)
KS = [CFG["pares"]["k_principal"], CFG["pares"]["k_sensibilidade"]]
LISTAS = ["if_quant", "if_qual", "irf", "irf_superior", "irf_inferior", "irf_proj", "ctrl_importancia", "ctrl_correlacao"]
PRINCIPAIS = ["if_quant", "if_qual", "irf", "ctrl_importancia", "ctrl_correlacao"]
COMPARACOES = [("if_quant", "irf"), ("if_qual", "irf"), ("if_quant", "if_qual"),
               ("if_quant", "ctrl_importancia"), ("if_qual", "ctrl_importancia"), ("irf", "ctrl_importancia"),
               ("if_quant", "ctrl_correlacao"), ("if_qual", "ctrl_correlacao"), ("irf", "ctrl_correlacao"),
               ("ctrl_importancia", "ctrl_correlacao"),
               ("irf_superior", "irf"), ("irf_inferior", "irf"), ("irf_superior", "irf_inferior"),
               ("if_quant", "irf_superior"), ("if_quant", "irf_inferior"), ("irf_proj", "irf")]
RNG = np.random.default_rng(2026)
N_DESEMPATES = 2000


def carregar_X(c):
    d = pd.read_csv(RAIZ / "data" / "processed" / f"{c}.csv")
    return d


def particoes(c):
    return json.load(open(RAIZ / "data" / "processed" / "particoes" / f"{c}.json"))


def listas_de(c, dirs, linhas_treino, X):
    """dirs: dict metodo -> diretório da tarefa. Retorna dict nome -> DataFrame ordenado (ou None)."""
    L = {}
    dif, dirf, drf = (Path(dirs[m]) / "nativo" if dirs.get(m) else None for m in ("if", "irf", "rf"))
    if dif is not None and dif.exists():
        L["if_quant"] = PR.lista_if(c, dif, "quant", "max")
        L["if_qual"] = PR.lista_if(c, dif, "qual", "max")
        if c == "abalone":
            L["if_quant_media"] = PR.lista_if(c, dif, "quant", "mean")
            L["if_qual_media"] = PR.lista_if(c, dif, "qual", "mean")
    if dirf is not None and dirf.exists():
        L["irf"] = PR.lista_irf(c, dirf, "todas")
        L["irf_superior"] = PR.lista_irf(c, dirf, "superior")
        L["irf_inferior"] = PR.lista_irf(c, dirf, "inferior")
        L["irf_proj"] = PR.lista_irf(c, dirf, "todas", projecao=True)
    if drf is not None and (drf / "rf_importancia_permutacao.csv").exists():
        L["ctrl_importancia"], _ = PR.lista_importancia(c, drf / "rf_importancia_permutacao.csv")
    L["ctrl_correlacao"] = PR.lista_correlacao(c, X.iloc[np.asarray(linhas_treino) - 1])
    return L


def registrar_rankings(c, origem, variante, L, out):
    for nome, d in L.items():
        if d is None:
            continue
        for _, r in d.iterrows():
            out.append(dict(conjunto=c, origem=origem, variante=variante, lista=nome, posto=int(r["posto"]),
                            variavel_a=r["par"][0], variavel_b=r["par"][1], escore=r["escore"],
                            secundario=r.get("secundario", np.nan), n_empatados_escore=int(r["n_empatados"])))


rank_out, tk_out, conc_out, freq_out, estab_out, ref_out, des_out, curva_out, faltas = [], [], [], [], [], [], [], [], []
listas_por = {}  # (c, origem, variante) -> L
for c in CFG["conjuntos"]:
    X = carregar_X(c)
    Pp = particoes(c)
    N = len(PR.universo(c))
    for k in KS:
        r = PR.jaccard_aleatorio(N, k, k)
        ref_out.append(dict(conjunto=c, N_pares=N, k=k, jaccard_esperado_aleatorio=r["media_jaccard"],
                            sobreposicao_esperada_aleatoria=r["media_sobreposicao"],
                            p_sobreposicao_maxima=r["distribuicao_sobreposicao"].get(k, 0.0)))
    # ---- partições externas
    for e in Pp["externas"]:
        rr, ff = e["repeticao"], e["fold"]
        treino = sorted(set(range(1, Pp["n"] + 1)) - set(e["teste"]))
        dirs = {m: BR / "externo" / f"{c}__{m}__r{rr}f{ff}" for m in ("if", "irf", "rf")}
        for m, d in dirs.items():
            if not (d / "info.json").exists():
                faltas.append(str(d.relative_to(RAIZ)))
                dirs[m] = None
        L = listas_de(c, dirs, treino, X)
        listas_por[(c, "externo", f"r{rr}f{ff}")] = L
        registrar_rankings(c, "externo", f"r{rr}f{ff}", L, rank_out)
    # ---- estabilidade
    E = CFG["estabilidade"]
    rr, ff = E["particao_designada"]["repeticao"], E["particao_designada"]["fold"]
    des = next(x for x in Pp["externas"] if x["repeticao"] == rr and x["fold"] == ff)
    treino_des = sorted(set(range(1, Pp["n"] + 1)) - set(des["teste"]))
    variantes = [("semente2026", {m: BR / "externo" / f"{c}__{m}__r{rr}f{ff}" for m in ("if", "irf", "rf")}, treino_des)]
    for s in CFG["sementes_algoritmo"]["estabilidade_extras"]:
        variantes.append((f"semente{s}", {m: BR / "estabilidade" / f"{c}__{m}__semente{s}" for m in ("if", "irf", "rf")}, treino_des))
    for i, sub in enumerate(Pp["estabilidade"]["subamostras"], start=1):
        variantes.append((f"sub{i:02d}", {m: BR / "estabilidade" / f"{c}__{m}__sub{i:02d}" for m in ("if", "irf", "rf")}, sub))
    for nome, dirs, linhas in variantes:
        for m, d in list(dirs.items()):
            if not (Path(d) / "info.json").exists():
                faltas.append(str(Path(d).relative_to(RAIZ)))
                dirs[m] = None
        L = listas_de(c, dirs, linhas, X)
        listas_por[(c, "estabilidade", nome)] = L
        if nome != "semente2026":
            registrar_rankings(c, "estabilidade", nome, L, rank_out)

# ---- top-k, disponibilidade, empates, concordância por partição externa
for (c, origem, variante), L in listas_por.items():
    for k in KS:
        for nome in LISTAS + ["if_quant_media", "if_qual_media"]:
            d = L.get(nome)
            if nome not in L:
                continue
            t = PR.topk(d, k)
            tk_out.append(dict(conjunto=c, origem=origem, variante=variante, lista=nome, k=k,
                               n_retornados=0 if d is None else len(d), disponivel=t is not None,
                               fronteira_empatada=PR.fronteira_empatada(d, k),
                               pares=" | ".join(f"{a}×{b}" for a, b in sorted(t)) if t else ""))
        for a, b in COMPARACOES:
            ta, tb = PR.topk(L.get(a), k), PR.topk(L.get(b), k)
            linha = dict(conjunto=c, origem=origem, variante=variante, k=k, lista_a=a, lista_b=b,
                         sobreposicao=PR.sobreposicao(ta, tb), jaccard=PR.jaccard(ta, tb),
                         disponivel=ta is not None and tb is not None)
            # sensibilidade aos empates na fronteira (desempates aleatórios; iRF ignora a prevalência)
            if linha["disponivel"] and (PR.fronteira_empatada(L[a], k) or PR.fronteira_empatada(L[b], k)):
                js = [PR.jaccard(PR.topk_aleatorio(L[a], k, RNG), PR.topk_aleatorio(L[b], k, RNG)) for _ in range(N_DESEMPATES)]
                linha.update(jaccard_desempate_min=float(np.min(js)), jaccard_desempate_medio=float(np.mean(js)),
                             jaccard_desempate_max=float(np.max(js)))
            conc_out.append(linha)
    if origem == "externo":
        N = len(PR.universo(c))
        for a, b in [("if_quant", "irf"), ("if_qual", "irf"), ("if_quant", "if_qual")]:
            for k in range(1, N + 1):
                ta, tb = PR.topk(L.get(a), k), PR.topk(L.get(b), k)
                curva_out.append(dict(conjunto=c, variante=variante, lista_a=a, lista_b=b, k=k, jaccard=PR.jaccard(ta, tb),
                                      jaccard_aleatorio=PR.jaccard_aleatorio(N, k, k)["media_jaccard"]))

TK = pd.DataFrame(tk_out)
CO = pd.DataFrame(conc_out)
TK.to_csv(TAB / "topk_listas.csv", index=False)
CO.to_csv(TAB / "concordancia_por_particao.csv", index=False)
pd.DataFrame(rank_out).to_csv(TAB / "rankings_completos.csv.gz", index=False, compression="gzip")
pd.DataFrame(ref_out).to_csv(TAB / "referencia_aleatoria.csv", index=False)
pd.DataFrame(curva_out).to_csv(TAB / "curva_jaccard_k.csv", index=False)

# ---- frequência de seleção de cada par (10 partições externas; 20 subamostras)
for c in CFG["conjuntos"]:
    for origem, prefixo in [("externo", "r"), ("estabilidade", "sub")]:
        vs = [v for (cc, o, v) in listas_por if cc == c and o == origem and v.startswith(prefixo)]
        for k in KS:
            for nome in LISTAS:
                tops = [PR.topk(listas_por[(c, origem, v)].get(nome), k) for v in vs]
                disp = [t for t in tops if t is not None]
                for par in PR.universo(c):
                    freq_out.append(dict(conjunto=c, origem=origem, k=k, lista=nome, variavel_a=par[0], variavel_b=par[1],
                                         n_listas=len(disp), n_selecionado=sum(par in t for t in disp),
                                         frequencia=(sum(par in t for t in disp) / len(disp)) if disp else np.nan))
FR = pd.DataFrame(freq_out)
FR.to_csv(TAB / "frequencia_selecao_pares.csv", index=False)

# ---- estabilidade dentro do método vs concordância entre métodos (partição designada)
for c in CFG["conjuntos"]:
    subs = sorted(v for (cc, o, v) in listas_por if cc == c and o == "estabilidade" and v.startswith("sub"))
    sems = sorted(v for (cc, o, v) in listas_por if cc == c and o == "estabilidade" and v.startswith("semente"))
    for k in KS:
        for nome in LISTAS:
            for tipo, vs in [("subamostras", subs), ("sementes", sems)]:
                tops = [PR.topk(listas_por[(c, "estabilidade", v)].get(nome), k) for v in vs]
                j, npares = PR.jaccard_medio_par_a_par(tops)
                estab_out.append(dict(conjunto=c, k=k, lista=nome, tipo="dentro_do_metodo", variacao=tipo, jaccard_medio=j,
                                      n_comparacoes=npares, n_listas_disponiveis=sum(t is not None for t in tops), n_listas=len(tops)))
        for a, b in COMPARACOES[:10]:
            js = [PR.jaccard(PR.topk(listas_por[(c, "estabilidade", v)].get(a), k), PR.topk(listas_por[(c, "estabilidade", v)].get(b), k)) for v in subs]
            js = [x for x in js if np.isfinite(x)]
            estab_out.append(dict(conjunto=c, k=k, lista=f"{a} vs {b}", tipo="entre_metodos", variacao="mesma subamostra",
                                  jaccard_medio=float(np.mean(js)) if js else np.nan, jaccard_min=min(js) if js else np.nan,
                                  jaccard_max=max(js) if js else np.nan, n_comparacoes=len(js)))
ES = pd.DataFrame(estab_out)
ES.to_csv(TAB / "estabilidade_vs_concordancia.csv", index=False)

# ---- estabilidade interna do iRF (bootstraps) dos pares do top-k, separada da externa
irf_int = []
for (c, origem, variante), L in listas_por.items():
    for nome in ["irf", "irf_superior", "irf_inferior"]:
        d = L.get(nome)
        if d is None or not len(d):
            continue
        for k in KS:
            irf_int.append(dict(conjunto=c, origem=origem, variante=variante, lista=nome, k=k, n_pares_retornados=len(d),
                                n_pares_estabilidade_1=int((d["escore"] >= 1).sum()),
                                estabilidade_min_topk=float(d["escore"].iloc[:k].min()) if len(d) >= k else np.nan,
                                estabilidade_k_mais_1=float(d["escore"].iloc[k]) if len(d) > k else np.nan))
pd.DataFrame(irf_int).to_csv(TAB / "irf_estabilidade_interna.csv", index=False)

# ---- resumo principal (partições externas)
res = (CO[(CO.origem == "externo")].groupby(["conjunto", "k", "lista_a", "lista_b"])
       .agg(jaccard_medio=("jaccard", "mean"), jaccard_min=("jaccard", "min"), jaccard_max=("jaccard", "max"),
            sobreposicao_media=("sobreposicao", "mean"), n_particoes_disponiveis=("disponivel", "sum"),
            n_particoes=("disponivel", "size"), n_com_fronteira_empatada=("jaccard_desempate_medio", lambda s: int(s.notna().sum())),
            jaccard_desempate_medio=("jaccard_desempate_medio", "mean"))
       .reset_index())
ref = pd.DataFrame(ref_out)[["conjunto", "k", "N_pares", "jaccard_esperado_aleatorio"]]
res = res.merge(ref, on=["conjunto", "k"], how="left")
res.to_csv(TAB / "concordancia_resumo.csv", index=False)
disp = TK[TK.origem == "externo"].groupby(["conjunto", "lista", "k"]).agg(
    particoes=("disponivel", "size"), disponiveis=("disponivel", "sum"), retornados_min=("n_retornados", "min"),
    retornados_max=("n_retornados", "max"), fronteira_empatada=("fronteira_empatada", "sum")).reset_index()
disp.to_csv(TAB / "disponibilidade_listas.csv", index=False)
json.dump(sorted(set(faltas)), open(TAB / "interacoes_faltas.json", "w"), indent=1)
print("faltando:", len(set(faltas)))
print(res[(res.k == 3) & res.lista_a.isin(["if_quant", "if_qual"]) & (res.lista_b == "irf")].to_string(index=False))
