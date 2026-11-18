# Relatório — comparacao_regressao_interacoes_v1

Executado em 18/11/2026 no HPCC da MSU (jobs 21304305, 21304401, 21305329 e 21305734). Os dados, as partições e o protocolo estão congelados em `configs/congelamento.json`. Não houve commits, nada foi publicado e a Wiki não foi alterada.

**Duas perguntas, respondidas separadamente:**
1. **Previsão:** como RF, IF, iRF, RSRF e PRF preveem, e com que precisão se estimam as diferenças?
2. **Pares:** IF e iRF apontam as mesmas combinações de variáveis?

Prever bem **não** é tratado como prova de que as interações apontadas estão corretas. Não há gabarito de interações nesses conjuntos.

## 0. O que foi e o que não foi executado

| Item | Situação |
|---|---|
| Concrete e Airfoil, cinco métodos + média, 5 × 2 partições por grupo | **executado** (120/120 previsões externas) |
| Listas de pares de IF e iRF, controles, 10 partições, 3 sementes, 20 subamostras | **executado** (132/132 tarefas de estabilidade) |
| Abalone, Robot e California | **não executado**: não cabia no teto de 40 CPU-h (D14, D15) |
| Grades completas dos autores, EIM com 20.000 árvores | **não executado**: substituídos por grades compactas, 1/5 das árvores na seleção e EIM com 2.000 árvores (D15) |
| Sensibilidade espacial (California) | não executada (D5) |
| PRF como detector de pares | fora do escopo; o PRF só entra na previsão |

**Custo:** 30,9 CPU-h alocadas de 40, somando piloto e execução (`DECISOES.md`, ocorrências). Nenhuma tarefa da execução principal falhou.

**Limitações de implementação que afetam a leitura:**
- **iRF:** usa os padrões do pacote, e só a iteração K é ajustada. Com `mtry = floor(p/3)` = 2 no Concrete e **1 no Airfoil**, cada corte escolhe a variável entre poucas sorteadas. O RF, por outro lado, ajustou `mtry` e escolheu 4–8 e 3–5 (`selecao_interna.csv`). A diferença preditiva do iRF mede essa configuração, não "o método iRF" em geral.
- **Limite superior das grades:** IF (`npairs` 50 em 15/20 partições), PRF (`splits` 100 em 20/20) e RF (`mtry` = p em 12/20) escolheram o maior valor da grade compacta. Valores maiores poderiam errar menos.
- **iRF com poucas variáveis:** com p = 5 e p = 8, vários pares atingem estabilidade 1, e o top-3 depende do desempate pela prevalência (AUDITORIA, D11).

## 1. Parte I — previsão

### 1.1 Erro por método

Fonte: `resultados/tabelas/previsao_resumo.csv`. RMSE médio nas 10 partições externas, com mínimo–máximo; Concrete em MPa e Airfoil em dB.

| Método | Concrete RMSE | Concrete R² | Airfoil RMSE | Airfoil R² | Configurações | Ajuste final (s, média) |
|---|---|---:|---|---:|---:|---|
| Média do treino | 16,68 (15,32–18,48) | 0,00 | 6,93 (6,38–7,72) | −0,04 | 1 | 0 |
| RF | 4,97 (4,34–5,67) | 0,908 | 2,82 (2,12–3,55) | 0,828 | 3 | 1,4 / 1,3 |
| IF | 4,94 (4,39–5,43) | 0,910 | 2,69 (2,14–3,28) | 0,844 | 3 | 110 / 143 |
| RSRF | 5,15 (4,48–5,60) | 0,902 | 2,76 (2,11–3,35) | 0,835 | 3 | 710 / 745 |
| iRF | 5,23 (4,62–5,83) | 0,899 | 3,85 (2,71–4,79) | 0,679 | 5 (K) | 4,7 / 4,6 |
| PRF | **4,32** (3,64–5,04) | 0,931 | 2,64 (2,03–3,06) | 0,850 | 6 | 16 / 13 |

**Esforço:** a seleção interna somou de 34 s (RF, Airfoil) a 9.562 s (RSRF, Airfoil) por partição; ver a coluna `segundos_selecao_interna` da mesma tabela. O IF pagou ainda ~8–9 min por partição pela EIM. Ter o mesmo número de árvores **não** iguala o esforço.

### 1.2 Diferenças pareadas

Fonte: `previsao_diferencas_pareadas.csv` e `figuras/fig2_previsao`. RMSE(a) − RMSE(b) nas mesmas partições, com IC 95 % pelo t reamostrado corrigido.

| Conjunto | Comparação | Diferença | IC 95 % | Partições com a < b | Leitura |
|---|---|---:|---|---:|---|
| Concrete | PRF − RF | −0,65 | [−0,97; −0,32] | 10/10 | PRF com menor erro |
| Concrete | IF − RF | −0,03 | [−0,25; +0,20] | 6/10 | não foi demonstrada diferença |
| Concrete | RSRF − RF | +0,18 | [−0,04; +0,40] | 1/10 | não foi demonstrada diferença |
| Concrete | iRF − RF | +0,26 | [+0,06; +0,46] | 0/10 | iRF com maior erro |
| Concrete | IF − RSRF | −0,21 | [−0,36; −0,06] | 10/10 | IF com menor erro |
| Airfoil | iRF − RF | +1,03 | [+0,53; +1,53] | 0/10 | iRF com maior erro |
| Airfoil | PRF − RF | −0,17 | [−0,43; +0,09] | 8/10 | não foi demonstrada diferença |
| Airfoil | IF − RF | −0,13 | [−0,35; +0,10] | 8/10 | não foi demonstrada diferença |
| Airfoil | RSRF − RF | −0,06 | [−0,24; +0,13] | 7/10 | não foi demonstrada diferença |
| Airfoil | PRF − IF | −0,05 | [−0,24; +0,15] | 5/10 | não foi demonstrada diferença |

As demais combinações estão na tabela de origem. "Não foi demonstrada diferença" **não** significa que os métodos sejam equivalentes. Não houve limite de equivalência prospectivo, e os intervalos de ±0,2–0,4 unidade comportam diferenças práticas.

**Previsões por observação:** em `previsoes_externas.csv.gz`.

## 2. Parte II — pares

**N de pares:** Concrete 28, Airfoil 10. As listas do IF e dos controles ordenam todos os pares. O iRF retorna diretamente 7–18 pares por partição no Concrete e 6 no Airfoil (`disponibilidade_listas.csv`). Nenhuma lista foi completada, e nenhuma ficou indisponível para k = 3 ou 5.

### 2.1 Concordância nas 10 partições externas (top-3)

Fonte: `concordancia_resumo.csv`; a curva por k está em `curva_jaccard_k.csv`.

| Conjunto | Comparação | Jaccard médio (mín–máx) | Com desempate aleatório | Esperado ao acaso |
|---|---|---|---:|---:|
| Concrete | IF quant. × iRF | 0,13 (0–0,5) | 0,20 | 0,067 |
| Concrete | IF qual. × iRF | 0,00 (0–0) | 0,00 | 0,067 |
| Concrete | IF quant. × IF qual. | 0,00 (0–0) | — | 0,067 |
| Concrete | iRF × controle de importância | 0,41 (0,2–0,5) | 0,36 | 0,067 |
| Concrete | IF quant. × controle de importância | 0,10 (0–0,2) | 0,17 | 0,067 |
| Concrete | qualquer detector × controle de correlação | 0,00–0,02 | — | 0,067 |
| Airfoil | IF quant. × iRF | 0,29 (0,2–0,5) | 0,15 | 0,20 |
| Airfoil | IF qual. × iRF | 0,50 (0,5–0,5) | 0,35 | 0,20 |
| Airfoil | IF qual. × controle de importância | 0,65 (0,5–1) | 0,58 | 0,20 |
| Airfoil | iRF × controle de importância | 0,29 (0,2–0,5) | 0,23 | 0,20 |

**Pares mais frequentes no top-3** (fonte: `frequencia_selecao_pares.csv`; `figuras/fig3_matriz_pares_top3`):

**Concrete:**
- **iRF:** cement × age (1,0), cement × blast_furnace_slag (1,0), blast_furnace_slag × age (0,8);
- **IF quant.:** superplasticizer × age (1,0), cement × water (0,9), cement × superplasticizer (0,7);
- **IF qual.:** superplasticizer × fine_aggregate (1,0), coarse_aggregate × fine_aggregate (1,0), blast_furnace_slag × fine_aggregate (0,7);
- **controle de importância:** cement × age, water × age, blast_furnace_slag × age;
- **controle de correlação:** water × superplasticizer, fly_ash × superplasticizer, cement × fly_ash.

**Airfoil:**
- **iRF:** frequency × length, frequency × angle, angle × length (todos 1,0);
- **IF quant.:** frequency × length (1,0), frequency × thickness (0,8);
- **IF qual.:** frequency × length, frequency × angle, frequency × thickness (todos 1,0).

### 2.2 Estabilidade dentro do método e concordância entre métodos

Estabilidade com os hiperparâmetros congelados da partição r1f1. Fonte: `estabilidade_vs_concordancia.csv` e `figuras/fig4_estabilidade_concordancia_top3`. Os valores são Jaccard médio no top-3.

| Conjunto | Lista | Entre 20 subamostras | Entre 3 sementes |
|---|---|---:|---:|
| Concrete | IF quant. | 0,56 | 0,67 |
| Concrete | IF qual. | 0,63 | 1,00 |
| Concrete | iRF (todas) | 0,80 | 1,00 |
| Concrete | controle de importância | 0,80 | 1,00 |
| Airfoil | IF quant. | 0,77 | 1,00 |
| Airfoil | IF qual. | 0,75 | 1,00 |
| Airfoil | iRF (todas) | 1,00 | 1,00 |

**Entre métodos, na mesma subamostra:**
- Concrete: IF quant. × iRF 0,16 e IF qual. × iRF 0,00;
- Airfoil: IF quant. × iRF 0,22 e IF qual. × iRF 0,46.

**Estabilidade interna do iRF** (fonte: `irf_estabilidade_interna.csv`, partições externas). Nos bootstraps, 3,8 pares em média no Concrete e 3,1 no Airfoil atingem estabilidade 1. Portanto, o top-3 do iRF muitas vezes **não é decidido pela estabilidade**: decide o desempate pela prevalência. No Concrete, 7 das 10 partições têm empate na fronteira do top-3.

## 3. Interpretação por conjunto (seção 8 da especificação)

### Concrete

1. **Diferenças preditivas:**
   - O PRF teve menor erro que todos os outros, com diferença clara em todas as partições.
   - O iRF, na configuração padrão do pacote, teve erro maior que RF e IF.
   - RF, IF e RSRF ficaram próximos, com intervalos que incluem zero, exceto IF < RSRF.
2. **IF e iRF priorizam os mesmos pares?** Pouco.
   - IF quant. × iRF: Jaccard 0,13, um pouco acima do acaso (0,067). Com desempate aleatório sobe para 0,20.
   - IF qual. × iRF: 0, nenhuma partição em comum.
   - IF quant. × IF qual.: também 0, ou seja, as duas medidas do próprio IF divergem.
3. **Discordância × variação interna:** sim, a discordância é maior. Dentro do método, o Jaccard entre subamostras vai de 0,56 a 0,80; entre métodos, na mesma subamostra, de 0 a 0,16.
4. **Proximidade com os controles:**
   - O iRF se aproxima do controle de importância individual (0,41; 0,67 no top-5): os pares dele combinam as variáveis mais importantes sozinhas (cement, age, slag).
   - O IF quant. fica mais longe desse controle (0,10).
   - Nenhum detector se aproxima do controle de correlação (≤ 0,02).
5. **Dependência da faixa do iRF:** pequena.
   - A faixa superior quase coincide com "todas" (0,95).
   - A inferior coincide menos (0,75); em cerca de metade das partições, cement × water entra no lugar de cement × blast_furnace_slag ou blast_furnace_slag × age.
   - IF quant. × iRF passa de 0,13 (todas) para 0,20 (inferior) e 0,10 (superior).
   - **A conclusão "IF e iRF concordam pouco" não depende da faixa.**
6. **Efeito do corte e do desempate:**
   - No top-5, IF quant. × iRF sobe para 0,36 (acaso 0,11), e iRF × importância para 0,67.
   - Com desempate aleatório, o top-3 vai de 0,13 a 0,20.
   - A ordem qualitativa não muda: as listas do IF e do iRF diferem mais do que cada uma varia consigo mesma.

### Airfoil

1. **Diferenças preditivas:**
   - RF, IF, RSRF e PRF ficaram próximos (diferenças de −0,17 a +0,06 dB contra o RF, todos os IC incluindo zero).
   - O iRF teve erro claramente maior (+1,03 dB). É provável que seja efeito do `mtry` = 1, que não foi ajustado; isso não foi testado.
2. **IF e iRF priorizam os mesmos pares?** Em parte.
   - **frequency × length** está no top-3 de IF quant., IF qual., iRF e do controle de importância em todas as partições. Não está no controle de correlação.
   - IF qual. × iRF: Jaccard 0,50; IF quant. × iRF: 0,29. O acaso dá 0,20, e com 10 pares a concordância por acaso é alta.
3. **Discordância × variação interna:** sim, a discordância é maior. Dentro do método, de 0,75 a 1,00; entre métodos, de 0,22 a 0,46.
4. **Proximidade com os controles:**
   - O IF qual. se aproxima do controle de importância (0,65).
   - O iRF fica perto do acaso em relação a esse controle (0,29).
   - Detectores e correlação coincidem 0,20, o valor do acaso.
   - O iRF põe angle × length no topo, um par que também é o mais correlacionado no controle de correlação (frequência 1,0). **Correlação entre preditores é uma explicação alternativa** para essa coocorrência nos caminhos.
5. **Dependência da faixa do iRF:** nenhuma. As três faixas dão o mesmo top-3 (Jaccard 1,0), e o top-5 só difere na faixa inferior (0,97).
6. **Efeito do corte e do desempate:** sensível.
   - Com desempate aleatório, IF qual. × iRF cai de 0,50 para 0,35 e IF quant. × iRF de 0,29 para 0,15, abaixo do acaso.
   - No top-5, a concordância fica próxima do acaso: 0,24–0,41 contra 0,35.

### Exemplos por regra fixa

`figuras/fig7_exemplos` mostra o Airfoil, o primeiro conjunto na ordem fixa em que as duas regras encontram um par. No Concrete nenhum par atende à regra "compartilhado e estável" (mínimo ≥ 0,5 em IF quant. e iRF).
- **"Compartilhado e estável":** frequency × length.
- **"Priorizado de forma diferente":** angle × length (IF quant. 0,0, iRF 1,0).

Os mapas mostram **médias observadas** de y por célula de quintis, com o tamanho de cada célula, e não previsões. Células vazias indicam combinações sem dados: no ensaio do Airfoil, ângulos altos só aparecem com cordas curtas. Os mapas **não** são evidência causal nem física.

## 4. Conclusão

**Como os métodos preveem:**
- **Concrete:** o PRF teve o menor erro, com diferença clara em todas as partições. RF, IF e RSRF ficaram próximos uns dos outros. O iRF errou mais, na configuração padrão.
- **Airfoil:** RF, IF, RSRF e PRF não se distinguiram. O iRF errou mais.
- **Alcance:** esses resultados valem para dois conjuntos pequenos, com grades compactas, e as grades bateram no limite superior em vários métodos.

**Quais combinações priorizam:**
- Mesmo quando IF e iRF preveem de forma próxima (como no Concrete, onde a diferença é de ~0,3 MPa), **as listas de pares concordam pouco**:
  - Concrete: 0–0,13 no top-3;
  - Airfoil: 0,29–0,50, perto do acaso, que lá é 0,20.
- A divergência entre métodos supera a variação de cada método entre subamostras.
- **O iRF acompanha de perto o controle de importância individual.** No Concrete, seus pares combinam as variáveis mais importantes sozinhas. Isso é compatível com coocorrência nos caminhos, sem efeito não aditivo isolado.
- **As duas medidas do IF divergem entre si** no Concrete.

**O que não se conclui:**
- Que listas diferentes representem mecanismos diferentes. Instabilidade, correlação entre preditores (angle × length no Airfoil), a representação das variáveis e as diferenças entre extratores explicam o padrão igualmente bem.
- Que algum par seja uma interação física verdadeira.

## 5. Arquivos

| Conteúdo | Arquivo |
|---|---|
| Previsões externas por observação | `resultados/tabelas/previsoes_externas.csv.gz` |
| Métricas por partição, resumo, diferenças pareadas | `previsao_por_particao.csv`, `previsao_resumo.csv`, `previsao_diferencas_pareadas.csv` |
| Seleção interna (RMSE de cada configuração) | `selecao_interna.csv`, `configs/selecao_externa.json` |
| Rankings completos com empates | `rankings_completos.csv.gz` |
| Top-k, disponibilidade, concordância, curva | `topk_listas.csv`, `disponibilidade_listas.csv`, `concordancia_por_particao.csv`, `concordancia_resumo.csv`, `curva_jaccard_k.csv` |
| Estabilidade e referência aleatória | `estabilidade_vs_concordancia.csv`, `irf_estabilidade_interna.csv`, `referencia_aleatoria.csv`, `frequencia_selecao_pares.csv` |
| Saídas nativas por tarefa | `resultados/brutos/{interno,externo,estabilidade}/<tarefa>/` |
| Figuras (PNG, SVG e dados) | `figuras/` |

Todas as tabelas acima ficam em `resultados/tabelas/`.
