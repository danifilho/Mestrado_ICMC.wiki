# Auditoria do iRF em regressão

Data: 17/11/2026, antes de qualquer ajuste aos cinco conjuntos reais. Fontes lidas:
- Basu, Kumbier, Brown & Yu (2018), PNAS, doi:10.1073/pnas.1711236115; arXiv 1706.08457v4, SI S2.7 e S2.8.
- Código do pacote **iRF 2.0.0** (CRAN Archive, `iRF_2.0.0.tar.gz`, sha256 `1ec1069e8e8b521a3befd1b366cc99edc8c3b4f42360d66ffce20e725ea784d2`; DESCRIPTION de 25/07/2017): `R/iRF.R`, `R/readForest.R`, `R/RIT.R`, `src/RITmain.h`, `src/RITaux.h`, `man/iRF.Rd`. Cópia extraída em `fontes/irf2_src/`.

A instalação no HPCC usa `iRF_2.0.0_compat.tar.gz` (sha256 `ede37767…c854`), com um patch de compatibilidade de uma linha em `readForest.R` (`select_()` → `dplyr::select()`; `select_()` foi removido do dplyr). O patch vem do benchmark anterior e não altera o cálculo.

O HEAD de github.com/karlkumbier/iRF é a versão 3.0.0 (siRF, commit e983ca1), com outra API, e **não foi usada**. A versão 2.0.0 é a contemporânea do artigo; isso é inferência pela data, porque o artigo não fixa a versão.

## Respostas às seis perguntas obrigatórias

| Pergunta | Resposta | Onde |
|---|---|---|
| 1. Como a implementação ajusta a floresta de regressão? | `iRF()` chama `randomForest()` (cópia própria do pacote, com o argumento `mtry.select.prob`). A regressão é detectada por `y` não ser fator (`class.irf <- is.factor(y)`). Padrões do randomForest de regressão: `ntree` 500, `mtry = max(floor(p/3), 1)`, `nodesize = 5`, bootstrap. Na iteração 1 os pesos são uniformes; da iteração 2 em diante, `mtry.select.prob` = `IncNodePurity` da iteração anterior. | `R/iRF.R`, laço `for (iter in 1:n.iter)` e passo 3 |
| 2. De qual iteração vêm as previsões? | O pacote devolve `rf.list` com as florestas das iterações 1..K e não prevê sozinho. O artigo usa a floresta da iteração K e escolhe K "por validação cruzada com 5 folds" (seção 2, parágrafo sobre B e K). **Aqui:** K ∈ {1,…,5} é o hiperparâmetro do iRF, escolhido pelo RMSE médio nos 3 folds internos, e a previsão externa vem de `rf.list[[K]]`. | artigo, seção 2; `R/iRF.R` |
| 3. Como são selecionadas as trajetórias usadas pelo extrator? | Na iteração K, para b = 1..B (padrão 30): amostra bootstrap de linhas (`sample(n, n, replace = TRUE)` na regressão), nova floresta ponderada nessa amostra (`bootstrap.forest = TRUE`), leitura de todas as folhas e dos caminhos de decisão (`readForest`). O RIT generalizado recebe uma linha por folha selecionada (o conjunto de variáveis do caminho), com peso igual ao número de observações da folha (`size.node`; `wt.pred.accuracy = FALSE`). | `R/iRF.R` (passo 2.1), `generalizedRIT`, `R/readForest.R` |
| 4. Como a resposta numérica participa dessa seleção? | Só pelo argumento `rit.param$class.cut`. Com `NULL` (padrão), **todas** as folhas entram no RIT, e a resposta não participa da seleção (só do crescimento das árvores). Com um número c, entram as folhas cuja **previsão** é > c (uma única desigualdade, só para cima). O SI S2.7 diz que, na regressão, se usam folhas cujas previsões caem numa "faixa de interesse", definida pelo domínio ou por agrupamento das respostas. | `generalizedRIT` (`select.leaf.id`); `man/iRF.Rd`; SI S2.7 |
| 5. Como são calculadas as estabilidades? | `summarizeInteract`: a estabilidade de um conjunto é a fração das B amostras bootstrap em que o RIT o devolveu. A "prevalência" (soma das prevalências do RIT ÷ B) é calculada, mas `iRF()` só devolve a estabilidade. | `summarizeInteract` |
| 6. Há suporte a grupos de colunas da mesma variável? | **Sim:** `varnames.grp` colapsa as colunas de um grupo numa "superfeature" antes do RIT (`groupFeature`, máximo por linha). As árvores continuam usando as colunas originais. Usado no Abalone para os dois indicadores do sexo. | `groupFeature`; SI S2.8 |

## Achados que afetam a interpretação

1. **O RIT não é reproduzível pela semente do R.** Em `src/RITmain.h`, a semente do Mersenne Twister vem do relógio (`chrono::high_resolution_clock::now()`), e `CreateHt` usa `random_device`.
   - **Consequência:** amostras bootstrap e florestas são reproduzíveis com `set.seed`, mas as listas de interações não. Duas extrações com a mesma semente e as mesmas florestas dão listas diferentes (registrado em `resultados/testes/test_irf_extrator.json`, item 5).
   - **No estudo:** a variação "por semente" do iRF inclui essa aleatoriedade do RIT, e a variação por subamostra também.
2. **A estabilidade satura com poucos preditores.** Com p ≤ 9 e árvores profundas (`nodesize = 5`), os caminhos de decisão contêm quase todas as variáveis, e o RIT devolve muitos conjuntos com estabilidade 1. Isso aparece nos testes sintéticos com p = 6.
   - **Consequência:** a ordem dos pares do iRF pode ser decidida por empates.
   - **Regra fixada antes dos rankings reais:** estabilidade decrescente, depois prevalência decrescente, depois ordem das variáveis.
   - **Sensibilidade:** desempates aleatórios entre pares de mesma estabilidade (ver `PROTOCOLO.md`).
3. **A faixa natural da regressão é "todas as folhas".** O procedimento nativo dos autores para regressão é `class.cut = NULL`, que dispensa definir uma faixa e não seleciona folhas pela resposta. Os conjuntos encontrados descrevem então caminhos de decisão em toda a faixa de previsões.

## Procedimento adotado: "iRF 2.0.0 + adaptação do extrator"

| Faixa | Regra (fixa, só com o y do treino em que o iRF é ajustado) | Natureza |
|---|---|---|
| `todas` (**principal**) | todas as folhas | nativa (`class.cut = NULL`) |
| `superior` | folhas com previsão > Q(2/3) de y | nativa (`class.cut = Q(2/3)`) |
| `inferior` | folhas com previsão ≤ Q(1/3) de y | **adaptação**: a desigualdade invertida não existe no pacote |

**Justificativa da regra**, escrita antes de qualquer ranking:
- os tercis são a divisão simétrica mais simples em "valores altos" e "valores baixos" da resposta;
- usam só o treino;
- não dependem de nenhum ajuste;
- deixam massa de observações igual nas duas caudas.

Os conjuntos de cada faixa valem só para as folhas daquela região de previsão e são saídas separadas. Nenhuma faixa foi escolhida por concordância.

**Adaptações de implementação** (`src/metodos.R`, `extrair_irf`):
- **Mesmas florestas nas três faixas.** O laço bootstrap de `iRF()` é reproduzido fora do pacote para que as três faixas usem as **mesmas** florestas bootstrap. Isso evita refazer 30 florestas por faixa e torna as faixas comparáveis.
- **Equivalência com a chamada nativa.** Como o RIT não consome o gerador do R, as amostras bootstrap e as florestas são as mesmas da chamada nativa `iRF(..., interactions.return = K)` com a mesma semente (teste 1b).
- **Funções do próprio pacote.** A leitura das folhas e o RIT usam as funções do pacote (`readForest`, `RIT`, `subsetReadForest`, `groupFeature`, `summarizeInteract`).

## Verificações em exemplos pequenos conhecidos (não são resultados do benchmark)

Fonte: `tests/test_irf_extrator.R`, executado no HPCC (job 21272034, 33 s); saída em `resultados/testes/`.

| Teste | Verifica | Resultado |
|---|---|---|
| 1a | `rf.list[[k]]` do ajuste igual ao da chamada nativa (previsões `identical`) | OK |
| 1b | estado final do gerador do R igual ao da chamada nativa com B bootstraps (mesmas amostras e florestas) | OK |
| 2 | entrada do RIT (matriz de caminhos e pesos) `identical` à do `generalizedRIT` nativo, nas faixas `todas` e `superior` | OK |
| 2c | `inferior` é exatamente o complemento de `class.cut = Q(1/3)` | OK |
| 3a–3c | y = 3·1{x1 > .5, x2 > .5} − 3·1{x3 < .5, x4 < .5}: a faixa superior recupera (x1, x2), a inferior recupera (x3, x4), e (x3, x4) é menos estável na superior | OK (com muitos conjuntos de estabilidade 1: achado 2) |
| 4a–4b | colunas agrupadas: rótulos por variável e nenhum conjunto repete a variável | OK |
| 5 | (registro) mesma semente e mesmas florestas dão listas idênticas? | **não** (achado 1) |
| 6 | previsão vetorizada do RSRF `identical` ao `predict()` do pacote | OK |

## O que o iRF entrega nesta comparação

1. **Lista principal:** os pares (conjuntos de tamanho 2) retornados diretamente na faixa `todas`, ordenados pela regra acima. Pares não retornados não completam a lista.
2. **Saídas separadas:**
   - as mesmas listas nas faixas `superior` e `inferior`;
   - os conjuntos de ordem > 2 de cada faixa;
   - uma projeção secundária desses conjuntos em pares (escore = máxima estabilidade entre os conjuntos que contêm o par).
3. **Estabilidade interna:** a estabilidade nos bootstraps do próprio iRF, reportada separadamente da estabilidade externa entre subamostras.
