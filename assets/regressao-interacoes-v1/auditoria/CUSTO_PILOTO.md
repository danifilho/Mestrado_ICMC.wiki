# Custo medido no piloto técnico e projeção dos planos

Data: 17/11/2026. O piloto (jobs 21272156, 21272452 e 21274667) mediu só tempo e memória. Nenhuma previsão nem lista do piloto foi analisada.
- **Medido em:** partição r1f1, fold interno 1, extremos das grades.
- **Reduções do piloto:** RSRF com 10 árvores; EIM com 2.000 árvores e `npairs` 10; iRF com 3 bootstraps.
- **Gasto:** testes + piloto = **8,1 CPU-h alocadas** (`sacct`, CPUTimeRAW, todos os jobs do estudo). Sobram ~32 das 40.

## Tempos por ajuste (1 CPU; segundos)

| | Concrete | Airfoil | Abalone | Robot | California |
|---|---:|---:|---:|---:|---:|
| n treino interno / externo | 549 / 824 | 807 / 1.201 | 2.228 / 3.342 | 4.369 / 6.554 | 11.008 / 16.512 |
| RF (500 árvores), mtry 1 / p | 1,0 / 0,4 | 2,2 / 0,4 | 1,2 / 2,1 | 4,0 / 10,7 | 5,8 / 19,2 |
| IF previsão (500 árvores), npairs 1 / 250 | 6,5 / 430 | 7,3 / 736 | 12,6 / 2.020 | 29 / 5.956 | ~71 / npairs 700 cancelado (projeção ~9 h > limite de 4 h) |
| RSRF, 10 árvores, mtry 1 / p | 37 / 54 | 67 / 86 | 149 / 262 | 488 / 1.135 | 1.427 / 3.040 |
| iRF, 5 iterações (treino externo) | 6,5 | 5,9 | 67 | 200 | 1.068 |
| iRF, extração com 3 bootstraps × 3 faixas | 5,2 | 5,0 | 81 | 143 | 708 |
| EIM, 2.000 árvores, npairs 10 | 150 | 169 | 396 | 532 | 1.423 |
| RF, importância nos 3 folds internos | 3,8 | 4,1 | 32 | 53 | 132 |

**Memória:** a maior foi 7,5 GB, no iRF do California com 3 bootstraps; tudo coube em 16 GB.

## Projeção (CPU-h alocadas, com margem de 15 %)

Fonte: `scripts/projetar_planos.py` → `auditoria/projecao_planos.csv`. Os modelos de custo estão no cabeçalho do script.

| Plano | CPU-h | Maior parcela |
|---|---:|---|
| P0: especificação completa (grades dos autores, 5×2, EIM 20.000, 20 subamostras, RSRF em todos) | ~9.600 | estabilidade do IF, seleção do RSRF |
| P1: grades compactas (3 configurações), 5×2 | ~2.400 | seleção do RSRF |
| P2: P1 + 5×1 partições | ~1.600 | estabilidade do IF (EIM 20.000) |
| P3: P2 + 1/5 das árvores na seleção interna | ~1.180 | EIM 20.000 |
| P4: P3 + EIM com 2.000 árvores | ~360 | RSRF no Robot e no California |
| V3: P4 (npairs típico 10), RSRF só em Concrete, Airfoil e Abalone; estabilidade só nesses três | ~58 | extração do iRF no California (13 h), RSRF no Abalone (11 h) |
| V4: V3 com 5×2 | ~106 | — |
| V5: V3 com EIM de 20.000 árvores | ~131 | — |

**Conclusão de custo:**
- O desenho especificado não cabe no teto de 40 CPU-h, e nenhuma variante que mantenha os cinco conjuntos na previsão e nas listas cabe nas ~32 CPU-h restantes.
- **Origem do custo:** o RSRF é R puro (4 a 8 h por ajuste de 100 árvores no California). A EIM com 20.000 árvores e o IF com `npairs` grande crescem com n.
- **Teto mantido:** a execução principal **não foi iniciada**, porque sem ampliação qualquer versão exigiria cortes que mudam o estudo. A ampliação depende de autorização.

## Escopo escolhido em 18/11 (D15) e piloto do PRF

**Piloto do PRF** (job 21304305; partição r1f1, fold interno 1; só tempos):

| | Concrete | Airfoil |
|---|---:|---:|
| 6 configurações com 10 árvores (fold interno), soma do ajuste | 7,5 s | 5,7 s |
| Configuração mais cara (max_interaction = p, splits 100), 50 árvores, treino externo | 22 s | 15 s |
| Memória máxima | 144 MB | 121 MB |

O PRF custa ~0,3 CPU-h no total, bem abaixo da estimativa por analogia (3–8 CPU-h).

**Projeção do escopo escolhido** (Concrete + Airfoil; com margem de 15 %):
- previsão de RF, IF, iRF e RSRF (grades compactas, 5 × 2, seleção com 1/5 das árvores): ~14,3 CPU-h, dos quais ~13 do RSRF;
- PRF: ~0,3 CPU-h;
- pares e estabilidade (EIM com 2.000 árvores, B = 30): ~3,8 CPU-h;
- **total: ~18 CPU-h**, dentro do saldo de ~32.
