# Protocolo — comparacao_regressao_interacoes_v1

Estudo exploratório em duas partes, sobre conjuntos reais do artigo do RSRF:
1. **Previsão:** qual é o desempenho preditivo de iRF, IF, RF, RSRF e PRF, e quão precisas são as diferenças estimadas?
2. **Interações:** mesmo quando o desempenho preditivo é próximo, IF e iRF apontam combinações semelhantes?

Redigido em 17/11/2026, depois da auditoria dos dados e do iRF e antes de qualquer ajuste aos dados reais. **Revisado em 18/11/2026 (D15)**, só com base nos tempos do piloto:
- só **Concrete e Airfoil**, os dois de menor n; Abalone, Robot e California ficam fora desta execução;
- **PRF** incluído na Parte I;
- grades compactas;
- seleção interna com 1/5 das árvores;
- EIM com 2.000 árvores.

As regras abaixo valem só para esses dois conjuntos; as menções ao Abalone e ao California ficam como regra geral, sem uso nesta execução.
- O piloto técnico só mede tempo e memória.
- **Congelamento:** `configs/congelamento.json`, com os hashes de dados, partições, configuração e código, feito antes da execução principal.
- Alterações posteriores ficam em `DECISOES.md`, com motivo e impacto.

**Não há gabarito.** Nesses conjuntos não existe lista de interações verdadeiras; as categorias bibliográficas de *Drosophila* e a Tabela S1 do iRF não se aplicam. Nenhuma relação é declarada física ou causalmente verdadeira por aparecer num ranking ou mapa.

## 1. Dados e partições

Ver `MANIFESTO_DADOS.md`.
- **Dados:** os arquivos dos autores do RSRF, conferidos valor a valor com as fontes originais.
- **Pré-processamento:** nenhum aprendido. Resposta numérica nas unidades do arquivo.
- **Folds externos:** 5 × 2 repetições, por grupo:
  - Concrete: duplicatas de X juntas;
  - Airfoil: configurações experimentais juntas;
  - demais conjuntos: linhas.
- **Folds internos:** 3, por grupo, dentro de cada treino externo.
- **Subamostras de estabilidade:** 20 de 80 % dos grupos do treino externo designado (repetição 1, fold 1, fixado antes dos ajustes), sem reposição, compartilhadas entre os métodos.

**O teste externo nunca é usado** para escolher parâmetros, faixas do extrator, cortes de ranking ou exemplos.

## 2. Métodos e grades (Parte I)

| Método | Implementação | Fixo | Ajustado nos 3 folds internos (RMSE médio) | Fonte das escolhas |
|---|---|---|---|---|
| Média do treino | — | — | — | referência constante |
| RF | ranger 0.18.0 | 500 árvores, `min.node.size` 5, bootstrap | `mtry` ∈ 1..p | Blum et al., tabela 17; `ncv_ranger.R` |
| IF | diversityForest 0.6.0, `interactionfor` | 500 árvores, `min.node.size` 5, bootstrap, `importance = "none"` | `npairs` ∈ {1, 10, 25, 50, …, 250}; California: também 300..700 | Blum et al., tabela 17; `ncv_intf.R` |
| RSRF | simpleRSRF 0.1.6 (versão do artigo), RSRF-NF | 100 árvores, largura 30, profundidade 2, nó mínimo 5, bootstrap, CART-CART incluído | `mtry_cart_cart` = `mtry_rsrf_step` ∈ 1..p | Blum et al., tabela 17; `ncv_rsrfnf.R` |
| iRF | iRF 2.0.0 | randomForest de regressão: 500 árvores, `mtry = floor(p/3)`, `nodesize` 5 | iteração K ∈ 1..5 (um ajuste dá as 5) | Basu et al., seção 2 (K por validação cruzada) |
| PRF | randomPlantedForest 0.2.1.9000 (6d6375d), `rpf` | perda L2, `ntrees` 50, `split_try` 10, `t_try` 0,4, sem purificação | `max_interaction` ∈ {1, 2, p} × `splits` ∈ {30, 100} | Hiabu, Mammen & Meyer, arXiv:2012.14563v3, §2.2, Tabelas 3–4 e 6, apêndice A.6; grade compacta nossa |

**Grades desta execução (D15):** RF e RSRF `mtry` ∈ {1, ⌈p/2⌉, p}; IF `npairs` ∈ {1, 10, 50}. Na seleção interna, **todos** os métodos usam 1/5 das árvores do ajuste final (RF, IF e iRF 100; RSRF 20; PRF 10); o ajuste no treino externo usa o número integral. A tabela acima mostra as grades originais dos autores, como referência.

- **p** é o número de colunas da matriz (9 no Abalone, como nos autores).
- **Empate na seleção:** vale a primeira configuração da grade.
- **Esforço registrado:** o número de configurações (nesta execução: RF 3, IF 3, RSRF 3, iRF 5, PRF 6) e o tempo de cada método. A igualdade de árvores não iguala o esforço.
- **Adaptações em relação aos autores do RSRF:**
  - 3 folds internos em vez de 5;
  - partições por grupo, para manter duplicatas e configurações juntas;
  - **um só** RSRF (RSRF-NF com reposição) e uma só variante de RF e IF (com reposição).

**Métricas externas:**
- RMSE (principal), MAE e R² (com a média do fold de teste), por partição;
- tempo de ajuste final, de previsão e de extração, separados;
- tempo total da seleção interna.

Todas as métricas ficam nas unidades de cada conjunto, e os RMSE de conjuntos diferentes não são comparados entre si.

**Incerteza:**
- **Diferença pareada:** para cada par de métodos, a diferença de RMSE nas mesmas 10 partições.
- **Intervalo:** a média tem intervalo de 95 % pelo t reamostrado corrigido (Nadeau & Bengio 2003): variância × (1/10 + n_teste/n_treino), com 9 graus de liberdade. Os folds compartilham dados, então não se usa o t simples.
- **Dispersão:** mínimo e máximo entre partições.
- **Descritivo:** a diferença de erro quadrático por observação em cada repetição.
- **Sem limite de equivalência prospectivo.** Um intervalo que inclui zero é lido como "não foi demonstrada diferença nesta avaliação".

## 3. Listas de pares (Parte II)

Todas as listas usam os hiperparâmetros selecionados dentro de cada treino externo e são calculadas nas 10 partições externas, além do desenho de estabilidade (seção 4).

| Lista | Definição |
|---|---|
| IF quant. / IF qual. | EIM quantitativa e qualitativa, de uma chamada **separada** de `interactionfor` com `importance = "both"` e o `npairs` selecionado. A floresta da EIM segue os padrões do pacote, exceto o número de árvores: **2.000** nesta execução (D15), e não 20.000. Com n ≤ 1000, as árvores são completas; com n > 1000, a profundidade é 10, 7 ou 5. Essa floresta é **distinta** da usada na previsão. |
| iRF (todas) — **principal** | pares retornados diretamente na iteração K selecionada; folhas de toda a faixa (`class.cut = NULL`); B = 30; RIT com profundidade 5, 100 árvores e 2 filhos (padrões do pacote) |
| iRF (superior), iRF (inferior) | mesmas florestas bootstrap; folhas com previsão > Q(2/3), ou ≤ Q(1/3), do y do treino. Saídas separadas; a inferior é adaptação do extrator. Ver `AUDITORIA_IRF_REGRESSAO.md`. |
| iRF (projeção) | secundária: conjuntos de ordem > 2 projetados nos seus pares, com escore = máxima estabilidade |
| Controle: importância | importância por permutação do RF (`mtry` selecionado), em observações de validação internas ao treino externo. Nos folds internos (3 ajustes), aumento do MSE, 5 permutações, colunas da mesma variável permutadas juntas. Pares ordenados pela soma dos postos individuais. **Não é um modelo aditivo:** o RF pode explorar interações internamente. |
| Controle: correlação | \|Spearman\| entre preditores no treino, sem a resposta. Multicoluna (sexo): máximo entre as colunas, o que pode favorecer a variável representada por duas colunas. |

**Regras comuns:**
- **Pares de variáveis originais.** No Abalone, os pares entre `male_col` e `female_col` são descartados.
- **Agregação no IF (Abalone):** máximo entre as colunas do sexo (principal) ou média (sensibilidade). O máximo dá ao sexo duas chances.
- **Listas curtas:** a métrica de top-k fica indisponível e a lista é reportada à parte. Pares não retornados não completam listas.
- **RSRF e PRF:** não entram como detectores. O RSRF não tem extrator de pares; a decomposição do PRF não foi pedida como detector. O papel dos dois é preditivo.

**Ordenação e empates:**
- escore decrescente, depois a ordem das variáveis;
- no iRF, estabilidade, depois prevalência (saída de `summarizeInteract`), depois a ordem das variáveis;
- no controle de importância, soma dos postos, depois o menor posto mínimo.

Os empates na fronteira do top-k ficam registrados. A sensibilidade a eles usa 2.000 desempates aleatórios entre os pares de mesmo escore principal.

## 4. Cortes, concordância e estabilidade

- **Cortes:** top-3 (principal) e top-5 (sensibilidade). A curva para k = 1..N é só descritiva. N = 10 pares no Airfoil e 28 no Concrete. No Airfoil, o top-3 cobre 30 % dos pares, então a concordância por acaso é alta.
- **Por partição externa:** sobreposição e Jaccard entre listas (IF quant. × iRF, IF qual. × iRF, IF quant. × IF qual., cada detector × controles, faixas do iRF entre si) e frequência de seleção de cada par nas 10 partições.
- **Estabilidade com hiperparâmetros congelados** da partição designada:
  - 3 sementes nos mesmos dados (2026, 2027, 2028);
  - 20 subamostras com a semente 2026;
  - medida: Jaccard médio par a par dentro de cada método;
  - comparação: concordância entre métodos na mesma subamostra.

  Isso mede a estabilidade com parâmetros fixos, não a de todo o processo de seleção.
- **Variação do iRF por semente:** inclui a aleatoriedade do RIT, semeado pelo relógio.
- **Estabilidade interna do iRF** (escores nos bootstraps): reportada à parte.
- **Referência aleatória:** Jaccard e sobreposição esperados entre dois subconjuntos aleatórios de mesmo tamanho (hipergeométrica exata). Contextualiza a concordância combinatória e não valida interações.

## 5. Figuras e exemplos

1. Desenho do estudo.
2. Previsão por conjunto, com diferenças pareadas contra o RF.
3. Matriz de pares × métodos.
4. Estabilidade dentro do método × concordância entre métodos.
5. Comparação com os controles.
6. Síntese por conjunto.
7. Exemplos.

Paleta verde fixa, com símbolos, hachuras e rótulos.

**Exemplos por regra fixa** (top-3, partições externas):
- **"Compartilhado e estável":** o par com maior mín(freq IF quant., freq iRF), com mínimo ≥ 0,5 e presente em ≥ 50 % das subamostras nos dois métodos.
- **"Priorizado de forma diferente":** o maior \|freq IF quant. − freq iRF\|, com valor ≥ 0,5.
- **Mapa:** fica no primeiro conjunto, na ordem fixa, que tenha os dois exemplos. Mostra médias **observadas** de y por célula de quintis, com o tamanho de cada célula; não mostra previsões e não é evidência causal.

## 6. Orçamento e execução

Teto: **40 CPU-h alocadas** no HPCC, o mesmo do estudo anterior autorizado, sem ampliação. No início desta execução restavam ~32 (D15). As tarefas rodam em arrays de 1 CPU, com até 180 simultâneas. Cada tarefa usa 1 CPU, até 16 GB e até 4 h.
- **Piloto técnico:** partição (1, 1), fold interno 1, extremos das grades, árvores e bootstraps reduzidos, com extrapolação linear (`scripts/estimar_custo.py`).
- **Reduções:** se necessárias, são comuns aos métodos, documentadas e decididas só pelos tempos.
- **Retomada:** os resultados ficam salvos por tarefa, e as falhas e os logs são preservados.

Etapas: `interno` → `04_selecionar.py` → `externo` → `estabilidade` → `05`, `06` e `07`.
