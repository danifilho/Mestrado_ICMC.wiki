# comparacao_regressao_interacoes_v1

Estudo exploratório com conjuntos reais do artigo do RSRF. Por orçamento, foram executados só **Concrete e Airfoil** (D15); Abalone, Robot e California ficaram auditados, mas não foram executados.
1. **Previsão:** iRF, IF, RF, RSRF e PRF (e a média do treino) com as mesmas partições e métricas.
2. **Interações:** os pares priorizados por IF (EIM quantitativa e qualitativa) e iRF (regressão, por faixa da resposta), comparados com controles derivados do RF (importância individual) e da correlação, quanto à concordância e à estabilidade.

Não há simulações nem gabarito de interações. Nada foi publicado, a Wiki não foi alterada e não houve commits.

## Documentos

| Arquivo | Conteúdo |
|---|---|
| `PROTOCOLO.md` | desenho, métodos, regras e análises (congelado em `configs/congelamento.json`) |
| `DECISOES.md` | decisões com data, motivo e impacto; reduções; ocorrências |
| `AUDITORIA_IRF_REGRESSAO.md` | como o iRF 2.0.0 funciona em regressão e a adaptação do extrator |
| `MANIFESTO_DADOS.md` | origem, licenças, hashes, unidades, duplicatas, grupos e transformações |
| `RELATORIO.md` | resultados, com a tabela de origem de cada número |
| `RESUMO_EXPOSITIVO.md` | versão para não especialistas |

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `fontes/` | rsrf-code-paper (clone em 55cba65), tarballs e fonte do iRF 2.0.0, cópias de conferência do OpenML |
| `data/raw/autores_rsrf/` | conjuntos e partições dos autores exportados dos RDS |
| `data/processed/` | matriz usada por todos os métodos (com `grupo`) e `particoes/` (com hashes) |
| `configs/` | `estudo.json` (grades, sementes, regras), `mapa_variaveis.json`, `selecao_externa.json` (seleção interna), `congelamento.json` |
| `src/` | `metodos.R` (adaptadores), `executar_tarefa.R` (uma tarefa), `pares.py` (listas, empates, Jaccard) |
| `scripts/` | `00`–`07` (pipeline), `estimar_custo.py`, `rodar_array.sb`, `testes.sb` |
| `tests/` | `test_irf_extrator.R` (HPCC), `test_pares.py` (local) |
| `resultados/brutos/` | uma pasta por tarefa (previsões, saídas nativas, `info.json`, `log.txt`) |
| `resultados/tabelas/` | tabelas de previsão, rankings completos, top-k, concordância, estabilidade, referência aleatória |
| `resultados/logs/` | listas de tarefas, `execucoes.tsv`, `falhas.tsv`, saídas do SLURM |
| `figuras/` | PNG e SVG; `figuras/dados/` com os dados de cada figura |
| `auditoria/` | auditoria dos dados, custo projetado e medido |

## Reprodução

Ambiente (HPCC da MSU):
- conda em `$SCRATCH/conda_envs/preditores`, com R 4.4.3, ranger 0.18.0, diversityForest 0.6.0, simpleRSRF 0.1.6, data.table, jsonlite e Python 3.12;
- iRF 2.0.0 em `$SCRATCH/bench_Rlib_irf2`;
- randomPlantedForest 0.2.1.9000 (6d6375d) no mesmo ambiente conda.

Cópia de trabalho: `$SCRATCH/comparacao_regressao_interacoes_v1`. Versões em `environments/`.

```bash
Rscript scripts/00_exportar_rds.R                 # local ou HPCC
python3 scripts/01_auditar_dados.py
python3 scripts/02_particoes.py
python3 tests/test_pares.py
sbatch scripts/testes.sb                          # HPCC: tests/test_irf_extrator.R
python3 scripts/03_tarefas.py piloto && sbatch --array=1-N --mem=16G --export=ALL,ETAPA=piloto scripts/rodar_array.sb
python3 scripts/estimar_custo.py; python3 scripts/projetar_planos.py
python3 scripts/03_tarefas.py piloto_prf && sbatch --array=1-4 --export=ALL,ETAPA=piloto_prf scripts/rodar_array.sb
python3 scripts/congelar.py "motivo"                # e, depois, python3 scripts/congelar.py --conferir
python3 scripts/03_tarefas.py interno  && sbatch --array=1-N%180 --export=ALL,ETAPA=interno scripts/rodar_array.sb
python3 scripts/04_selecionar.py
python3 scripts/03_tarefas.py externo  && sbatch --array=1-N --mem=16G --export=ALL,ETAPA=externo scripts/rodar_array.sb
python3 scripts/03_tarefas.py estabilidade && sbatch --array=1-N --mem=16G --export=ALL,ETAPA=estabilidade scripts/rodar_array.sb
python3 scripts/05_analisar_previsao.py
python3 scripts/06_analisar_interacoes.py
python3 scripts/07_figuras.py
```

Cada elemento do array é uma tarefa com 1 CPU. A execução retoma por tarefa, e por configuração na etapa interna. As falhas ficam em `resultados/logs/falhas.tsv`.
