"""Projeção de custo (CPU-h alocadas) de planos alternativos a partir do piloto técnico.

Só tempos do piloto (resultados/brutos/piloto/*/info.json); nenhuma previsão ou lista é lida.
Modelos de custo (1 CPU por ajuste), extrapolados e registrados:
- RF, RSRF: interpolação linear em mtry entre os extremos medidos; linear no número de árvores.
- IF (previsão): a + b*npairs a partir de npairs = 1 e 250; linear no número de árvores.
- iRF: ajuste de 5 iterações medido no treino externo; treino interno = externo / 1,5^1,2.
- EIM: medida com 2.000 árvores e npairs = 10; linear em árvores; dependência em npairs como a da previsão.
- iRF, extração: medida com 3 bootstraps; linear em B.
- Treino externo = custo interno x 1,5^1,2; subamostras de 80 % = custo externo x 0,8^1,2.
- Margem de 15 % (início do R, leitura, fila). Uso: python3 scripts/projetar_planos.py
"""
import json
import math
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
BR = RAIZ / "resultados" / "brutos" / "piloto"
MAPA = json.load(open(RAIZ / "configs" / "mapa_variaveis.json"))
CONJ = ["concrete", "airfoil", "abalone", "robot", "california"]
ESC, SUB, MARGEM = 1.5 ** 1.2, 0.8 ** 1.2, 1.15


def info(c, nome):
    p = BR / f"{c}__{nome}" / "info.json"
    return json.load(open(p)) if p.exists() else None


# IF no Robot (npairs 250 em andamento > 78 min) e no California (npairs 700 cancelado): npairs = 1 medido pelo
# horário do arquivo de previsão; inclinação por npairs = limite inferior medido (Robot: > 4.700 s em 250) ou
# escalada do Abalone (8,06 s/npair em n = 2.228) por (n/2.228)^1,2 (California: 53 s/npair).
SUBSTITUTOS_IF = {"california": (71 - 53, 53.0)}  # Robot concluído depois (29 s / 5.956 s)
med = {}
for c in CONJ:
    p = len(MAPA[c]["colunas"])
    t = {}
    rf = info(c, "rf__interno")["tempos"]
    t["rf"] = (rf["rf_m1"]["segundos_ajuste"] + rf["rf_m1"]["segundos_previsao"], rf[f"rf_m{p}"]["segundos_ajuste"] + rf[f"rf_m{p}"]["segundos_previsao"])
    i = info(c, "if__interno")
    if i is None and c in SUBSTITUTOS_IF:  # tarefa não concluída: valores registrados (ver DECISOES.md)
        t["if_a"], t["if_b"] = SUBSTITUTOS_IF[c]
    if i:
        g = i["tempos"]
        hi = max(int(k[5:]) for k in g)
        t1 = g["if_np1"]["segundos_ajuste"] + g["if_np1"]["segundos_previsao"]
        th = g[f"if_np{hi}"]["segundos_ajuste"] + g[f"if_np{hi}"]["segundos_previsao"]
        t["if_b"] = (th - t1) / (hi - 1)
        t["if_a"] = t1 - t["if_b"]
    r = info(c, "rsrf__interno")
    if r:
        g = r["tempos"]
        t["rsrf"] = (g["rsrf_m1"]["segundos_ajuste"] * 10, g[f"rsrf_m{p}"]["segundos_ajuste"] * 10)  # 100 árvores
    e = info(c, "irf__extracao")
    t["irf_fit_ext"] = e["segundos_ajuste"]
    t["irf_boot"] = e["segundos_extracao"] / 3
    e = info(c, "if__extracao")
    t["eim10_2000"] = e["segundos_extracao"]
    t["if_pred_ext_np10"] = e["segundos_ajuste"]
    t["rf_imp"] = info(c, "rf__extracao")["segundos_extracao"]
    med[c] = (p, t)


def custo_if_pred(t, np_, arvores=500, ext=False):
    if "if_b" not in t:
        return math.nan
    v = (t["if_a"] + t["if_b"] * np_) * arvores / 500
    return v * (ESC if ext else 1)


def custo_eim(t, np_, arvores):
    if "if_b" not in t:
        return math.nan
    rel = (t["if_a"] + t["if_b"] * np_) / (t["if_a"] + t["if_b"] * 10)
    return t["eim10_2000"] * arvores / 2000 * rel


def lin(par, m, p):
    a, b = par
    return a + (b - a) * (m - 1) / max(p - 1, 1)


def projetar(plano):
    linhas = []
    for c in CONJ:
        p, t = med[c]
        J = plano["particoes"]
        gr = {"rf": plano["grade_rf"](p), "if": plano["grade_if"], "rsrf": plano["grade_rsrf"](p)}
        fr = plano["fracao_arvores_interno"]
        cs = {}
        cs["rf_sel"] = J * 3 * sum(lin(t["rf"], m, p) for m in gr["rf"]) * fr
        cs["rf_final"] = J * lin(t["rf"], gr["rf"][len(gr["rf"]) // 2], p) * ESC
        cs["if_sel"] = J * 3 * sum(custo_if_pred(t, v, 500 * fr) for v in gr["if"])
        np_tip = plano["npairs_tipico"] if plano["npairs_tipico"] else max(gr["if"])
        cs["if_final"] = J * custo_if_pred(t, np_tip, 500, ext=True)
        if c in plano["rsrf_conjuntos"] and "rsrf" in t:
            cs["rsrf_sel"] = J * 3 * sum(lin(t["rsrf"], m, p) for m in gr["rsrf"]) * fr
            cs["rsrf_final"] = J * lin(t["rsrf"], gr["rsrf"][len(gr["rsrf"]) // 2], p) * ESC
        cs["irf_sel"] = J * 3 * t["irf_fit_ext"] / ESC * fr
        nb = plano["irf_B"]
        cs["irf_final_extr"] = J * (t["irf_fit_ext"] + nb * t["irf_boot"])
        cs["eim_externo"] = J * custo_eim(t, np_tip, plano["arvores_eim"])
        cs["rf_imp_externo"] = J * t["rf_imp"]
        if c in plano["estab_conjuntos"]:
            n = plano["estab_sementes_extras"] + plano["estab_subamostras"]
            fs = (plano["estab_sementes_extras"] + plano["estab_subamostras"] * SUB) / n if n else 0
            cs["estab_if"] = n * custo_eim(t, np_tip, plano["arvores_eim"]) * fs
            cs["estab_irf"] = n * (t["irf_fit_ext"] + nb * t["irf_boot"]) * fs
            cs["estab_rf"] = plano["estab_sementes_extras"] * t["rf_imp"] + plano["estab_subamostras"] * lin(t["rf"], gr["rf"][len(gr["rf"]) // 2], p) * ESC * 1.2
        for k, v in cs.items():
            linhas.append(dict(conjunto=c, componente=k, cpu_h=v / 3600 * MARGEM))
    return pd.DataFrame(linhas)


BASE = dict(particoes=10, grade_rf=lambda p: list(range(1, p + 1)), grade_if=[1, 10] + list(range(25, 251, 25)),
            grade_rsrf=lambda p: list(range(1, p + 1)), fracao_arvores_interno=1.0, npairs_tipico=None, irf_B=30,
            arvores_eim=20000, rsrf_conjuntos=CONJ, estab_conjuntos=CONJ, estab_sementes_extras=2, estab_subamostras=20)
tres = lambda p: sorted({1, math.ceil(p / 2), p})  # noqa: E731
PLANOS = {
    "P0 especificação (grades dos autores, 5x2, EIM 20.000, 20 subamostras)": BASE,
    "P1 grades compactas (3 config.), 5x2": dict(BASE, grade_rf=tres, grade_if=[1, 10, 50], grade_rsrf=tres),
    "P2 = P1 + 5x1 partições": dict(BASE, grade_rf=tres, grade_if=[1, 10, 50], grade_rsrf=tres, particoes=5),
    "P3 = P2 + árvores/5 na seleção interna": dict(BASE, grade_rf=tres, grade_if=[1, 10, 50], grade_rsrf=tres, particoes=5, fracao_arvores_interno=0.2),
    "P4 = P3 + EIM 2.000 árvores": dict(BASE, grade_rf=tres, grade_if=[1, 10, 50], grade_rsrf=tres, particoes=5, fracao_arvores_interno=0.2, arvores_eim=2000),
    "P5 = P4 + RSRF só em Concrete/Airfoil/Abalone + estabilidade sem California": dict(
        BASE, grade_rf=tres, grade_if=[1, 10, 50], grade_rsrf=tres, particoes=5, fracao_arvores_interno=0.2, arvores_eim=2000,
        rsrf_conjuntos=["concrete", "airfoil", "abalone"], estab_conjuntos=["concrete", "airfoil", "abalone", "robot"]),
}

if __name__ == "__main__":
    tot = []
    for nome, pl in PLANOS.items():
        d = projetar(pl)
        d.insert(0, "plano", nome)
        tot.append(d)
        print(f"{nome}: {d.cpu_h.sum():.1f} CPU-h")
        print("   por conjunto:", d.groupby("conjunto").cpu_h.sum().round(1).to_dict())
        print("   maiores componentes:", d.groupby("componente").cpu_h.sum().sort_values(ascending=False).round(1).head(5).to_dict())
    pd.concat(tot).to_csv(RAIZ / "auditoria" / "projecao_planos.csv", index=False)
