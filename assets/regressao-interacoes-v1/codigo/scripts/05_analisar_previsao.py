"""Parte I: desempenho preditivo externo (RMSE principal, MAE, R²), diferenças pareadas e custo.

Incerteza das diferenças: t reamostrado corrigido (Nadeau & Bengio 2003): para J = 10 partições (5 folds x 2
repetições), var_corr = (1/J + n_teste/n_treino) * s², gl = J - 1. Os folds compartilham dados, então
não se usa o t simples. Intervalos que incluem zero NÃO indicam equivalência.
Saídas em resultados/tabelas/. Uso: python3 scripts/05_analisar_previsao.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
CFG = json.load(open(RAIZ / "configs" / "estudo.json"))
BR = RAIZ / "resultados" / "brutos"
TAB = RAIZ / "resultados" / "tabelas"
TAB.mkdir(parents=True, exist_ok=True)
METODOS = ["media", "rf", "if", "rsrf", "irf", "prf"]
NOMES = {"media": "Média do treino", "rf": "RF", "if": "IF", "rsrf": "RSRF", "irf": "iRF", "prf": "PRF"}
J = CFG["particoes"]["folds_externos"] * CFG["particoes"]["repeticoes"]

prev, por_part, custo, faltas = [], [], [], []
for c in CFG["conjuntos"]:
    for m in METODOS:
        for r in range(1, CFG["particoes"]["repeticoes"] + 1):
            for f in range(1, CFG["particoes"]["folds_externos"] + 1):
                d = BR / "externo" / f"{c}__{m}__r{r}f{f}"
                if not (d / "pred_teste.csv").exists():
                    faltas.append(str(d.relative_to(RAIZ)))
                    continue
                p = pd.read_csv(d / "pred_teste.csv")
                info = json.load(open(d / "info.json"))
                p.insert(0, "fold", f); p.insert(0, "repeticao", r); p.insert(0, "metodo", m); p.insert(0, "conjunto", c)
                prev.append(p)
                e = p["y"] - p["previsao"]
                sst = np.sum((p["y"] - p["y"].mean()) ** 2)
                por_part.append(dict(conjunto=c, metodo=m, repeticao=r, fold=f, n_teste=len(p), n_treino=info.get("n_treino"),
                                     rmse=float(np.sqrt(np.mean(e ** 2))), mae=float(np.mean(np.abs(e))), r2=float(1 - np.sum(e ** 2) / sst),
                                     cfg=json.dumps(info.get("ajuste", {}), ensure_ascii=False) if "ajuste" in info else "",
                                     segundos_ajuste_final=info.get("segundos_ajuste"), segundos_extracao=info.get("segundos_extracao"),
                                     segundos_previsao=info.get("segundos_previsao")))
        # custo da seleção interna
        ti, n_cfg = 0.0, set()
        for di in (BR / "interno").glob(f"{c}__{m}__r*f*__i*"):
            if (di / "info.json").exists():
                inf = json.load(open(di / "info.json"))
                for k, v in (inf.get("tempos") or {}).items():
                    n_cfg.add(k)
                    ti += v.get("segundos_ajuste", 0) + v.get("segundos_previsao", 0)
                if m == "irf" and inf.get("tempos"):
                    ti += list(inf["tempos"].values())[0].get("segundos_ajuste_compartilhado", 0)
        custo.append(dict(conjunto=c, metodo=m, configuracoes_na_grade=len(n_cfg), segundos_selecao_interna=ti))

if not prev:
    raise SystemExit(f"sem previsões externas; faltando {len(faltas)}")
P = pd.concat(prev, ignore_index=True)
P.to_csv(TAB / "previsoes_externas.csv.gz", index=False, compression="gzip")
D = pd.DataFrame(por_part)
D.to_csv(TAB / "previsao_por_particao.csv", index=False)

# resumo por método
res = D.groupby(["conjunto", "metodo"]).agg(rmse_medio=("rmse", "mean"), rmse_min=("rmse", "min"), rmse_max=("rmse", "max"),
                                            mae_medio=("mae", "mean"), r2_medio=("r2", "mean"), n_particoes=("rmse", "size"),
                                            segundos_ajuste_final_medio=("segundos_ajuste_final", "mean"),
                                            segundos_extracao_medio=("segundos_extracao", "mean")).reset_index()
res = res.merge(pd.DataFrame(custo), on=["conjunto", "metodo"], how="left")
res.to_csv(TAB / "previsao_resumo.csv", index=False)


def nb_corrigido(dif, n_te, n_tr, nivel=0.95):
    dif = np.asarray(dif, float)
    Jx = len(dif)
    s2 = np.var(dif, ddof=1)
    se = np.sqrt((1 / Jx + n_te / n_tr) * s2)
    t = stats.t.ppf(0.5 + nivel / 2, Jx - 1)
    m = dif.mean()
    return m, se, m - t * se, m + t * se


pares = [(a, b) for i, a in enumerate(METODOS) for b in METODOS[i + 1:]]
linhas = []
for c in CFG["conjuntos"]:
    Dc = D[D.conjunto == c]
    for a, b in pares:
        A = Dc[Dc.metodo == a].set_index(["repeticao", "fold"])
        B = Dc[Dc.metodo == b].set_index(["repeticao", "fold"])
        idx = A.index.intersection(B.index)
        if len(idx) < 2:
            continue
        for met in ["rmse", "mae"]:
            dif = (A.loc[idx, met] - B.loc[idx, met]).to_numpy()
            m, se, lo, hi = nb_corrigido(dif, A.loc[idx, "n_teste"].mean(), A.loc[idx, "n_treino"].mean())
            linhas.append(dict(conjunto=c, metodo_a=a, metodo_b=b, metrica=met, diferenca_media_a_menos_b=m, ep_corrigido=se,
                               ic95_inf=lo, ic95_sup=hi, dif_min=dif.min(), dif_max=dif.max(), n_particoes=len(dif),
                               particoes_a_menor=int((dif < 0).sum()),
                               leitura=("a < b nesta avaliação" if hi < 0 else "a > b nesta avaliação" if lo > 0 else
                                        "não foi demonstrada diferença nesta avaliação")))
        # diferença pareada por observação (MSE agregado por repetição): só descritiva
        for r in range(1, CFG["particoes"]["repeticoes"] + 1):
            pa = P[(P.conjunto == c) & (P.metodo == a) & (P.repeticao == r)].set_index("linha")
            pb = P[(P.conjunto == c) & (P.metodo == b) & (P.repeticao == r)].set_index("linha")
            ii = pa.index.intersection(pb.index)
            if len(ii):
                dse = (pa.loc[ii, "y"] - pa.loc[ii, "previsao"]) ** 2 - (pb.loc[ii, "y"] - pb.loc[ii, "previsao"]) ** 2
                linhas.append(dict(conjunto=c, metodo_a=a, metodo_b=b, metrica=f"dif_erro_quadratico_obs_rep{r}",
                                   diferenca_media_a_menos_b=float(dse.mean()), n_particoes=len(ii),
                                   leitura="descritiva (observações de uma repetição; sem inferência)"))
pd.DataFrame(linhas).to_csv(TAB / "previsao_diferencas_pareadas.csv", index=False)
json.dump({"faltando": faltas}, open(TAB / "previsao_faltas.json", "w"), indent=1)
print("partições:", len(D), "faltando:", len(faltas))
print(res[["conjunto", "metodo", "rmse_medio", "rmse_min", "rmse_max", "r2_medio"]].to_string(index=False))
