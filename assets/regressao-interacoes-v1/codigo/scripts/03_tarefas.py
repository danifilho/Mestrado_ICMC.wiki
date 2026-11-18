"""Gera as listas de tarefas (JSON) para o array SLURM.

Etapas:
  piloto        custo: partição (1, 1), fold interno 1, configurações extremas da grade, árvores reduzidas
                no RSRF e na EIM, poucos bootstraps no iRF (extrapolação linear documentada)
  interno       seleção: todas as configurações x 3 folds internos x 10 partições externas, com 1/5 das árvores
  piloto_prf    custo do PRF: partição (1, 1), fold interno 1, todas as configurações com 1/5 das árvores, e o
                ajuste externo da configuração mais cara
  externo       ajuste final com a configuração selecionada (configs/selecao_externa.json) + extração
  estabilidade  partição designada: 2 sementes extras + 20 subamostras (configuração congelada)
Uso: python3 scripts/03_tarefas.py <etapa> [--conjuntos a,b] [--metodos x,y]
"""
import argparse
import json
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CFG = json.load(open(RAIZ / "configs" / "estudo.json"))
MAPA = json.load(open(RAIZ / "configs" / "mapa_variaveis.json"))
M = CFG["metodos"]


def tres(p):
    """Grade compacta (D15): extremos e ponto médio da grade 1..p dos autores."""
    return sorted({1, math.ceil(p / 2), p})


def grade(metodo, conjunto):
    p = len(MAPA[conjunto]["colunas"])
    if metodo == "media":
        return [{"cfg_id": "media"}]
    if metodo == "rf":
        return [{"cfg_id": f"rf_m{m}", "mtry": m, "num_trees": M["rf"]["num_trees"], "min_node_size": M["rf"]["min_node_size"],
                 "replace": M["rf"]["replace"]} for m in tres(p)]
    if metodo == "if":
        g = list(M["if"]["grade_npairs"])
        return [{"cfg_id": f"if_np{v}", "npairs": v, "num_trees": M["if"]["num_trees"], "min_node_size": M["if"]["min_node_size"],
                 "replace": M["if"]["replace"], "num_trees_eim": M["if"]["num_trees_eim"]} for v in g]
    if metodo == "rsrf":
        r = M["rsrf"]
        return [{"cfg_id": f"rsrf_m{m}", "mtry": m, "num_trees": r["num_trees"], "min_node_size": r["min_node_size"],
                 "replace": r["replace"], "rsrf_width": r["rsrf_width"], "rsrf_depth": r["rsrf_depth"]} for m in tres(p)]
    if metodo == "irf":
        i = M["irf"]
        return [{"cfg_id": f"irf_k{k}", "k": k, "n_iter": i["n_iter"], "ntree": i["ntree"], "n_bootstrap": i["n_bootstrap"],
                 "rit_depth": i["rit_depth"], "rit_ntree": i["rit_ntree"], "rit_nchild": i["rit_nchild"]} for k in i["grade_k"]]
    if metodo == "prf":
        r = M["prf"]
        return [{"cfg_id": f"prf_i{mi}_s{sp}", "max_interaction": mi, "splits": sp, "ntrees": r["ntrees"], "split_try": r["split_try"],
                 "t_try": r["t_try"]} for mi in sorted({1, 2, p}) for sp in r["grade_splits"]]
    raise ValueError(metodo)


CAMPO_ARVORES = {"rf": "num_trees", "if": "num_trees", "rsrf": "num_trees", "irf": "ntree", "prf": "ntrees"}


def reduzir_arvores(cfg, metodo):
    """Seleção interna com 1/5 das árvores, igual para todos os métodos (D15)."""
    k = CAMPO_ARVORES.get(metodo)
    if k is None:
        return cfg
    return dict(cfg, **{k: max(1, round(cfg[k] * CFG["fracao_arvores_interno"]))}, arvores_ajuste_final=cfg[k])


def escrever(etapa, tarefas):
    d = RAIZ / "resultados" / "logs" / "tarefas" / etapa
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.json"):
        f.unlink()
    caminhos = []
    for t in tarefas:
        t["saida"] = f"resultados/brutos/{etapa}/{t['id']}"
        p = d / f"{t['id']}.json"
        json.dump(t, open(p, "w"), indent=1)
        caminhos.append(str(p.relative_to(RAIZ)))
    (d / "lista.txt").write_text("\n".join(caminhos) + "\n")
    print(etapa, len(tarefas), "tarefas ->", d / "lista.txt")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("etapa")
    ap.add_argument("--conjuntos", default=",".join(CFG["conjuntos"]))
    ap.add_argument("--metodos", default="media,rf,if,rsrf,irf,prf")
    a = ap.parse_args()
    conjuntos, metodos = a.conjuntos.split(","), a.metodos.split(",")
    s0 = CFG["sementes_algoritmo"]["principal"]
    P = CFG["particoes"]
    tarefas = []
    if a.etapa == "piloto":
        for c in conjuntos:
            for m in metodos:
                g = grade(m, c)
                if m == "irf":
                    sel = g  # um ajuste dá as 5 iterações
                elif m == "media":
                    sel = g
                else:
                    sel = [g[0], g[-1]]
                if m == "rsrf":
                    sel = [dict(x, num_trees=10, nota_piloto="10 árvores; custo extrapolado x10") for x in sel]
                tarefas.append(dict(id=f"{c}__{m}__interno", conjunto=c, metodo=m, etapa="piloto_interno", repeticao=1, fold=1,
                                    fold_interno=1, variante="principal", semente=s0, configs=sel))
            # extração (custo): IF com EIM de 2.000 árvores (x10), iRF com 3 bootstraps (x10), RF com importância
            for m, cfg in [("if", dict(grade("if", c)[1], num_trees_eim=2000, nota_piloto="EIM com 2.000 árvores; custo x10")),
                           ("irf", dict(grade("irf", c)[4], n_bootstrap=3, nota_piloto="3 bootstraps; custo x10")),
                           ("rf", dict(grade("rf", c)[len(grade("rf", c)) // 3], repeticoes_permutacao=M["controle_importancia"]["repeticoes_permutacao"]))]:
                if m in metodos:
                    tarefas.append(dict(id=f"{c}__{m}__extracao", conjunto=c, metodo=m, etapa="piloto", repeticao=1, fold=1,
                                        variante="principal", semente=s0, cfg=cfg, extrair=True))
    elif a.etapa == "piloto_prf":
        c_ = conjuntos
        for c in c_:
            g = grade("prf", c)
            tarefas.append(dict(id=f"{c}__prf__interno", conjunto=c, metodo="prf", etapa="piloto_interno", repeticao=1, fold=1,
                                fold_interno=1, variante="principal", semente=s0, configs=[reduzir_arvores(x, "prf") for x in g]))
            tarefas.append(dict(id=f"{c}__prf__externo_max", conjunto=c, metodo="prf", etapa="piloto", repeticao=1, fold=1,
                                variante="principal", semente=s0, cfg=g[-1], extrair=False))
    elif a.etapa == "interno":
        for c in conjuntos:
            for m in metodos:
                for r in range(1, P["repeticoes"] + 1):
                    for f in range(1, P["folds_externos"] + 1):
                        for j in range(1, P["folds_internos"] + 1):
                            tarefas.append(dict(id=f"{c}__{m}__r{r}f{f}__i{j}", conjunto=c, metodo=m, etapa="interno", repeticao=r,
                                                fold=f, fold_interno=j, variante="principal", semente=s0,
                                                configs=[reduzir_arvores(g, m) for g in grade(m, c)]))
    elif a.etapa in ("externo", "estabilidade"):
        sel = json.load(open(RAIZ / "configs" / "selecao_externa.json"))
        E = CFG["estabilidade"]
        rr, ff = E["particao_designada"]["repeticao"], E["particao_designada"]["fold"]
        for c in conjuntos:
            for m in metodos:
                if a.etapa == "externo":
                    for r in range(1, P["repeticoes"] + 1):
                        for f in range(1, P["folds_externos"] + 1):
                            cfg = dict(sel[c][m][f"r{r}f{f}"])
                            if m == "rf":
                                cfg["repeticoes_permutacao"] = M["controle_importancia"]["repeticoes_permutacao"]
                            tarefas.append(dict(id=f"{c}__{m}__r{r}f{f}", conjunto=c, metodo=m, etapa="externo", repeticao=r, fold=f,
                                                variante="principal", semente=s0, cfg=cfg, extrair=m in ("rf", "if", "irf")))
                else:
                    if m not in ("rf", "if", "irf"):
                        continue
                    cfg = dict(sel[c][m][f"r{rr}f{ff}"])
                    if m == "rf":
                        cfg["repeticoes_permutacao"] = M["controle_importancia"]["repeticoes_permutacao"]
                    for s in CFG["sementes_algoritmo"]["estabilidade_extras"]:
                        tarefas.append(dict(id=f"{c}__{m}__semente{s}", conjunto=c, metodo=m, etapa="estabilidade", repeticao=rr, fold=ff,
                                            variante="semente", semente=s, cfg=cfg, extrair=True))
                    for i in range(1, E["subamostras"] + 1):
                        tarefas.append(dict(id=f"{c}__{m}__sub{i:02d}", conjunto=c, metodo=m, etapa="estabilidade", repeticao=rr, fold=ff,
                                            variante="subamostra", indice_subamostra=i, semente=s0, cfg=cfg, extrair=True))
    else:
        raise SystemExit("etapa desconhecida")
    escrever(a.etapa, tarefas)


if __name__ == "__main__":
    main()
