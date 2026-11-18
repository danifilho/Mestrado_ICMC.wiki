"""Auditoria dos cinco conjuntos do artigo do RSRF.

Compara os CSV exportados dos RDS dos autores (data/raw/autores_rsrf/, rsrf-code-paper 55cba65)
com as cópias originais obtidas do OpenML (ids citados no artigo e espelhos das fontes do Torgo).
Registra hashes, dimensões, ausentes, duplicatas, faixas e transformações. Não lê nenhum resultado
de modelo. Saídas: auditoria/dados_*.csv|json e data/processed/<conjunto>.csv (a matriz usada por
todos os métodos) com o mapa coluna -> variável original.

Uso: python3 scripts/01_auditar_dados.py
"""
import hashlib
import io
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
AUT = RAIZ / "data" / "raw" / "autores_rsrf"
ORIG = RAIZ / "fontes" / "originais" / "openml"
PROC = RAIZ / "data" / "processed"
AUD = RAIZ / "auditoria"
PROC.mkdir(parents=True, exist_ok=True)
AUD.mkdir(parents=True, exist_ok=True)


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ler_arff(p):
    linhas = Path(p).read_text(errors="replace").splitlines()
    nomes, tipos, i0 = [], [], None
    for i, l in enumerate(linhas):
        s = l.strip()
        if s.lower().startswith("@attribute"):
            m = re.match(r"@attribute\s+('?[^']+'?|\S+)\s+(.+)", s, re.I)
            nomes.append(m.group(1).strip("'"))
            tipos.append(m.group(2).strip())
        if s.lower().startswith("@data"):
            i0 = i + 1
            break
    corpo = "\n".join(l for l in linhas[i0:] if l.strip() and not l.startswith("%"))
    d = pd.read_csv(io.StringIO(corpo), header=None, names=nomes, quotechar="'", na_values=["?"])
    return d, dict(zip(nomes, tipos))


CONJ = {
    "concrete": dict(arff="concrete_compressive_strength.arff", openml=44959, resposta="strength",
                     unidade="MPa (resistência à compressão)",
                     fonte="UCI Concrete Compressive Strength (Yeh 1998) via OpenML 44959 v7 (CC BY 4.0)"),
    "airfoil": dict(arff="airfoil_self_noise.arff", openml=43919, resposta="pressure",
                    unidade="dB (nível de pressão sonora em escala)",
                    fonte="UCI Airfoil Self-Noise (Brooks et al. 1989) via OpenML 43919 v1 (CC BY 4.0)"),
    "abalone": dict(arff="abalone.arff", openml=44956, resposta="rings", unidade="número de anéis (contagem)",
                    fonte="UCI Abalone (Nash et al. 1994) via OpenML 44956 v15 (CC BY 4.0)"),
    "robot": dict(arff="kin8nm.arff", openml=189, resposta="y",
                  unidade="distância do efetuador a um ponto fixo (unidade não informada na fonte)",
                  fonte="DELVE kin8nm, coleção de L. Torgo, via OpenML 189 v1 (Public)"),
    "california": dict(arff="california_housing_44977.arff", openml=44977, resposta="medianHouseValueDiv",
                       unidade="centenas de milhares de dólares de 1990 (valor mediano / 10^5; o artigo diz 10^4, o arquivo dos autores usa 10^5)",
                       fonte="StatLib cal_housing (Pace & Barry 1997), coleção de L. Torgo, via OpenML 44977 v7 (Public)"),
}

# Abalone: colunas da matriz -> variável original. Codificação dos autores: male_col, female_col
# (infantil = referência). Os dois indicadores representam o MESMO atributo (sexo).
MAPA_ABALONE = {"male_col": "sex", "female_col": "sex"}

registro, mapas, resumo_dup = [], {}, []
for nm, c in CONJ.items():
    a = pd.read_csv(AUT / f"{nm}.csv")
    o, tipos = ler_arff(ORIG / c["arff"])
    resp = c["resposta"]
    X = a.drop(columns=[resp])
    info = dict(conjunto=nm, fonte_original=c["fonte"], openml_id=c["openml"], unidade_resposta=c["unidade"],
                arquivo_autores=f"data/raw/autores_rsrf/{nm}.csv", sha256_csv_autores=sha256(AUT / f"{nm}.csv"),
                arquivo_original=f"fontes/originais/openml/{c['arff']}", sha256_original=sha256(ORIG / c["arff"]),
                n=len(a), p_colunas=X.shape[1], resposta=resp,
                ausentes_autores=int(a.isna().sum().sum()), ausentes_original=int(o.isna().sum().sum()),
                n_original=len(o))
    # comparação com o original
    if nm == "abalone":
        sexo = o["sex"].astype(str).str.strip('"\'')
        comp = pd.DataFrame({"male_col": (sexo == "M").astype(float), "female_col": (sexo == "F").astype(float)})
        info["contagem_sexo_original"] = sexo.value_counts().to_dict()
        info["nota_codificacao"] = "Sex (M/F/I) -> male_col, female_col; I = referência (0, 0)"
    if nm == "california":
        ratio = a[resp] / o["medianHouseValue"]
        info["fator_resposta"] = float(np.median(1 / ratio))
        info["max_desvio_relativo_resposta_fator_1e5"] = float(np.max(np.abs(a[resp] * 1e5 - o["medianHouseValue"]) / o["medianHouseValue"]))
    # alinhamento linha a linha (mesma ordem?)
    oa = o.copy()
    if nm == "abalone":
        oa = pd.concat([o.drop(columns=["sex"]), comp], axis=1)
    if nm == "california":
        oa = o.copy(); oa["medianHouseValueDiv"] = oa.pop("medianHouseValue") / 1e5
    colmap = {}
    for col in a.columns:
        cand = [k for k in oa.columns if k.lower().replace("_", "").replace(" ", "") == col.lower().replace("_", "")]
        colmap[col] = cand[0] if cand else None
    info["colunas_sem_correspondente"] = [k for k, v in colmap.items() if v is None]
    ok_ordem, maxdif = True, 0.0
    for col, oc in colmap.items():
        if oc is None:
            ok_ordem = False
            continue
        dif = np.nanmax(np.abs(a[col].to_numpy(float) - oa[oc].to_numpy(float)))
        maxdif = max(maxdif, float(dif))
    info["mesma_ordem_e_valores"] = bool(ok_ordem and maxdif < 1e-6)
    info["max_dif_absoluta_vs_original"] = maxdif
    if not info["mesma_ordem_e_valores"] and ok_ordem:
        # comparação como multiconjunto (ordem diferente)
        aa = a[list(colmap)].round(6).astype(str).agg("|".join, axis=1).sort_values().to_numpy()
        bb = oa[[colmap[k] for k in colmap]].round(6).astype(str).agg("|".join, axis=1).sort_values().to_numpy()
        info["mesmo_multiconjunto"] = bool(len(aa) == len(bb) and (aa == bb).all())
    # versão antiga do repositório
    v = pd.read_csv(AUT / f"{nm}_versao_antiga.csv")
    info["versao_antiga_colunas"] = list(v.columns)
    comuns = [c2 for c2 in a.columns if c2 in v.columns]
    info["versao_antiga_igual_nas_colunas_comuns"] = bool(len(v) == len(a) and np.allclose(a[comuns].to_numpy(float), v[comuns].to_numpy(float)))
    # duplicatas
    dup_xy = int(a.duplicated(keep=False).sum())
    gX = X.round(10).astype(str).agg("|".join, axis=1)
    tamanho = gX.map(gX.value_counts())
    dup_x = int((tamanho > 1).sum())
    n_grupos = int(gX.nunique())
    conflito = int(a.assign(_g=gX).groupby("_g")[resp].nunique().gt(1).sum())
    info.update(linhas_em_duplicatas_completas=dup_xy, linhas_com_X_repetido=dup_x, grupos_X=n_grupos,
                maior_grupo=int(tamanho.max()), grupos_X_com_respostas_diferentes=conflito)
    resumo_dup.append(dict(conjunto=nm, n=len(a), linhas_em_duplicatas_completas=dup_xy, linhas_com_X_repetido=dup_x,
                           grupos=n_grupos, maior_grupo=int(tamanho.max()), grupos_com_respostas_diferentes=conflito))
    # faixas
    desc = a.describe().T[["min", "max", "mean", "std"]]
    desc["n_valores_distintos"] = a.nunique()
    desc.to_csv(AUD / f"dados_faixas_{nm}.csv")
    # matriz processada (idêntica à dos autores), grupos e mapa de variáveis
    mapa = {col: MAPA_ABALONE.get(col, col) for col in X.columns} if nm == "abalone" else {col: col for col in X.columns}
    mapas[nm] = dict(colunas=list(X.columns), variavel_original=mapa, resposta=resp,
                     variaveis_originais=list(dict.fromkeys(mapa.values())))
    saida = X.copy()
    saida["y"] = a[resp]
    # unidade de partição: Concrete e demais = vetor X idêntico (duplicatas juntas); Airfoil = configuração
    # experimental (cada configuração é uma varredura de frequências medida no mesmo ensaio de túnel de vento)
    if nm == "airfoil":
        gconf = a[["angle", "length", "velocity", "thickness"]].round(10).astype(str).agg("|".join, axis=1)
        saida["grupo"] = pd.factorize(gconf)[0]
        info["grupos_configuracao"] = int(gconf.nunique())
        info["linhas_por_configuracao_min_max"] = [int(gconf.value_counts().min()), int(gconf.value_counts().max())]
    else:
        saida["grupo"] = pd.factorize(gX)[0]
    info["grupos_particao"] = int(saida["grupo"].nunique())
    saida.to_csv(PROC / f"{nm}.csv", index=False)
    info["sha256_processado"] = sha256(PROC / f"{nm}.csv")
    registro.append(info)
    print(nm, {k: info[k] for k in ["n", "p_colunas", "mesma_ordem_e_valores", "max_dif_absoluta_vs_original",
                                     "ausentes_autores", "linhas_com_X_repetido", "grupos_X"]}, info.get("mesmo_multiconjunto"))

json.dump(registro, open(AUD / "dados_auditoria.json", "w"), indent=1, ensure_ascii=False, default=str)
json.dump(mapas, open(RAIZ / "configs" / "mapa_variaveis.json", "w"), indent=1, ensure_ascii=False)
pd.DataFrame(resumo_dup).to_csv(AUD / "dados_duplicatas.csv", index=False)
