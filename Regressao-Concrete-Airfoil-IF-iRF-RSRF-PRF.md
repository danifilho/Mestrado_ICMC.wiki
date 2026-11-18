# Regressão em Concrete e Airfoil: previsão de RF, IF, iRF, RSRF e PRF e pares de IF × iRF

**Execução: 18/11/2026. Documentação: 18/11/2026 (America/Sao_Paulo).**
- **Estudo:** `comparacao_regressao_interacoes_v1`.
- **Escopo:** reduzido por decisão do pesquisador. Foram executados dois dos cinco conjuntos do artigo do RSRF.
- **Página publicada:** a pedido do pesquisador.

**Resultado principal, em duas partes que não se misturam:**
- **Previsão:**
  - **Concrete:** o PRF teve o menor erro, 0,65 MPa abaixo do RF (IC 95 % de 0,32 a 0,97; menor nas 10 partições). RF, IF e RSRF ficaram próximos uns dos outros.
  - **Airfoil:** RF, IF, RSRF e PRF não se distinguiram.
  - **iRF:** errou mais nos dois conjuntos, na configuração padrão do pacote.
- **Pares:**
  - mesmo prevendo de forma próxima, IF e iRF apontam pares diferentes;
  - o Jaccard do top-3 é 0–0,13 no Concrete, contra 0,07 ao acaso;
  - no Airfoil é 0,29–0,50, contra 0,20 ao acaso;
  - essa divergência é maior do que a variação de cada método entre subamostras.
- **Sem gabarito:** não há lista de interações verdadeiras nesses conjuntos, e nenhum par é declarado "interação física" por aparecer num ranking.

**Material publicado** (cópias em `assets/regressao-interacoes-v1/` desta Wiki):
- [Relatório completo](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/documentos/RELATORIO.md) e [resumo expositivo](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/documentos/RESUMO_EXPOSITIVO.md);
- [Protocolo](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/documentos/PROTOCOLO.md) e [decisões D1–D15 e ocorrências](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/documentos/DECISOES.md);
- [Auditoria do iRF em regressão](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/documentos/AUDITORIA_IRF_REGRESSAO.md) e [manifesto dos dados](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/documentos/MANIFESTO_DADOS.md);
- [roteiro de reprodução (README)](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/documentos/README.md).

Páginas relacionadas: [IF, iRF, RSRF e PRF — métodos e resultados dos artigos](Algoritmos-IF-iRF-RSRF-PRF) · [Drosophila: IF × iRF e Tabela S1](Drosophila-IF-iRF-Tabela-S1).

---

## 1. Pergunta, origem do pedido e escopo executado

**O pedido.** O pesquisador pediu, em 17/11/2026, um estudo exploratório com duas perguntas:
1. **Previsão:** qual é o desempenho preditivo de iRF, IF, RF e RSRF, e quão precisas são as diferenças estimadas?
2. **Interações:** mesmo quando o desempenho preditivo é próximo, IF e iRF apontam combinações semelhantes?

A especificação previa os cinco conjuntos reais do artigo empírico do RSRF (Concrete, Airfoil, Abalone, Robot e California Housing), as grades de hiperparâmetros dos autores e um teto de 40 CPU-h no HPCC, que não podia ser ampliado.

**Por que o escopo foi reduzido.**
- **Projeção:** o piloto técnico (17/11) mediu o custo de cada método e projetou ~9.700 CPU-h para o desenho completo ([custo e projeções](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/auditoria/CUSTO_PILOTO.md)).
- **Onde está o custo:** o RSRF, implementado em R puro, e a EIM do IF com 20.000 árvores.
- **Escolha:** em 18/11, depois de discutir as opções, o pesquisador escolheu um escopo que cabia no saldo e acrescentou o PRF à comparação preditiva. A decisão está registrada como D15.

| Item | Especificação original | Executado |
|---|---|---|
| Conjuntos | Concrete, Airfoil, Abalone, Robot, California | **Concrete e Airfoil**, os dois de menor n; a regra foi fixada antes de qualquer resultado |
| Métodos de previsão | média, RF, IF, iRF, RSRF | média, RF, IF, iRF, RSRF **e PRF** |
| Grades | as dos autores (por exemplo, `mtry` 1..p; `npairs` 1..250) | compactas: extremos e ponto médio (seção 4) |
| Árvores na seleção interna | integrais | **1/5** em todos os métodos; o ajuste final é integral |
| EIM do IF | 20.000 árvores (padrão do pacote) | **2.000** |
| Partições, controles, estabilidade | 5 × 2 externas, 3 internas, 3 sementes, 20 subamostras | **inalterados** |

**Custo efetivo:** 30,9 CPU-h de 40, somando testes, pilotos e execução. Nenhuma tarefa da execução principal falhou.

---

## 2. De onde vêm os dois conjuntos e como eles são

### 2.1 Proveniência

**Arquivos usados:** os preparados pelos autores do RSRF, no repositório [rblrblrbl/rsrf-code-paper](https://github.com/rblrblrbl/rsrf-code-paper), commit `55cba6531dd77c2b1d58460b8672c6d7a222fc14` (15/06/2025), pasta `data_examples_nestedcv/datasets/`. Essa pasta acompanha a versão atual do artigo (Blum, Hiabu, Mammen e Meyer, *Pure interaction effects unseen by Random Forests*, CSDA 2025; [arXiv:2406.15500v2](https://arxiv.org/abs/2406.15500)).

**Conferência com as fontes originais.**
- **Cópias de comparação:** baixamos as do OpenML, com os ids citados no artigo.
- **Resultado:** os arquivos dos autores coincidem linha a linha e valor a valor com essas cópias, com diferença absoluta máxima 0.
- **Substituições:** nenhuma. Nenhum conjunto foi trocado por outro de nome parecido.

| | Concrete | Airfoil |
|---|---|---|
| Fonte original | UCI *Concrete Compressive Strength*; Yeh, I-C. (1998), *Modeling of strength of high-performance concrete using artificial neural networks*, Cement and Concrete Research 28(12):1797–1808 | UCI *Airfoil Self-Noise*; Brooks, T. F., Pope, D. S. e Marcolini, M. A. (1989), *Airfoil self-noise and prediction*, NASA Reference Publication 1218 |
| Cópia de conferência | OpenML 44959, versão 7 | OpenML 43919, versão 1 |
| Licença | CC BY 4.0 | CC BY 4.0 |
| Arquivo dos autores | `dataset_concrete.RDS` | `dataset_airfoil.RDS` |
| sha256 do CSV exportado dos autores | `904209b5…cf88a` | `44ddd1ac…bc260` |
| sha256 da cópia OpenML | `510beb3f…6cf8ec` | `f54d1d14…b018a8` |
| sha256 da matriz usada (`dados/<conjunto>.csv`) | `b03101b4…4bae` | `5de6380d…66ba` |

Os hashes completos estão em [`auditoria/dados_auditoria.json`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/auditoria/dados_auditoria.json). As descrições das variáveis abaixo vêm dos metadados do OpenML e da UCI; as estatísticas foram calculadas por nós sobre a matriz usada.

### 2.2 Concrete — resistência do concreto

**O que é:** cada linha é uma **mistura de concreto**.
- **Entradas:** as quantidades de sete ingredientes (kg por m³ de mistura) e a idade do corpo de prova no ensaio (dias).
- **Resposta:** a resistência à compressão, em MPa.
- **Segundo a descrição da fonte:** a resistência é uma função "altamente não linear" da idade e dos ingredientes.
- **Tamanho:** 1.030 linhas, 8 preditores, nenhum valor ausente.

| Variável | Unidade | Mín. | Mediana | Máx. | Valores distintos | Zeros |
|---|---|---:|---:|---:|---:|---:|
| cement (cimento) | kg/m³ | 102 | 272,9 | 540 | 280 | 0 |
| blast_furnace_slag (escória de alto-forno) | kg/m³ | 0 | 22 | 359,4 | 187 | 466 |
| fly_ash (cinza volante) | kg/m³ | 0 | 0 | 200,1 | 163 | 566 |
| water (água) | kg/m³ | 121,8 | 185 | 247 | 205 | 0 |
| superplasticizer (superplastificante) | kg/m³ | 0 | 6,35 | 32,2 | 155 | 379 |
| coarse_aggregate (agregado graúdo) | kg/m³ | 801 | 968 | 1.145 | 284 | 0 |
| fine_aggregate (agregado miúdo) | kg/m³ | 594 | 779,5 | 992,6 | 304 | 0 |
| age (idade) | dias | 1 | 28 | 365 | **14** | 0 |
| **strength (resposta)** | MPa | 2,33 | 34,44 | 82,60 | 938 | 0 |

**Características que importam para a análise:**
- **Resposta:** média 35,8 MPa, desvio-padrão 16,7 MPa. Prever sempre a média dá RMSE ≈ 16,7 MPa, a referência da tabela de resultados.
- **Idade:** só 14 valores distintos, porque os ensaios são feitos em idades padronizadas (1, 3, 7, 28, 90 dias…).
- **Zeros:** muitas misturas não usam escória, cinza ou superplastificante, então essas variáveis têm massa grande em zero.
- **Correlação com a resposta** (Spearman): idade 0,60 e cimento 0,48 são as mais fortes.
- **Correlação entre preditores:** o par mais forte é água × superplastificante (0,69), seguido de cinza × superplastificante (0,45) e cimento × cinza (0,42). São justamente os três pares do controle de correlação (seção 5).
- **Duplicatas:** 53 linhas têm vetor X repetido, em 19 grupos de 2 a 4 linhas. 36 são duplicatas completas (X e y iguais) e 9 grupos têm respostas diferentes para a mesma receita.
- **Unidade de partição:** o **grupo de X idêntico**, 996 grupos. Assim, duplicatas nunca ficam uma no treino e outra no teste.

### 2.3 Airfoil — ruído de perfil aerodinâmico

**O que é:** medidas da NASA do **ruído aerodinâmico próprio** de perfis NACA 0012 de diferentes tamanhos, em túnel de vento, com várias velocidades e ângulos de ataque.
- **Montagem:** a envergadura e a posição do microfone foram as mesmas em todos os ensaios.
- **Linha:** cada linha é uma combinação de configuração experimental e frequência.
- **Resposta:** o nível de pressão sonora em escala, em dB.
- **Tamanho:** 1.503 linhas, 5 preditores, nenhum valor ausente.

| Variável | Unidade | Mín. | Mediana | Máx. | Valores distintos |
|---|---|---:|---:|---:|---:|
| frequency (frequência) | Hz | 200 | 1.600 | 20.000 | 21 |
| angle (ângulo de ataque) | graus | 0 | 5,4 | 22,2 | 27 |
| length (corda do perfil) | m | 0,0254 | 0,1016 | 0,3048 | **6** |
| velocity (velocidade do escoamento) | m/s | 31,7 | 39,6 | 71,3 | **4** |
| thickness (espessura de deslocamento no lado de sucção) | m | 0,0004 | 0,005 | 0,058 | 105 |
| **pressure (resposta)** | dB | 103,4 | 125,7 | 141,0 | 1.456 |

**Características que importam para a análise:**
- **Resposta:** média 124,8 dB, desvio-padrão 6,9 dB. Prever a média dá RMSE ≈ 6,9 dB.
- **Desenho fatorial incompleto:** há 6 cordas, 4 velocidades, 27 ângulos e uma varredura de até 21 frequências por configuração.
- **Thickness não é controlada:** é uma grandeza **derivada** do escoamento e depende do ângulo, da velocidade e da corda.
- **Correlação entre preditores** (Spearman): angle × thickness 0,88 e angle × length 0,47. Ângulos acima de ~7° só foram ensaiados com cordas de até ~0,15 m (seção 6.7).
- **Correlação com a resposta:** de −0,34 (frequência) a 0,12 (velocidade). Nenhuma variável sozinha tem associação monotônica forte com o ruído.
- **Estrutura de grupos:** as linhas vêm de **106 configurações experimentais** (ângulo, corda, velocidade, espessura), cada uma com 8 a 19 frequências (mediana 14) medidas no mesmo ensaio.
- **Unidade de partição:** a **configuração**, 106 grupos.
  - **Diferença em relação aos autores:** os autores do RSRF dividiram por linha.
  - **O que o RMSE estima aqui:** o erro em **configurações novas** dentro das faixas observadas, e não em frequências novas de configurações já vistas.
  - **Consequência:** **não é comparável** ao RMSE da figura 6 do artigo do RSRF.

### 2.4 O que não foi feito com os dados

**Nenhuma transformação foi aplicada:**
- a resposta foi mantida numérica, sem conversão para classificação;
- nenhum pré-processamento foi aprendido no treino;
- todos os métodos recebem as mesmas linhas e colunas.

Nos códigos, as colunas são renomeadas para `c01…cNN`, e o mapa de volta para os nomes originais fica em [`configs/mapa_variaveis.json`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/configs/mapa_variaveis.json).

---

## 3. O que foi feito, etapa por etapa, e onde está o código

**Onde fica o estudo:** a pasta `experimentos/comparacao_regressao_interacoes_v1/`, na cópia local de trabalho do repositório. Ela **não foi commitada** no repositório principal. As cópias publicadas ficam em `assets/regressao-interacoes-v1/codigo/` desta Wiki.

**Única alteração nas cópias:** o caminho do diretório pessoal de trabalho no HPCC foi substituído por `$SCRATCH`. Por isso os hashes de `metodos.R`, `rodar_array.sb` e `testes.sb` diferem dos registrados em [`congelamento.json`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/configs/congelamento.json).

**Ambiente** (HPCC da MSU, SLURM, 1 CPU por tarefa):
- R 4.4.3 com ranger 0.18.0, diversityForest 0.6.0, simpleRSRF 0.1.6, iRF 2.0.0 e randomPlantedForest 0.2.1.9000 (commit 6d6375d);
- Python 3.12.

A base dos links abaixo é `https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/`, abreviada como `…/`.

| # | Etapa | O que faz | Código | Saída principal |
|---|---|---|---|---|
| 1 | Exportação | lê os RDS dos autores e exporta dados e partições deles para CSV/JSON | [`scripts/00_exportar_rds.R`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/00_exportar_rds.R) | `data/raw/autores_rsrf/` (local) |
| 2 | Auditoria dos dados | confere valor a valor com o OpenML; mede duplicatas, grupos e faixas; grava a matriz usada com a coluna `grupo` | [`scripts/01_auditar_dados.py`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/01_auditar_dados.py) | [`dados/concrete.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/dados/concrete.csv), [`dados/airfoil.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/dados/airfoil.csv), [`auditoria/`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/auditoria/dados_auditoria.json) |
| 3 | Partições | 5 folds externos × 2 repetições e 3 internos, por grupo; 20 subamostras de 80 % dos grupos do treino r1f1; verifica que nenhum grupo é dividido | [`scripts/02_particoes.py`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/02_particoes.py) | [`dados/particoes/`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/dados/particoes/manifesto_particoes.json) (índices 1-based, com sha256) |
| 4 | Testes | **extrator do iRF:** reprodução da floresta nativa, faixas, recuperação de sinal regional e rótulos de grupo; **RSRF:** previsão vetorizada idêntica à do pacote; **regras de pares:** 20 verificações | [`tests/test_irf_extrator.R`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/tests/test_irf_extrator.R), [`tests/test_pares.py`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/tests/test_pares.py) | todos OK; o item 5 registra que as listas do iRF não se reproduzem pela semente (o RIT é semeado pelo relógio) |
| 5 | Piloto técnico e custo | mede tempo e memória nos extremos das grades e projeta planos; nenhuma previsão nem lista foi analisada | [`scripts/03_tarefas.py`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/03_tarefas.py) (etapas `piloto` e `piloto_prf`), [`scripts/projetar_planos.py`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/projetar_planos.py) | [`auditoria/CUSTO_PILOTO.md`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/auditoria/CUSTO_PILOTO.md), [`projecao_planos.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/auditoria/projecao_planos.csv) |
| 6 | Congelamento | sha256 de dados, partições, configuração, código e protocolo, antes da execução principal; conferido no HPCC antes de cada etapa | [`scripts/congelar.py`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/congelar.py) | [`configs/congelamento.json`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/configs/congelamento.json) |
| 7 | Seleção interna (job 21304401) | cada configuração da grade é ajustada no treino externo menos um fold interno e prevê esse fold; 360 tarefas | [`scripts/03_tarefas.py interno`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/03_tarefas.py), [`src/executar_tarefa.R`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/src/executar_tarefa.R), [`src/metodos.R`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/src/metodos.R), [`scripts/rodar_array.sb`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/rodar_array.sb) | previsões internas por configuração (local) |
| 8 | Escolha da configuração | menor RMSE médio nos 3 folds internos; empate → primeira da grade; o teste externo nunca é lido | [`scripts/04_selecionar.py`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/04_selecionar.py) | [`configs/selecao_externa.json`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/configs/selecao_externa.json), [`tabelas/selecao_interna.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/selecao_interna.csv) |
| 9 | Ajuste externo e extração (job 21305329) | ajuste final no treino externo, previsão do teste; **IF:** EIM numa chamada separada; **iRF:** pares por faixa; **RF:** importância por permutação nos 3 folds internos; 120 tarefas | mesmos `executar_tarefa.R` e `metodos.R` (funções `extrair_if`, `extrair_irf`, `importancia_permutacao`) | previsões externas e saídas nativas (local) |
| 10 | Estabilidade (job 21305734) | na partição r1f1, com hiperparâmetros congelados: 2 sementes extras e 20 subamostras para IF, iRF e RF; 132 tarefas | `03_tarefas.py estabilidade` | listas por semente e subamostra (local) |
| 11 | Análise da previsão | métricas por partição, diferenças pareadas com o t reamostrado corrigido, custos | [`scripts/05_analisar_previsao.py`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/05_analisar_previsao.py) | [`previsao_resumo.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/previsao_resumo.csv), [`previsao_diferencas_pareadas.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/previsao_diferencas_pareadas.csv), [`previsao_por_particao.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/previsao_por_particao.csv), [`previsoes_externas.csv.gz`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/previsoes_externas.csv.gz) |
| 12 | Análise dos pares | listas, top-k, empates, Jaccard, frequência de seleção, estabilidade, referência aleatória | [`scripts/06_analisar_interacoes.py`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/06_analisar_interacoes.py), [`src/pares.py`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/src/pares.py) | [`rankings_completos.csv.gz`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/rankings_completos.csv.gz), [`concordancia_resumo.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/concordancia_resumo.csv), [`estabilidade_vs_concordancia.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/estabilidade_vs_concordancia.csv), [`frequencia_selecao_pares.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/frequencia_selecao_pares.csv) |
| 13 | Figuras | sete figuras em PNG e SVG, com os dados de cada uma | [`scripts/07_figuras.py`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/scripts/07_figuras.py) | `figuras/` e `figuras/dados/` |

**Parâmetros, grades e sementes:** em [`configs/estudo.json`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/codigo/configs/estudo.json).
- Semente principal: 2026.
- Sementes extras: 2027 e 2028.
- Subamostras: semente 3026.

A ordem dos comandos está no [README](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/documentos/README.md).

---

## 4. Métodos e parâmetros (Parte I)

Todos os métodos são usados em **regressão**, porque a resposta é numérica. p é o número de colunas: 8 no Concrete e 5 no Airfoil.

| Método | Implementação | Fixo | Ajustado na seleção interna | Fonte das escolhas |
|---|---|---|---|---|
| Média do treino | — | — | — | referência constante |
| RF | ranger 0.18.0 | 500 árvores, `min.node.size` 5, bootstrap | `mtry` ∈ {1, ⌈p/2⌉, p} | Blum et al. 2025, tabela 17; grade compacta |
| IF | diversityForest 0.6.0, `interactionfor` | 500 árvores, `min.node.size` 5, bootstrap | `npairs` ∈ {1, 10, 50} | idem |
| RSRF | simpleRSRF 0.1.6 (versão do artigo), RSRF-NF | 100 árvores, largura 30, profundidade 2, nó mínimo 5, CART-CART incluído | `mtry` ∈ {1, ⌈p/2⌉, p} | idem |
| iRF | iRF 2.0.0 | randomForest de regressão com os padrões do pacote: 500 árvores, **`mtry = floor(p/3)`**, `nodesize` 5 | iteração K ∈ 1..5 (um ajuste dá as cinco) | Basu et al. 2018 (K por validação cruzada) |
| PRF | randomPlantedForest 0.2.1.9000, `rpf` | perda L2, 50 árvores, `split_try` 10, `t_try` 0,4 | `max_interaction` ∈ {1, 2, p} × `splits` ∈ {30, 100} | Hiabu, Mammen e Meyer, arXiv:2012.14563v3; grade compacta nossa |

**Seleção interna:** 3 folds internos, todos os métodos com 1/5 das árvores (RF, IF e iRF 100; RSRF 20; PRF 10). O ajuste final no treino externo usa o número integral.

**Métricas:** no teste externo, RMSE (principal), MAE e R², e o tempo de ajuste, seleção e extração.

**Incerteza das diferenças:**
- **Procedimento:** para cada par de métodos, a diferença de RMSE nas mesmas 10 partições, com IC 95 % pelo **t reamostrado corrigido** de Nadeau e Bengio (2003).
- **Por que corrigido:** a variância é multiplicada por (1/10 + n_teste/n_treino), com 9 graus de liberdade, porque as partições compartilham dados.
- **Leitura:** não há limite de equivalência. Um intervalo que inclui zero é lido como "não foi demonstrada diferença nesta avaliação".

---

## 5. Listas de pares e controles (Parte II)

Só IF e iRF têm extrator de pares. RSRF e PRF entram só na previsão.

| Lista | Como é construída |
|---|---|
| **IF quant.** / **IF qual.** | EIM quantitativa e qualitativa de uma chamada **separada** de `interactionfor` (`importance = "both"`), com o `npairs` selecionado e 2.000 árvores. **Não** é a floresta usada na previsão. |
| **iRF (todas)** — principal | pares (conjuntos de tamanho 2) retornados diretamente pelo RIT na iteração K selecionada, usando todas as folhas (`class.cut = NULL`); 30 bootstraps; ordenados por estabilidade e depois por prevalência |
| **iRF (faixa sup.)** / **(faixa inf.)** | as mesmas florestas bootstrap, mas só folhas com previsão > Q(2/3), ou ≤ Q(1/3), do y do treino. A faixa inferior é **adaptação do extrator** ([auditoria](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/documentos/AUDITORIA_IRF_REGRESSAO.md)) |
| **iRF (projeção)** | secundária: conjuntos de ordem > 2 projetados nos seus pares |
| **Controle: importância** | importância por permutação do RF nas validações internas; par ordenado pela soma dos postos individuais. Representa "juntar as variáveis mais importantes sozinhas", sem nenhum modelo de interação |
| **Controle: correlação** | \|Spearman\| entre os dois preditores no treino, sem usar a resposta |

**Regras comuns:**
- **Listas curtas:** o iRF devolve só os pares que encontrou, e listas curtas **não são completadas**.
- **Empates:** a ordem segue um desempate reproduzível. Em paralelo, mede-se o efeito de 2.000 desempates aleatórios.
- **Cortes:** top-3 (principal) e top-5 (sensibilidade).
- **Medida de concordância:** o **Jaccard** = |A ∩ B| / |A ∪ B| entre duas listas de k pares. Vale 0 sem nenhum par em comum e 1 com listas iguais.
- **Referência aleatória:** o Jaccard esperado entre duas listas sorteadas do mesmo tamanho, pela hipergeométrica exata. Para k = 3, é 0,067 com 28 pares (Concrete) e 0,20 com 10 pares (Airfoil).

---

## 6. Resultados: figuras, elementos e interpretação

As figuras usam a paleta verde do projeto, com símbolos, hachuras e rótulos, para que não dependam só da cor. Cada figura tem PNG, SVG e os dados plotados em [`figuras/dados/`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/figuras/dados/fig2_previsao.csv). As figuras 3 a 6 também existem na versão top-5 (`_top5`), como sensibilidade.

### 6.1 Figura 1 — desenho do estudo

![Figura 1: desenho do estudo](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/figuras/fig1_desenho.png)

**O que é:** um esquema, sem dados.

**Elementos:**
- as duas caixas à esquerda são os insumos comuns: os conjuntos e as partições compartilhadas;
- a caixa de cima é a **Parte I** (previsão) e a de baixo, a **Parte II** (pares);
- as caixas à direita mostram como cada parte é resumida;
- a seta tracejada indica que a Parte II **reaproveita a configuração selecionada** na Parte I (o `npairs` do IF e o K do iRF), escolhida só no treino.

**Como ler:** as duas perguntas são respondidas com dados e métricas próprios. Nenhum número de previsão é usado como evidência sobre pares, nem o contrário.

### 6.2 Figura 2 — desempenho preditivo

![Figura 2: previsão](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/figuras/fig2_previsao.png)

**O que é:** o erro de previsão no teste externo. Há uma linha por conjunto, e as unidades são diferentes, então as linhas não se comparam entre si.

**Elementos do painel esquerdo:**
- cada símbolo é o RMSE de uma das 10 partições externas;
- o traço horizontal é a média;
- os símbolos identificam o método: × média, ● RF, ■ IF, ◆ RSRF, ▲ iRF, ▽ PRF.

**Elementos do painel direito:**
- a **diferença pareada** de RMSE de cada método contra o RF, calculada nas mesmas partições;
- o símbolo é a média e a barra, o IC 95 % pelo t corrigido;
- o texto mostra a média e o intervalo;
- a linha pontilhada em 0 marca "sem diferença";
- valores negativos indicam **menor** erro que o RF.

**O que mostra** (fonte: [`previsao_resumo.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/previsao_resumo.csv), [`previsao_diferencas_pareadas.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/previsao_diferencas_pareadas.csv)):

| Método | Concrete RMSE (MPa) | Airfoil RMSE (dB) |
|---|---|---|
| Média do treino | 16,68 | 6,93 |
| RF | 4,97 (4,34–5,67) | 2,82 (2,12–3,55) |
| IF | 4,94 (4,39–5,43) | 2,69 (2,14–3,28) |
| RSRF | 5,15 (4,48–5,60) | 2,76 (2,11–3,35) |
| iRF | 5,23 (4,62–5,83) | 3,85 (2,71–4,79) |
| PRF | **4,32** (3,64–5,04) | 2,64 (2,03–3,06) |

**Concrete:**
- **PRF − RF = −0,65 MPa**, IC [−0,97; −0,32], com o PRF menor nas 10 partições.
- **iRF − RF = +0,26**, IC [+0,06; +0,46].
- **IF − RF** e **RSRF − RF**: os intervalos incluem zero.
- **IF − RSRF = −0,21**, IC [−0,36; −0,06].

**Airfoil:**
- **iRF − RF = +1,03 dB**, IC [+0,53; +1,53].
- PRF, IF e RSRF contra o RF: os intervalos incluem zero (de −0,17 a −0,06).

**Como interpretar:**
- No Concrete, o PRF se destaca.
- No Airfoil, os quatro melhores **não foram distinguidos**. Isso não demonstra equivalência: intervalos de ±0,2–0,4 dB comportam diferenças práticas.
- **O pior desempenho do iRF não deve ser lido como "o iRF prevê mal".** Ele usou `mtry = floor(p/3)`, que é 1 no Airfoil e 2 no Concrete, sem ajuste, enquanto o RF escolheu `mtry` de 3 a 8. Essa explicação é plausível, mas **não foi testada**.

**Esforço desigual:**
- a seleção interna de uma partição levou ~40 s no RF e ~9.000 s no RSRF;
- o ajuste final levou ~1,4 s no RF e ~730 s no RSRF;
- o IF gastou ~8–9 min por partição com a EIM.

**Cuidado:** IF (`npairs` 50 em 15/20 partições), PRF (`splits` 100 em 20/20) e RF (`mtry` = p em 12/20) escolheram o **limite superior** das grades compactas. Com grades maiores, eles poderiam errar menos. As grades não foram ampliadas depois de ver o resultado ([`selecao_interna.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/selecao_interna.csv)).

### 6.3 Figura 3 — matriz de pares × métodos

![Figura 3: pares × métodos](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/figuras/fig3_matriz_pares_top3.png)

**O que é:** para cada par de variáveis (linhas) e cada lista (colunas), a **fração das 10 partições externas** em que o par aparece no top-3.

**Elementos:**
- há um painel por conjunto: Concrete com os 28 pares possíveis e Airfoil com os 10;
- o verde mais escuro significa presença mais frequente, e o número na célula é a frequência (de .1 a 1);
- branco significa que o par nunca aparece no top-3;
- as linhas verticais separam três blocos: **IF** (quant., qual.), **iRF** (todas, faixa sup., faixa inf.) e **controles** (importância, correlação);
- a hachura, que não ocorreu aqui, marcaria uma lista indisponível, com menos de k pares.

**Como ler:** uma linha cheia de verde nos dois blocos de detectores é um par que IF e iRF compartilham. Verde só num bloco é um par que um método prioriza e o outro não.

**O que mostra:**
- **Concrete:**
  - **iRF:** cement × age, cement × blast_furnace_slag e blast_furnace_slag × age;
  - **IF quant.:** superplasticizer × age, cement × water e cement × superplasticizer;
  - **IF qual.:** superplasticizer × fine_aggregate e coarse_aggregate × fine_aggregate.
  - Os blocos quase não se sobrepõem, e IF quant. e IF qual. também não.
  - As linhas do iRF repetem as do controle de importância (cement × age, blast_furnace_slag × age).
- **Airfoil:**
  - frequency × length está em todas as listas, exceto no controle de correlação;
  - frequency × angle está no iRF e no IF qual.;
  - angle × length aparece só no iRF e no controle de correlação.
- As três faixas do iRF dão quase as mesmas linhas.

**Cuidado:** a frequência mede repetibilidade entre partições, não "força" nem veracidade da interação.

### 6.4 Figura 4 — estabilidade dentro do método × concordância entre métodos

![Figura 4: estabilidade e concordância](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/figuras/fig4_estabilidade_concordancia_top3.png)

**O que é:** compara duas fontes de variação no top-3, na partição designada (r1f1), com os hiperparâmetros congelados.

**Elementos:**
- **à esquerda da faixa cinza, a variação dentro de cada lista:**
  - ● é o Jaccard médio entre as 20 subamostras de 80 % dos grupos, para todos os pares de subamostras (190 comparações);
  - ▲ é o Jaccard médio entre as 3 sementes, nos mesmos dados;
- **à direita da faixa, a concordância entre listas diferentes:**
  - □ é o Jaccard entre duas listas calculadas na mesma subamostra;
  - a barra vai do mínimo ao máximo nas 20 subamostras;
- a linha tracejada é a referência aleatória.

**Como ler:** se a concordância entre métodos (□) fosse próxima da estabilidade de cada método (●, ▲), as diferenças entre listas seriam explicáveis pelo ruído de cada método. Quando □ fica bem abaixo, a divergência entre métodos é maior que a variação interna.

**O que mostra** (fonte: [`estabilidade_vs_concordancia.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/estabilidade_vs_concordancia.csv)):
- **Concrete:**
  - dentro do método, entre subamostras: IF quant. 0,56, IF qual. 0,63, iRF 0,80;
  - entre métodos: IF quant. × iRF 0,16 e IF qual. × iRF 0,00.
- **Airfoil:**
  - dentro do método: IF quant. 0,77, IF qual. 0,75, iRF 1,00;
  - entre métodos: 0,22 e 0,46.
- Nos dois conjuntos, **a divergência entre métodos supera a variação interna**.

**Cuidados:**
- **iRF em 1,0:** reflete em parte a **saturação** da estabilidade com poucas variáveis. Em média, 3,8 pares no Concrete e 3,1 no Airfoil atingem estabilidade 1 nos bootstraps, e o top-3 passa a ser decidido pelo desempate por prevalência ([`irf_estabilidade_interna.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/irf_estabilidade_interna.csv)).
- **Alcance da medida:** a estabilidade foi medida com hiperparâmetros fixos, não para todo o processo de seleção.

### 6.5 Figura 5 — comparação com os controles

![Figura 5: controles](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/figuras/fig5_controles_top3.png)

**O que é:** o quanto cada detector se parece com as duas listas de controle, que **não modelam interação**.

**Elementos:**
- **painel esquerdo:** contra o controle de importância individual; **painel direito:** contra o controle de correlação entre preditores;
- símbolos: ■ IF quant., ◆ IF qual., ▲ iRF (todas);
- o símbolo é o Jaccard médio nas 10 partições, e a barra vai do mínimo ao máximo;
- o traço tracejado é a referência aleatória de cada conjunto.

**Como ler:** um detector próximo do controle de importância pode estar apenas combinando as variáveis mais importantes sozinhas. Um detector próximo do controle de correlação pode estar captando dependência entre preditores.

**O que mostra** (fonte: [`concordancia_resumo.csv`](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/tabelas/concordancia_resumo.csv)):
- **Concrete:**
  - o iRF se aproxima do controle de importância (0,41; 0,67 no top-5), e o IF quant. bem menos (0,10);
  - nenhum detector se aproxima do controle de correlação (≤ 0,02).
- **Airfoil:**
  - o IF qual. se aproxima do controle de importância (0,65);
  - contra o controle de correlação, todos ficam no valor do acaso (0,20).
  - Mesmo assim, o par angle × length, que o iRF põe no topo, é um dos três mais correlacionados (Spearman 0,47).

**Cuidado:** o controle de importância não é um modelo aditivo puro. O RF de onde ele sai pode explorar interações internamente.

### 6.6 Figura 6 — síntese por conjunto

![Figura 6: síntese](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/figuras/fig6_sintese_top3.png)

**O que é:** conecta as duas perguntas lado a lado, sem fundi-las.

**Elementos:**
- **painel 1:** RMSE(IF) − RMSE(iRF) em % do RMSE médio do RF, com IC 95 % corrigido; à esquerda de zero, o IF erra menos;
- **painel 2:** o Jaccard do top-3 entre IF e iRF nas partições externas;
  - ■ é o IF quant. × iRF, com barra de mínimo a máximo;
  - ◆ é o IF qual. × iRF;
  - o traço vertical é a referência aleatória;
- **painel 3:** a estabilidade (Jaccard médio entre as 20 subamostras) de IF quant. (■), IF qual. (◆) e iRF (▲).

**Como ler:**
- **No Concrete:** IF e iRF diferem pouco na previsão (o IF erra o equivalente a ~6 % do RMSE do RF a menos), mas suas listas quase não coincidem, embora cada uma seja razoavelmente estável. É o caso central da pergunta 2.
- **No Airfoil:** a diferença preditiva é grande (o iRF erra o equivalente a ~41 % do RMSE do RF a mais) e a concordância das listas fica perto do acaso.

**Cuidado:** no painel 1, a posição vertical dos dois conjuntos não se alinha com a dos demais painéis. Use os rótulos.

### 6.7 Figura 7 — exemplos escolhidos por regra fixa

![Figura 7: exemplos](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/figuras/fig7_exemplos.png)

**O que é:** dois pares do Airfoil escolhidos por regras **definidas antes** dos resultados. Não foram escolhidos por serem visualmente atraentes.
- **"Compartilhado e estável":** o par com maior mín(frequência no IF quant., frequência no iRF), desde que ≥ 0,5 e presente em ≥ 50 % das subamostras nos dois métodos. O resultado foi **frequency × length**.
- **"Priorizado de forma diferente":** o maior |frequência no IF quant. − frequência no iRF|, desde que ≥ 0,5. O resultado foi **angle × length** (IF quant. 0,0; iRF 1,0).
- **Por que o Airfoil:** a figura mostra o primeiro conjunto, na ordem fixa, em que as duas regras encontram um par. No Concrete nenhum par atende à primeira regra.

**Elementos:**
- cada célula cruza um intervalo de quintis observados de uma variável (eixo x) com um da outra (eixo y);
- o número de cima é a **média observada** de y (dB) nas linhas daquela célula, e `n` é o número de linhas;
- a cor segue a mesma média, na escala à direita;
- a hachura cinza marca combinações **sem nenhuma observação**.

**Como ler:**
- **frequency × length:** o ruído cai com a frequência, e a queda é mais forte para cordas longas. É um padrão compatível com dependência conjunta.
- **angle × length:** o padrão está misturado com a lacuna do desenho experimental. Ângulos acima de ~7° só foram ensaiados com cordas de até ~0,15 m, e as células vazias mostram isso. A coocorrência nos caminhos do iRF pode refletir essa dependência entre os preditores.

**Cuidados:** são médias brutas de todas as linhas, e não previsões dos modelos. Não controlam as outras variáveis (velocidade, espessura) e **não são evidência causal nem física**.

---

## 7. Respostas às perguntas de interpretação da especificação

| Pergunta | Concrete | Airfoil |
|---|---|---|
| 1. Diferenças preditivas claras ou estimativas próximas e incertas? | **claras:** PRF < demais e iRF > RF e IF; **próximas e incertas:** RF, IF e RSRF | **clara:** iRF > demais; **próximas e incertas:** RF, IF, RSRF e PRF |
| 2. IF e iRF priorizam os mesmos pares? | quase não: Jaccard 0,13 (quant.) e 0 (qual.); acaso 0,07 | em parte: frequency × length é comum; Jaccard 0,29–0,50; acaso 0,20 |
| 3. A discordância entre métodos é maior que a variação dentro de cada um? | sim (0–0,16 contra 0,56–0,80) | sim (0,22–0,46 contra 0,75–1,0) |
| 4. As listas se aproximam dos controles? | o iRF, do controle de importância (0,41); nenhuma, do de correlação | o IF qual., do de importância (0,65); o iRF destaca um par correlacionado |
| 5. O que depende da faixa do iRF? | pouco: a faixa superior coincide com "todas" (0,95) e a inferior menos (0,75); a conclusão da pergunta 2 não muda | nada: as três faixas dão o mesmo top-3 |
| 6. O que muda com o corte ou o desempate? | no top-5, IF quant. × iRF sobe para 0,36 (acaso 0,11); o desempate aleatório leva o top-3 a 0,20; a ordem qualitativa se mantém | é sensível: com desempate aleatório, IF qual. × iRF cai de 0,50 para 0,35 e IF quant. × iRF fica abaixo do acaso; no top-5, a concordância fica próxima do acaso |

**Explicações alternativas para listas diferentes**, que não foram separadas aqui:
- instabilidade de cada método;
- dependência entre preditores;
- desenho experimental desbalanceado (Airfoil);
- diferença entre os extratores (EIM × RIT);
- saturação da estabilidade do iRF.

**Listas diferentes não implicam mecanismos diferentes.**

---

## 8. Limitações, decisões e o que não foi executado

- **Conjuntos:** só dois, pequenos (n = 1.030 e 1.503). Abalone, Robot e California foram auditados, mas não executados, e com eles ficaram de fora o caso multicoluna (sexo do Abalone) e o caso espacial (California).
- **Grades:** compactas, com 1/5 das árvores na seleção, e escolhas no limite superior em vários métodos.
- **EIM:** calculada com 2.000 árvores, e não 20.000. Ela tende a variar mais entre sementes.
- **iRF:**
  - `mtry` ficou no padrão do pacote, sem ajuste;
  - o RIT é semeado pelo relógio, então as listas não se reproduzem exatamente pela semente;
  - a estabilidade satura com p pequeno.
- **Airfoil:** com 10 pares, o top-3 cobre 30 % deles, e a concordância por acaso é alta.
- **PRF:** a grade é nossa. A leitura da Tabela 6 do artigo do PRF não é verbatim, porque o HTML veio parcialmente ilegível.
- **Comparabilidade:** os RMSE **não** são comparáveis aos do artigo do RSRF. O Airfoil aqui é particionado por configuração, e as grades e o número de folds internos são outros.

**Decisões, ocorrências e custos:** detalhados em [DECISOES.md](https://raw.githubusercontent.com/wiki/danifilho/Mestrado_ICMC/assets/regressao-interacoes-v1/documentos/DECISOES.md) (D1–D15 e ocorrências da execução).

---

## 9. Fontes consultadas nesta documentação

- **Artefatos do estudo:** protocolo, decisões, auditorias, tabelas, figuras e código, todos publicados em `assets/regressao-interacoes-v1/`.
- **Metadados do OpenML (44959 e 43919):** usados para a proveniência, as unidades e a licença.
- **Artigos:**
  - Blum et al. (2025): arquivos e grades dos autores;
  - Basu et al. (2018): iRF;
  - Hornung e Boulesteix (2022): IF;
  - Hiabu, Mammen e Meyer (arXiv:2012.14563v3): PRF.
  - Detalhes de versão e leitura estão na página [IF, iRF, RSRF e PRF](Algoritmos-IF-iRF-RSRF-PRF).
- **Referências originais dos conjuntos:** Yeh (1998) e Brooks, Pope e Marcolini (1989), citadas conforme os metadados da UCI e do OpenML. Os textos originais não foram lidos.

## Histórico

- **17/11/2026:** protocolo, auditoria dos dados e do iRF, testes e piloto técnico. A execução principal foi suspensa por custo (D14).
- **18/11/2026:**
  - o pesquisador escolheu o escopo reduzido e a inclusão do PRF (D15);
  - foram feitos o piloto do PRF, o congelamento e a execução completa, com relatório;
  - página criada a pedido do pesquisador.
