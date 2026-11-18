"""Testes das regras de pares (src/pares.py) com saídas sintéticas. Não usam resultados do estudo.
Uso: python3 tests/test_pares.py"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pares as P  # noqa: E402

falhas = []


def checa(nome, cond):
    print(("OK      " if cond else "FALHOU  ") + nome)
    if not cond:
        falhas.append(nome)


# universo
checa("Airfoil tem 10 pares", len(P.universo("airfoil")) == 10)
checa("Abalone tem 28 pares de variáveis originais (9 colunas, sexo em 2)", len(P.universo("abalone")) == 28)

# IF no Abalone: par sexo-sexo descartado; agregação por máximo e por média
tmp = Path(tempfile.mkdtemp())
pd.DataFrame({"rotulo": ["c01 large AND c08 small", "c01 small AND c09 large", "c08 large AND c09 small", "c02 large AND c03 large"],
              "valor": [0.5, 0.1, 9.0, 0.3]}).to_csv(tmp / "eim_quant.csv", index=False)
l = P.lista_if("abalone", tmp, "quant", "max")
checa("IF: par do mesmo atributo descartado", all(a != b for a, b in l["par"]))
checa("IF: (length, sex) = máximo das duas colunas", float(l.loc[l["par"] == ("length", "sex"), "escore"].iloc[0]) == 0.5)
lm = P.lista_if("abalone", tmp, "quant", "mean")
checa("IF: (length, sex) = média na sensibilidade", abs(float(lm.loc[lm["par"] == ("length", "sex"), "escore"].iloc[0]) - 0.3) < 1e-12)

# iRF: rótulos agrupados (v8 = sexo), pares diretos vs projeção
pd.DataFrame({"interacao": ["v1_v8", "v2_v3_v4", "v2_v3", "v1_v2", "v1_v3"], "estabilidade": [0.9, 0.7, 0.4, 0.4, 0.4], "prevalencia": [0, 0, 0.1, 0.3, 0.2], "tamanho": [2, 3, 2, 2, 2]}).to_csv(tmp / "irf_interacoes_todas.csv", index=False)
li = P.lista_irf("abalone", tmp, "todas")
checa("iRF: lista principal só com pares retornados", set(li["par"]) == {("length", "sex"), ("diameter", "height"), ("length", "diameter"), ("length", "height")})
checa("iRF: empate de estabilidade desfeito pela prevalência", list(li["par"].iloc[1:4]) == [("length", "diameter"), ("length", "height"), ("diameter", "height")])
lp = P.lista_irf("abalone", tmp, "todas", projecao=True)
checa("iRF: projeção dá máximo entre conjuntos", float(lp.loc[lp["par"] == ("diameter", "height"), "escore"].iloc[0]) == 0.7)
checa("iRF: projeção inclui pares do triplo", ("height", "whole_weight") in set(lp["par"]))
checa("top-k indisponível em lista curta", P.topk(li, 5) is None)

# controle de importância: soma de postos e desempate fixo
imp = pd.DataFrame({"fold_interno": 1, "variavel": [f"v{i}" for i in range(1, 6)], "aumento_mse": [5, 4, 3, 2, 1], "mse_base": 1})
imp.to_csv(tmp / "imp.csv", index=False)
lc, _ = P.lista_importancia("airfoil", tmp / "imp.csv")
vs = P.variaveis("airfoil")
checa("importância: 1º par = duas mais importantes", lc["par"].iloc[0] == (vs[0], vs[1]))
checa("importância: soma 5 -> (1,4) antes de (2,3)", lc["par"].iloc[2] == (vs[0], vs[3]) and lc["par"].iloc[3] == (vs[1], vs[2]))

# ordenação e empates
o = P.ordenar("airfoil", {(vs[0], vs[1]): 1.0, (vs[0], vs[2]): 0.5, (vs[1], vs[2]): 0.5, (vs[2], vs[3]): 0.5})
checa("empate desfeito pela ordem das variáveis", o["par"].iloc[1] == (vs[0], vs[2]))
checa("fronteira empatada detectada em k=2", P.fronteira_empatada(o, 2))
rng = np.random.default_rng(1)
sets = {frozenset(P.topk_aleatorio(o, 2, rng)) for _ in range(200)}
checa("desempate aleatório varia só na fronteira", len(sets) == 3 and all((vs[0], vs[1]) in s for s in sets))

# referência aleatória exata vs simulação
r = P.jaccard_aleatorio(10, 3, 3)
sim = np.mean([P.jaccard(set(rng.choice(10, 3, replace=False)), set(rng.choice(10, 3, replace=False))) for _ in range(20000)])
checa("Jaccard aleatório exato ~ simulação (N=10, k=3)", abs(r["media_jaccard"] - sim) < 0.01)
checa("sobreposição esperada = k^2/N", abs(r["media_sobreposicao"] - 0.9) < 1e-12)

# correlação: sem resposta, máximo entre colunas do sexo
X = pd.DataFrame(np.random.default_rng(0).normal(size=(200, 9)), columns=P.MAPA["abalone"]["colunas"])
X["male_col"] = (X["length"] > 0).astype(float)
X["female_col"] = (X["length"] < -1).astype(float)
lco = P.lista_correlacao("abalone", X)
checa("correlação: 28 pares", len(lco) == 28)
checa("correlação: (length, sex) no topo", lco["par"].iloc[0] == ("length", "sex"))

print("\n", "TODOS OK" if not falhas else f"{len(falhas)} FALHAS")
sys.exit(1 if falhas else 0)
