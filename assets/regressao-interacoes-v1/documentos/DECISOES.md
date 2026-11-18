# Decisões — comparacao_regressao_interacoes_v1

Cada decisão traz data, motivo e o que muda. As marcadas **[antes]** foram tomadas antes de qualquer ajuste aos dados reais; as **[piloto]** usam só tempo e memória do piloto técnico; as **[depois]** foram tomadas após resultados substantivos e não alteram rankings nem seleções.

**Reprodução × adaptação.**
- **Reproduz os autores:**
  - os conjuntos e as codificações dos autores do RSRF;
  - as grades e os parâmetros fixos da tabela 17 de Blum et al. (RF, IF, RSRF-NF);
  - os padrões do iRF 2.0.0;
  - a EIM com os padrões do diversityForest.
- **São adaptações deste experimento:**
  - as partições por grupo;
  - os 3 folds internos;
  - as faixas do extrator do iRF e o reaproveitamento das florestas bootstrap;
  - os controles;
  - as regras de pares, empates e agregação.

| # | Data | Tipo | Decisão | Motivo | Impacto |
|---|---|---|---|---|---|
| D1 | 17/11 | antes | Usar os arquivos de `data_examples_nestedcv/datasets` (rsrf-code-paper 55cba65) | código da versão atual do artigo; conferidos valor a valor com OpenML | mesmos dados do artigo |
| D2 | 17/11 | antes | Torgo fora do ar (502): conferência de Robot e California pelos espelhos do OpenML (189 e 44977) | fonte citada indisponível | nenhum, porque os arquivos dos autores são idênticos aos espelhos |
| D3 | 17/11 | antes | California: resposta = valor ÷ 10⁵ (arquivo dos autores), não ÷ 10⁴ (texto do artigo) | preservar a versão usada | RMSE em centenas de milhares de US$ |
| D4 | 17/11 | antes | Partição por grupo: Concrete por X idêntico (996 grupos); **Airfoil por configuração experimental** (106 grupos) | instrução de manter duplicatas e grupos conhecidos juntos; cada configuração do Airfoil é uma varredura de frequências do mesmo ensaio | o RMSE do Airfoil passa a estimar o erro em configurações novas e não é comparável ao da figura 6 do artigo; as partições dos autores ficam só como registro |
| D5 | 17/11 | antes | California: partição aleatória por linha; a sensibilidade espacial fica planejada e **não executada** | orçamento (ver D12) | o desempenho vale para interpolação espacial, não para extrapolação geográfica |
| D6 | 17/11 | antes | Uma variante por método (com reposição): RF, IF, RSRF-NF com largura 30 | variante principal do artigo; orçamento | sem as variantes sem reposição nem o RSRF-AF |
| D7 | 17/11 | antes | 3 folds internos (os autores usaram 5) | especificação do estudo; custo | seleção um pouco mais ruidosa |
| D8 | 17/11 | antes | iRF: K ∈ 1..5 como hiperparâmetro (RMSE interno); previsão de `rf.list[[K]]` | o artigo escolhe K por validação cruzada | — |
| D9 | 17/11 | antes | Extração do iRF por faixa: `todas` (principal, nativa), `superior` (nativa, `class.cut = Q(2/3)`), `inferior` (adaptação, ≤ Q(1/3)), com as mesmas florestas bootstrap | o SI S2.7 prevê "faixa de interesse"; os tercis são a regra simétrica mais simples, só com o treino; a faixa não é escolhida pelos resultados | a lista principal não depende de faixa; as faixas são saídas separadas |
| D10 | 17/11 | antes | EIM do IF numa chamada separada, com 20.000 árvores (padrão do pacote) e o `npairs` selecionado | a EIM do pacote é calculada nessa floresta; a de previsão segue os autores do RSRF (500 árvores) | a EIM **não** vem da floresta da previsão |
| D11 | 17/11 | antes (após testes sintéticos) | Desempate do iRF pela prevalência (`summarizeInteract`), depois pela ordem das variáveis | nos testes sintéticos com p = 6, muitos conjuntos têm estabilidade 1 | ordem definida antes dos rankings reais; a sensibilidade usa desempate aleatório |
| D12 | 17/11 | antes | Teto de 40 CPU-h alocadas, o mesmo do estudo anterior autorizado | não ampliar limites autorizados | reduções comuns se a projeção exceder (ver abaixo) |
| D13 | 17/11 | antes | RIT do iRF 2.0.0 semeado pelo relógio: não corrigido | não alterar o método dos autores | a variação do iRF por semente inclui o RIT; as listas não são reproduzíveis pela semente |

## Ocorrências

- **17/11, piloto:** as tarefas `concrete__irf__interno` e `airfoil__irf__interno` falharam (`subscript out of bounds`). O executor ajustava o iRF com `n.iter = K` da primeira configuração (K = 1) e tentava prever K = 2..5. Corrigido para `n.iter = 5` nessa etapa e reexecutado (job 21272452). As falhas ficam em `resultados/logs/falhas.tsv`.
- **17/11, piloto:** a correção anterior deixou `t_aj` dentro de um comentário (`object 't_aj' not found`), e as cinco tarefas `*__irf__interno` falharam. Corrigido.
- **17/11, piloto:** `abalone__rsrf__interno` falhou com `Unkown response type`. O simpleRSRF exige resposta `double`, e `rings` é lido como inteiro. Agora o executor converte y com `as.numeric`, sem alterar valores. Reexecutado no job 21274667, com as cinco tarefas do iRF.
- **17/11, piloto:** `california__if__interno` foi cancelado manualmente. Com `npairs` 700, a projeção é de ~9 h, acima do limite de 4 h por tarefa. O tempo de `npairs` 1 (~71 s) veio do horário do arquivo de previsão.

## D14 (17/11, piloto): execução principal NÃO iniciada; decisão de orçamento pendente

- **Projeção do desenho especificado:** ~9.600 CPU-h (`auditoria/CUSTO_PILOTO.md`). A variante mais enxuta que mantém os cinco conjuntos na previsão e nas listas, e a estabilidade em três (V3), projeta ~58 CPU-h.
- **Saldo:** ~32 CPU-h dentro do teto de 40.
- **Por que parou:** a especificação proíbe ampliar limites autorizados e iniciar execuções acima do orçamento. Caber em 32 CPU-h exigiria cortes que mudam o estudo (V6: RSRF só em dois conjuntos, B = 10 no iRF, EIM com 2.000 árvores, 5×1 partições) e ainda ficaria sem margem.
- **O que precisa ser decidido:** cabe ao pesquisador escolher entre ampliar o teto ou aceitar o escopo reduzido. Nada foi congelado nem executado além do piloto.

## D15 (18/11, piloto): escopo reduzido escolhido pelo pesquisador; PRF incluído

O pesquisador escolheu, em 18/11, o escopo que cabe no saldo de ~32 CPU-h. Todas as reduções são comuns aos métodos e foram decididas só pelos tempos do piloto. Nenhuma previsão nem lista dos dados reais foi consultada.

| Item | Especificação | Esta execução | Motivo |
|---|---|---|---|
| Conjuntos | os cinco | **Concrete e Airfoil** (os dois de menor n) | custo; regra fixa, não escolhida pelo desempenho de nenhum método |
| Métodos (Parte I) | RF, IF, iRF, RSRF, média | **+ PRF** (Random Planted Forest) | pedido do pesquisador |
| Grades | as dos autores (1..p; npairs 1..250) | RF e RSRF: mtry ∈ {1, ⌈p/2⌉, p}; IF: npairs ∈ {1, 10, 50}; iRF: K ∈ 1..5; PRF: max_interaction ∈ {1, 2, p} × splits ∈ {30, 100} | custo; extremos e ponto médio das grades dos autores |
| Árvores na seleção interna | integrais | **1/5** em todos (RF, IF e iRF 100; RSRF 20; PRF 10); ajuste externo integral | custo; a seleção pode escolher configurações diferentes das que escolheria com floresta integral |
| EIM do IF | 20.000 árvores (padrão) | **2.000** | custo; a EIM com menos árvores tende a variar mais entre sementes (visto no benchmark) |
| Partições | 5 × 2, 3 internos | inalteradas | — |
| Estabilidade | 3 sementes + 20 subamostras | inalterada, nos dois conjuntos | — |

**O que fica fora e não deve ser inferido:**
- Abalone, Robot e California, e com eles o caso multicoluna (sexo do Abalone) e o caso espacial (California).
- As conclusões valem para dois conjuntos pequenos (n ≈ 1.000–1.500).
- No Airfoil há só 10 pares de variáveis. O top-3 cobre 30 % deles, então a concordância por acaso é alta (ver referência aleatória).

**PRF.**
- **Versão:** randomPlantedForest 0.2.1.9000, commit 6d6375d, a mesma usada no benchmark; é a versão da época do arXiv v3.
- **Configuração:** perda L2, sem purificação.
- **Fontes da grade** (Hiabu, Mammen & Meyer, arXiv:2012.14563v3):
  - os cinco parâmetros (§2.2);
  - as variantes com max_interaction 1, 2 e sem restrição (Tabelas 3–4);
  - ntrees = 50 (apêndice A.6);
  - a faixa de splits da Tabela 6. A leitura dessa tabela não é verbatim, porque o HTML veio parcialmente ilegível.
- **Parâmetros fixos:** split_try e t_try usam os padrões do pacote.
- **O que é nosso:** a grade de 6 configurações. Ela tem mais configurações que a dos outros métodos (3, e 5 iterações no iRF); o esforço fica registrado.
- **Papel no estudo:** o PRF só entra na Parte I. A decomposição em componentes não é usada como detector, porque a especificação não pede.
- **Piloto próprio:** job 21304305, só tempos.

**Custo projetado** (com margem de 15 %; `auditoria/CUSTO_PILOTO.md`): previsão sem o PRF ~14 CPU-h; pares e estabilidade ~4 CPU-h; PRF a confirmar pelo piloto.

## Ocorrências da execução principal

- **18/11, etapa interna** (job 21304401): 360 de 360 tarefas concluídas, sem falhas. A mais longa levou 5 min 43 s.
- **18/11, seleção [depois; não altera nada]:** o IF escolheu `npairs` = 50 em 15 das 20 partições, e o PRF escolheu `splits` = 100 em todas as 20. Os dois valores são o **limite superior** das grades compactas, e o RF ficou com `mtry` = p em 12 das 20. Não se sabe se valores maiores errariam menos; as grades não foram ampliadas depois de ver o resultado. Por causa do `npairs` mais alto, a EIM custou mais do que a projeção (que supunha `npairs` 10). Fonte: `resultados/tabelas/selecao_interna.csv`.
- **18/11, etapa externa** (job 21305329): 120 de 120 tarefas, a mais longa com 15 min.
- **18/11, estabilidade** (job 21305734): 132 de 132 tarefas, a mais longa com 11,5 min.
- **Gasto total** (`sacct`, CPUTimeRAW): piloto técnico 8,1 + piloto do PRF 0,03 + interna 6,5 + externa 8,4 + estabilidade 7,8 = **30,9 CPU-h** de 40. Nenhuma tarefa falhou na execução principal.
- **18/11, figuras [depois; só apresentação]:** depois do congelamento, `scripts/07_figuras.py` foi alterado só no layout. Na figura 1, as caixas ficaram mais largas, porque as setas cobriam texto. Na figura 7, as faixas de quintis passaram para a ordem numérica, com rótulos curtos. Nenhum número, tabela ou regra mudou. Por isso o hash desse script difere do de `configs/congelamento.json`.
- **18/11, publicação:** a página da Wiki foi publicada a pedido do pesquisador (`Regressao-Concrete-Airfoil-IF-iRF-RSRF-PRF`), com cópias do código, das tabelas e das figuras em `assets/regressao-interacoes-v1/`. Nas cópias publicadas, o caminho pessoal do HPCC foi trocado por `$SCRATCH`. Nada foi commitado no repositório principal.
