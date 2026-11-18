"""Figuras (PNG e SVG) e dados de cada figura. Paleta verde fixa + símbolos, padrões e rótulos.
Lê apenas as tabelas de resultados/tabelas/. Uso: python3 scripts/07_figuras.py
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
import pares as PR  # noqa: E402

TAB = RAIZ / "resultados" / "tabelas"
FIG = RAIZ / "figuras"
DF = FIG / "dados"
FIG.mkdir(exist_ok=True)
DF.mkdir(exist_ok=True)
CFG = json.load(open(RAIZ / "configs" / "estudo.json"))
ESC, MED, CLA, FUN, TXT, NEU = "#14532D", "#15803D", "#86BF91", "#E7F3E8", "#18352B", "#E9ECE9"
plt.rcParams.update({"font.size": 9, "text.color": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT,
                     "axes.edgecolor": TXT, "font.family": "DejaVu Sans", "savefig.dpi": 200})
NOMES_C = {"concrete": "Concrete", "airfoil": "Airfoil", "abalone": "Abalone", "robot": "Robot", "california": "California Housing"}
UNID = {"concrete": "MPa", "airfoil": "dB", "abalone": "anéis", "robot": "unid. de y", "california": "US$ 100 mil"}
NOMES_M = {"media": "Média", "rf": "RF", "if": "IF", "rsrf": "RSRF", "irf": "iRF", "prf": "PRF"}
MARC_M = {"media": "x", "rf": "o", "if": "s", "rsrf": "D", "irf": "^", "prf": "v"}
COR_M = {"media": NEU, "rf": MED, "if": ESC, "rsrf": CLA, "irf": MED, "prf": FUN}
NOMES_L = {"if_quant": "IF quant.", "if_qual": "IF qual.", "irf": "iRF (todas)", "irf_superior": "iRF (faixa sup.)",
           "irf_inferior": "iRF (faixa inf.)", "irf_proj": "iRF (projeção)", "ctrl_importancia": "Controle: importância",
           "ctrl_correlacao": "Controle: correlação"}
CONJ = CFG["conjuntos"]


def salvar(fig, nome, dados=None):
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"{nome}.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    if dados is not None:
        dados.to_csv(DF / f"{nome}.csv", index=False)


# ---------------- 1. desenho
def fig_desenho():
    fig, ax = plt.subplots(figsize=(11.5, 5.4))
    ax.set_xlim(0, 11.1); ax.set_ylim(0, 6); ax.axis("off")

    def caixa(x, y, w, h, txt, cor=FUN, borda=ESC, tam=8.5, peso="normal"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=cor, ec=borda, lw=1.2))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=tam, weight=peso, wrap=True)

    def seta(x1, y1, x2, y2):
        ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color=ESC, lw=1.3))

    caixa(0.1, 2.2, 2.0, 1.6, "2 conjuntos reais\n(arquivos dos autores\ndo RSRF, auditados)\nConcrete e Airfoil\n(os 2 de menor n;\nescopo reduzido, D15)", tam=8)
    caixa(2.55, 2.3, 2.05, 1.4, "Partições compartilhadas\n5 folds × 2 repetições\n(por grupo)\n3 folds internos\n(seleção)", tam=8)
    seta(2.15, 3.0, 2.5, 3.0)
    caixa(5.2, 3.55, 3.3, 2.05, "PARTE I — Previsão\nMédia, RF, IF, iRF, RSRF, PRF\ngrade compacta dos artigos\nescolha por RMSE interno\n(1/5 das árvores)\nRMSE (principal), MAE, R², tempo", cor="white", peso="bold", tam=8)
    caixa(5.2, 0.35, 3.3, 2.05, "PARTE II — Pares\nIF: EIM quant./qual. (2.000 árv.)\niRF: pares por faixa\n(todas | sup. | inf.)\ncontroles: importância (RF)\ne correlação", cor="white", peso="bold", tam=8)
    seta(4.65, 3.2, 5.12, 4.4); seta(4.65, 2.8, 5.12, 1.5)
    caixa(8.95, 3.55, 2.0, 2.05, "Diferenças pareadas\nentre métodos\n(t reamostrado\ncorrigido)\nsem limite de\nequivalência", tam=8)
    caixa(8.95, 0.35, 2.0, 2.05, "Top-3 (principal), top-5\nJaccard entre métodos\nfrequência de seleção\nestabilidade: 3 sementes,\n20 subamostras de 80 %\nreferência aleatória", tam=8)
    seta(8.6, 4.6, 8.9, 4.6); seta(8.6, 1.4, 8.9, 1.4)
    ax.annotate("", (6.85, 2.5), (6.85, 3.5), arrowprops=dict(arrowstyle="-|>", color=MED, lw=1.2, ls="--"))
    ax.text(7.0, 3.0, "configuração selecionada\nno treino externo", fontsize=7.5, color=MED, va="center")
    ax.text(5.55, 5.85, "Desenho do estudo: as duas perguntas são respondidas separadamente", ha="center", fontsize=10.5, weight="bold")
    salvar(fig, "fig1_desenho")


# ---------------- 2. previsão
def fig_previsao():
    D = pd.read_csv(TAB / "previsao_por_particao.csv")
    DP = pd.read_csv(TAB / "previsao_diferencas_pareadas.csv")
    met = ["media", "rf", "if", "rsrf", "irf", "prf"]
    fig, axs = plt.subplots(len(CONJ), 2, figsize=(10.5, 2.6 * len(CONJ)), gridspec_kw={"width_ratios": [1.1, 1]})
    dados = []
    for i, c in enumerate(CONJ):
        a1, a2 = axs[i]
        Dc = D[D.conjunto == c]
        for j, m in enumerate(met):
            v = Dc[Dc.metodo == m]["rmse"].to_numpy()
            if not len(v):
                a1.text(j, 0, "não\nconcluído", ha="center", fontsize=7)
                continue
            a1.scatter(np.full(len(v), j) + np.linspace(-.15, .15, len(v)), v, marker=MARC_M[m], s=16,
                       facecolor=COR_M[m] if m != "media" else "none", edgecolor=ESC, lw=.8, zorder=3)
            a1.hlines(v.mean(), j - .3, j + .3, color=TXT, lw=1.6, zorder=4)
            dados += [dict(painel="rmse", conjunto=c, metodo=m, rmse=x) for x in v]
        a1.set_xticks(range(len(met)), [NOMES_M[m] for m in met])
        a1.set_ylabel(f"RMSE ({UNID[c]})")
        a1.set_title(f"{NOMES_C[c]}: RMSE por partição (10) e média (traço)", fontsize=8.5, loc="left")
        a1.set_facecolor("white"); a1.grid(axis="y", color=NEU, lw=.6)
        # diferenças pareadas vs RF (a − RF): negativa = menor erro que o RF
        sub = DP[(DP.conjunto == c) & (DP.metrica == "rmse") & ((DP.metodo_a == "rf") | (DP.metodo_b == "rf"))]
        ordem = [m for m in ["if", "rsrf", "irf", "prf", "media"]]
        for j, m in enumerate(ordem):
            r = sub[((sub.metodo_a == m) & (sub.metodo_b == "rf")) | ((sub.metodo_a == "rf") & (sub.metodo_b == m))]
            if not len(r):
                continue
            r = r.iloc[0]
            s = 1 if r.metodo_a == m else -1
            mu, lo, hi = s * r.diferenca_media_a_menos_b, *(sorted([s * r.ic95_inf, s * r.ic95_sup]))
            a2.errorbar(mu, j, xerr=[[mu - lo], [hi - mu]], fmt=MARC_M[m], color=ESC, mfc=COR_M[m] if m != "media" else "white",
                        mec=ESC, capsize=3, ms=6)
            a2.text(hi, j + .28, f"{mu:+.3g} [{lo:+.3g}; {hi:+.3g}]", fontsize=6.8, ha="right")
            dados.append(dict(painel="dif_vs_rf", conjunto=c, metodo=m, diferenca=mu, ic95_inf=lo, ic95_sup=hi))
        a2.axvline(0, color=TXT, lw=.8, ls=":")
        a2.set_yticks(range(len(ordem)), [f"{NOMES_M[m]} − RF" for m in ordem])
        a2.set_ylim(-.6, len(ordem) - .3)
        a2.set_xlabel(f"diferença de RMSE ({UNID[c]}); IC 95 % t corrigido")
        a2.set_title("Diferença pareada (mesmas partições); < 0: menor erro que o RF", fontsize=8.5, loc="left")
        a2.grid(axis="x", color=NEU, lw=.6)
    fig.suptitle("Parte I — desempenho preditivo externo (unidades de cada conjunto; não comparar entre linhas)", weight="bold", y=1.0)
    fig.tight_layout()
    salvar(fig, "fig2_previsao", pd.DataFrame(dados))


# ---------------- 3. matriz pares x métodos
def fig_matriz(k=3):
    FR = pd.read_csv(TAB / "frequencia_selecao_pares.csv")
    FR = FR[(FR.origem == "externo") & (FR.k == k)]
    listas = ["if_quant", "if_qual", "irf", "irf_superior", "irf_inferior", "ctrl_importancia", "ctrl_correlacao"]
    fig, axs = plt.subplots(1, len(CONJ), figsize=(3.0 * len(CONJ), 8.5), gridspec_kw={"width_ratios": [1] * len(CONJ)})
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("v", ["white", CLA, MED, ESC])
    for ax, c in zip(axs, CONJ):
        F = FR[FR.conjunto == c]
        uni = PR.universo(c)
        M = np.full((len(uni), len(listas)), np.nan)
        for j, l in enumerate(listas):
            for i, p in enumerate(uni):
                r = F[(F.lista == l) & (F.variavel_a == p[0]) & (F.variavel_b == p[1])]
                if len(r) and r.n_listas.iloc[0] > 0:
                    M[i, j] = r.frequencia.iloc[0]
        ordem = np.argsort(-np.nan_to_num(M[:, :3]).sum(1), kind="stable")
        M = M[ordem]
        rot = [f"{uni[i][0]} × {uni[i][1]}" for i in ordem]
        ax.imshow(np.nan_to_num(M, nan=0), cmap=cmap, vmin=0, vmax=1, aspect="auto")
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if np.isnan(M[i, j]):
                    ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fc=NEU, ec="white", hatch="///"))
                elif M[i, j] > 0:
                    ax.text(j, i, f"{M[i, j]:.1f}".replace("1.0", "1").replace("0.", "."), ha="center", va="center", fontsize=6,
                            color="white" if M[i, j] > .55 else TXT)
        ax.set_xticks(range(len(listas)), [NOMES_L[l] for l in listas], rotation=70, ha="right", fontsize=7)
        ax.set_yticks(range(len(rot)), rot, fontsize=5.5 if len(rot) > 12 else 7)
        ax.axvline(2.5, color=TXT, lw=1); ax.axvline(4.5, color=TXT, lw=1)
        ax.set_title(f"{NOMES_C[c]}\n(N = {len(uni)} pares)", fontsize=9)
    fig.legend(handles=[Patch(fc=NEU, hatch="///", label="lista indisponível (menos de k pares)")], loc="lower center", ncol=1, frameon=False)
    fig.suptitle(f"Frequência com que cada par está no top-{k} nas 10 partições externas (0 = nunca, 1 = sempre)", weight="bold")
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    salvar(fig, f"fig3_matriz_pares_top{k}", FR)


# ---------------- 4. estabilidade dentro vs concordância entre
def fig_estabilidade(k=3):
    ES = pd.read_csv(TAB / "estabilidade_vs_concordancia.csv")
    RF_ = pd.read_csv(TAB / "referencia_aleatoria.csv")
    ES = ES[ES.k == k]
    dentro = ["if_quant", "if_qual", "irf", "ctrl_importancia", "ctrl_correlacao"]
    entre = ["if_quant vs irf", "if_qual vs irf", "if_quant vs if_qual"]
    fig, axs = plt.subplots(1, len(CONJ), figsize=(3.1 * len(CONJ), 3.8), sharey=True)
    for ax, c in zip(axs, CONJ):
        E = ES[ES.conjunto == c]
        x = 0
        tk = []
        for l in dentro:
            for var, mk, off in [("subamostras", "o", -.12), ("sementes", "^", .12)]:
                r = E[(E.tipo == "dentro_do_metodo") & (E.lista == l) & (E.variacao == var)]
                if len(r) and np.isfinite(r.jaccard_medio.iloc[0]):
                    ax.scatter(x + off, r.jaccard_medio.iloc[0], marker=mk, color=MED, edgecolor=ESC, s=30, zorder=3)
            tk.append(NOMES_L[l]); x += 1
        x += .5
        for l in entre:
            r = E[(E.tipo == "entre_metodos") & (E.lista == l)]
            if len(r) and np.isfinite(r.jaccard_medio.iloc[0]):
                ax.errorbar(x, r.jaccard_medio.iloc[0], yerr=[[r.jaccard_medio.iloc[0] - r.jaccard_min.iloc[0]], [r.jaccard_max.iloc[0] - r.jaccard_medio.iloc[0]]],
                            fmt="s", color=ESC, mfc="white", capsize=3)
            tk.append(l.replace("if_quant", "IF quant.").replace("if_qual", "IF qual.").replace("irf", "iRF").replace(" vs ", " × ")); x += 1
        ref = RF_[(RF_.conjunto == c) & (RF_.k == k)].jaccard_esperado_aleatorio.iloc[0]
        ax.axhline(ref, color=TXT, ls="--", lw=.9)
        ax.text(x - .4, ref + .02, "aleatório", fontsize=7, ha="right")
        ax.axvline(len(dentro) - .25, color=NEU, lw=6, zorder=0)
        pos = list(range(len(dentro))) + [len(dentro) + .5 + i for i in range(len(entre))]
        ax.set_xticks(pos, tk, rotation=70, ha="right", fontsize=7)
        ax.set_ylim(-.03, 1.05)
        ax.set_title(NOMES_C[c], fontsize=9)
        ax.grid(axis="y", color=NEU, lw=.6)
    axs[0].set_ylabel(f"Jaccard médio (top-{k})")
    fig.legend(handles=[plt.Line2D([], [], marker="o", ls="", color=MED, mec=ESC, label="dentro do método: 20 subamostras"),
                        plt.Line2D([], [], marker="^", ls="", color=MED, mec=ESC, label="dentro do método: 3 sementes"),
                        plt.Line2D([], [], marker="s", ls="", color=ESC, mfc="white", label="entre métodos, mesma subamostra (média, mín.–máx.)"),
                        plt.Line2D([], [], ls="--", color=TXT, label="referência aleatória (mesmo tamanho de lista)")],
               loc="lower center", ncol=2, frameon=False, fontsize=7.5)
    fig.suptitle(f"Estabilidade dentro de cada método vs. concordância entre métodos (partição designada; top-{k})", weight="bold")
    fig.tight_layout(rect=(0, 0.13, 1, 0.95))
    salvar(fig, f"fig4_estabilidade_concordancia_top{k}", ES)


# ---------------- 5. comparação com controles
def fig_controles(k=3):
    R = pd.read_csv(TAB / "concordancia_resumo.csv")
    R = R[R.k == k]
    det = ["if_quant", "if_qual", "irf"]
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    dados = []
    for ax, ctrl in zip(axs, ["ctrl_importancia", "ctrl_correlacao"]):
        for i, c in enumerate(CONJ):
            for j, l in enumerate(det):
                r = R[(R.conjunto == c) & (R.lista_a == l) & (R.lista_b == ctrl)]
                if not len(r) or not np.isfinite(r.jaccard_medio.iloc[0]):
                    continue
                r = r.iloc[0]
                x = i + (j - 1) * .22
                ax.errorbar(x, r.jaccard_medio, yerr=[[r.jaccard_medio - r.jaccard_min], [r.jaccard_max - r.jaccard_medio]],
                            fmt=["s", "D", "^"][j], color=ESC, mfc=[ESC, CLA, MED][j], capsize=2, ms=5)
                dados.append(dict(controle=ctrl, conjunto=c, lista=l, jaccard_medio=r.jaccard_medio, jaccard_min=r.jaccard_min, jaccard_max=r.jaccard_max))
            ref = R[R.conjunto == c].jaccard_esperado_aleatorio.iloc[0]
            ax.hlines(ref, i - .4, i + .4, color=TXT, ls="--", lw=.9)
        ax.set_xticks(range(len(CONJ)), [NOMES_C[c] for c in CONJ], rotation=20)
        ax.set_title(f"vs. {NOMES_L[ctrl]}", fontsize=9)
        ax.grid(axis="y", color=NEU, lw=.6); ax.set_ylim(-.03, 1.05)
    axs[0].set_ylabel(f"Jaccard top-{k} (média nas 10 partições; mín.–máx.)")
    fig.legend(handles=[plt.Line2D([], [], marker=mk, ls="", color=ESC, mfc=cf, label=NOMES_L[l]) for l, mk, cf in zip(det, ["s", "D", "^"], [ESC, CLA, MED])]
               + [plt.Line2D([], [], ls="--", color=TXT, label="referência aleatória")], loc="lower center", ncol=4, frameon=False)
    fig.suptitle(f"Quanto as listas dos detectores se aproximam dos controles sem modelo de interação (top-{k})", weight="bold")
    fig.tight_layout(rect=(0, 0.08, 1, 0.94))
    salvar(fig, f"fig5_controles_top{k}", pd.DataFrame(dados))


# ---------------- 6. síntese por conjunto
def fig_sintese(k=3):
    DP = pd.read_csv(TAB / "previsao_diferencas_pareadas.csv")
    R = pd.read_csv(TAB / "concordancia_resumo.csv")
    ES = pd.read_csv(TAB / "estabilidade_vs_concordancia.csv")
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.4))
    dados = []
    for i, c in enumerate(CONJ):
        r = DP[(DP.conjunto == c) & (DP.metrica == "rmse") & (DP.metodo_a == "if") & (DP.metodo_b == "irf")]
        Dp = pd.read_csv(TAB / "previsao_por_particao.csv")
        base = Dp[(Dp.conjunto == c) & (Dp.metodo == "rf")].rmse.mean()
        if len(r):
            r = r.iloc[0]
            axs[0].errorbar(r.diferenca_media_a_menos_b / base * 100, i, xerr=[[(r.diferenca_media_a_menos_b - r.ic95_inf) / base * 100], [(r.ic95_sup - r.diferenca_media_a_menos_b) / base * 100]],
                            fmt="s", color=ESC, mfc=CLA, capsize=3)
            dados.append(dict(painel="dif_if_irf_pct_rmse_rf", conjunto=c, valor=r.diferenca_media_a_menos_b / base * 100,
                              ic95_inf=r.ic95_inf / base * 100, ic95_sup=r.ic95_sup / base * 100))
        for j, (l, mk, cf) in enumerate([("if_quant", "s", ESC), ("if_qual", "D", CLA)]):
            q = R[(R.conjunto == c) & (R.k == k) & (R.lista_a == l) & (R.lista_b == "irf")]
            if len(q) and np.isfinite(q.jaccard_medio.iloc[0]):
                axs[1].scatter(q.jaccard_medio.iloc[0], i + (j - .5) * .25, marker=mk, color=cf, edgecolor=ESC, zorder=3)
                axs[1].hlines(i + (j - .5) * .25, q.jaccard_min.iloc[0], q.jaccard_max.iloc[0], color=ESC, lw=1)
                dados.append(dict(painel=f"jaccard_{l}_irf", conjunto=c, valor=q.jaccard_medio.iloc[0]))
        ref = R[(R.conjunto == c) & (R.k == k)].jaccard_esperado_aleatorio
        if len(ref):
            axs[1].vlines(ref.iloc[0], i - .4, i + .4, color=TXT, ls="--", lw=.9)
        for j, (l, mk) in enumerate([("if_quant", "s"), ("if_qual", "D"), ("irf", "^")]):
            q = ES[(ES.conjunto == c) & (ES.k == k) & (ES.lista == l) & (ES.variacao == "subamostras")]
            if len(q) and np.isfinite(q.jaccard_medio.iloc[0]):
                axs[2].scatter(q.jaccard_medio.iloc[0], i + (j - 1) * .22, marker=mk, color=[ESC, CLA, MED][j], edgecolor=ESC, zorder=3)
                dados.append(dict(painel=f"estabilidade_{l}", conjunto=c, valor=q.jaccard_medio.iloc[0]))
    for ax in axs:
        ax.set_yticks(range(len(CONJ)), [NOMES_C[c] for c in CONJ]); ax.invert_yaxis(); ax.grid(axis="x", color=NEU, lw=.6)
    axs[0].axvline(0, color=TXT, lw=.8, ls=":")
    axs[0].set_title("Previsão: RMSE(IF) − RMSE(iRF)\n(% do RMSE médio do RF; IC 95 % corrigido)", fontsize=8.5)
    axs[1].set_title(f"Pares: Jaccard top-{k} IF × iRF\n(■ quant., ◆ qual.; traço = aleatório)", fontsize=8.5)
    axs[2].set_title(f"Estabilidade em 20 subamostras\n(■ IF quant., ◆ IF qual., ▲ iRF)", fontsize=8.5)
    for ax in axs[1:]:
        ax.set_xlim(-.03, 1.05); ax.set_yticklabels([])
    fig.suptitle("Síntese por conjunto: prever parecido não implica priorizar os mesmos pares", weight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    salvar(fig, f"fig6_sintese_top{k}", pd.DataFrame(dados))


# ---------------- exemplos por regra fixa
def exemplos(k=3):
    FR = pd.read_csv(TAB / "frequencia_selecao_pares.csv")
    F = FR[(FR.origem == "externo") & (FR.k == k)]
    S = FR[(FR.origem == "estabilidade") & (FR.k == k)]
    out = []
    for c in CONJ:
        piv = F[F.conjunto == c].pivot_table(index=["variavel_a", "variavel_b"], columns="lista", values="frequencia")
        ps = S[S.conjunto == c].pivot_table(index=["variavel_a", "variavel_b"], columns="lista", values="frequencia")
        if not {"if_quant", "irf"} <= set(piv.columns):
            continue
        a, b = piv["if_quant"].fillna(0), piv["irf"].fillna(0)
        # regra 1: compartilhado e estável = maior min(freq IF quant, freq iRF) nas partições externas, se >= 0,5
        #          e presente em >= 50 % das subamostras nos dois métodos; desempate pela ordem das variáveis
        cand = pd.DataFrame({"min": np.minimum(a, b)})
        if {"if_quant", "irf"} <= set(ps.columns):
            cand["sub_min"] = np.minimum(ps["if_quant"].reindex(cand.index).fillna(0), ps["irf"].reindex(cand.index).fillna(0))
        else:
            cand["sub_min"] = np.nan
        ok = cand[(cand["min"] >= .5) & (cand["sub_min"] >= .5)]
        if len(ok):
            p = ok["min"].idxmax()
            out.append(dict(conjunto=c, tipo="compartilhado e estável", variavel_a=p[0], variavel_b=p[1], freq_if_quant=a[p], freq_irf=b[p],
                            freq_sub_min=cand.loc[p, "sub_min"]))
        else:
            out.append(dict(conjunto=c, tipo="compartilhado e estável", variavel_a="(nenhum par atende à regra)", variavel_b=""))
        # regra 2: priorizado de forma diferente = maior |freq IF quant − freq iRF|, se >= 0,5
        dd = (a - b).abs()
        if dd.max() >= .5:
            p = dd.idxmax()
            out.append(dict(conjunto=c, tipo="priorizado de forma diferente", variavel_a=p[0], variavel_b=p[1], freq_if_quant=a[p], freq_irf=b[p]))
        else:
            out.append(dict(conjunto=c, tipo="priorizado de forma diferente", variavel_a="(nenhum par atende à regra)", variavel_b=""))
    E = pd.DataFrame(out)
    E.to_csv(TAB / f"exemplos_regra_fixa_top{k}.csv", index=False)
    return E


def fig_exemplos(E, k=3):
    """Médias OBSERVADAS da resposta em uma grade de quantis do par (não são previsões nem efeitos causais).
    Conjunto mostrado: o primeiro, na ordem fixa dos conjuntos, em que as duas regras encontram um par."""
    ok = E[~E.variavel_a.str.startswith("(")]
    alvo = next((c for c in CONJ if (ok.conjunto == c).sum() == 2), None)
    if alvo is None:
        return
    d = pd.read_csv(RAIZ / "data" / "processed" / f"{alvo}.csv")
    mapa = json.load(open(RAIZ / "configs" / "mapa_variaveis.json"))[alvo]
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.3))
    dados = []
    for ax, (_, r) in zip(axs, ok[ok.conjunto == alvo].iterrows()):
        def col(v):
            cs = [c for c in mapa["colunas"] if mapa["variavel_original"][c] == v]
            if len(cs) == 1:
                return d[cs[0]]
            return pd.Series(np.select([d[cs[0]] == 1, d[cs[1]] == 1], [cs[0], cs[1]], "ref"), index=d.index)  # sexo
        xa, xb = col(r.variavel_a), col(r.variavel_b)
        ba = pd.qcut(xa, 5, duplicates="drop") if xa.dtype.kind in "fi" and xa.nunique() > 5 else xa
        bb = pd.qcut(xb, 5, duplicates="drop") if xb.dtype.kind in "fi" and xb.nunique() > 5 else xb
        g = d.groupby([ba, bb], observed=True)["y"].agg(["mean", "size"]).reset_index()
        g.columns = ["fa", "fb", "media", "n"]
        def ordem(v):  # intervalos em ordem numérica; categorias em ordem alfabética
            return (0, v.left, "") if isinstance(v, pd.Interval) else (1, 0, str(v))
        la, lb = sorted(g.fa.unique(), key=ordem), sorted(g.fb.unique(), key=ordem)
        M = np.full((len(lb), len(la)), np.nan); Nn = np.zeros_like(M)
        for _, q in g.iterrows():
            M[lb.index(q.fb), la.index(q.fa)] = q.media; Nn[lb.index(q.fb), la.index(q.fa)] = q.n
        cmap = matplotlib.colors.LinearSegmentedColormap.from_list("v", [FUN, CLA, MED, ESC])
        im = ax.imshow(M, cmap=cmap, origin="lower", aspect="auto")
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                ax.text(j, i, "" if np.isnan(M[i, j]) else f"{M[i, j]:.3g}\nn={int(Nn[i, j])}", ha="center", va="center", fontsize=6,
                        color="white" if np.nanmax(M) and M[i, j] > np.nanpercentile(M, 60) else TXT)
                if np.isnan(M[i, j]):
                    ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fc=NEU, hatch="///", ec="white"))
        rot = lambda v: f"{v.left:.3g}–{v.right:.3g}" if isinstance(v, pd.Interval) else str(v)  # noqa: E731
        ax.set_xticks(range(len(la)), [rot(x) for x in la], rotation=45, ha="right", fontsize=6)
        ax.set_yticks(range(len(lb)), [rot(x) for x in lb], fontsize=6)
        ax.set_xlabel(f"{r.variavel_a} (quintis observados)"); ax.set_ylabel(f"{r.variavel_b} (quintis observados)")
        ax.set_title(f"{r.tipo}\n{r.variavel_a} × {r.variavel_b}: top-{k} em IF quant. {r.freq_if_quant:.1f}, iRF {r.freq_irf:.1f}", fontsize=8)
        plt.colorbar(im, ax=ax, label=f"média observada de y ({UNID[alvo]})")
        g.insert(0, "par", f"{r.variavel_a}×{r.variavel_b}"); g.insert(0, "tipo", r.tipo); dados.append(g)
    fig.suptitle(f"Exemplos por regra fixa — {NOMES_C[alvo]}: médias observadas por célula (todas as linhas; sem modelo; não é evidência causal)",
                 weight="bold", fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=4)
    salvar(fig, "fig7_exemplos", pd.concat(dados).astype(str))


if __name__ == "__main__":
    fig_desenho()
    if (TAB / "previsao_por_particao.csv").exists():
        fig_previsao()
    if (TAB / "frequencia_selecao_pares.csv").exists():
        for k in (3, 5):
            fig_matriz(k); fig_estabilidade(k); fig_controles(k); fig_sintese(k)
        E = exemplos(3); exemplos(5)
        fig_exemplos(E, 3)
    print("figuras em", FIG)
