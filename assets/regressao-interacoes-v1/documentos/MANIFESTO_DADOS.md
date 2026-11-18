# Manifesto dos dados, versões e hashes

Auditoria de 17/11/2026, feita antes de qualquer ajuste. Código: `scripts/00_exportar_rds.R` e `scripts/01_auditar_dados.py`. Saídas: `auditoria/dados_auditoria.json`, `auditoria/dados_duplicatas.csv` e `auditoria/dados_faixas_<conjunto>.csv`.

## Origem

**Fonte primária:** os arquivos preparados pelos autores do RSRF em github.com/rblrblrbl/rsrf-code-paper, commit `55cba6531dd77c2b1d58460b8672c6d7a222fc14` (15/06/2025), pasta `data_examples_nestedcv/datasets/`. O README do repositório a indica como o código dos exemplos reais com validação cruzada aninhada da versão atual do artigo. A pasta antiga, `real_data_examples_code/`, traz as mesmas colunas com valores iguais nas colunas comuns; no Abalone ela codifica o sexo numa só coluna, `sex_num`.

**Conferência com as fontes originais** (cópias baixadas em `fontes/originais/openml/`):
- **OpenML:** para Concrete, Airfoil e Abalone foram usados os ids citados no artigo (nota 1 da seção 4).
- **Robot e California:** o artigo cita a página de L. Torgo, que respondeu "502 Bad Gateway" em 17/11/2026 (registro em `fontes/originais/torgo/`). Usaram-se os espelhos do OpenML que apontam para essa coleção.
- **Resultado:** os cinco arquivos dos autores coincidem **linha a linha e valor a valor** com essas cópias (diferença absoluta máxima 0). As duas únicas transformações são as dos autores, descritas abaixo. Nenhum conjunto foi substituído.

| Conjunto | Arquivo dos autores (sha256 do RDS) | Fonte original e licença | Cópia de conferência (sha256) |
|---|---|---|---|
| Concrete | `dataset_concrete.RDS` (`924afcc5…dcc2`) | UCI Concrete Compressive Strength (Yeh 1998); OpenML 44959 v7; CC BY 4.0 | `510beb3f…f8ec` |
| Airfoil | `dataset_airfoil.RDS` (`5a0428ec…2fd8f`) | UCI Airfoil Self-Noise (Brooks, Pope & Marcolini 1989); OpenML 43919 v1; CC BY 4.0 | `f54d1d14…018a8` |
| Abalone | `dataset_abalone_enc.RDS` (`34a538f5…2f1f`) | UCI Abalone (Nash et al. 1994); OpenML 44956 v15; CC BY 4.0 | `148af233…c8f4` |
| Robot | `dataset_robot.RDS` (`cfa45315…18d9`) | DELVE kin8nm (cinemática de um braço de 8 elos, variante "8nm"), coleção de L. Torgo; OpenML 189 v1; "Public" | `698fb529…9c79` |
| California Housing | `dataset_chd.RDS` (`1e497a4f…0cde`) | StatLib cal_housing (Pace & Barry 1997), coleção de L. Torgo; OpenML 44977 v7; "Public" | `8462bfde…602a` |

Os hashes completos estão em `auditoria/dados_auditoria.json`, junto com os da matriz processada.

## Conteúdo e transformações

| Conjunto | n | Preditores originais → colunas | Resposta e unidade | Transformação |
|---|---:|---|---|---|
| Concrete | 1.030 | 8 → 8: cimento, escória de alto-forno, cinza volante, água, superplastificante, agregado graúdo, agregado miúdo (kg/m³) e idade (dias) | `strength`, resistência à compressão (MPa) | nenhuma |
| Airfoil | 1.503 | 5 → 5: frequência (Hz), ângulo de ataque (graus), corda (m), velocidade do escoamento (m/s), espessura de deslocamento no lado de sucção (m) | `pressure`, nível de pressão sonora em escala (dB) | nenhuma |
| Abalone | 4.177 | 8 → 9: comprimento, diâmetro, altura (mm), quatro pesos (g) e sexo (M/F/I) | `rings`, número de anéis (contagem; a idade é ~ anéis + 1,5) | sexo → `male_col`, `female_col`, com infantil como referência (0, 0), a codificação dos autores, usada "para todos os algoritmos" |
| Robot | 8.192 | 8 → 8: ângulos das juntas θ1…θ8 | `y`, distância do efetuador a um ponto fixo (unidade não informada) | nenhuma |
| California | 20.640 | 8 → 8: longitude, latitude, idade mediana dos imóveis, total de cômodos, total de quartos, população, domicílios, renda mediana (dezenas de milhares de US$) | `medianHouseValueDiv` = valor mediano dos imóveis ÷ **10⁵** (centenas de milhares de US$ de 1990) | divisão da resposta pelos autores |

**Divergência texto × arquivo (California).** O artigo diz que a resposta é o valor mediano "dividido por 10⁴". O arquivo dos autores usa 10⁵: o fator medido é 100.000,0, com desvio relativo máximo de 1,5e-16. Reportamos o RMSE nas unidades do arquivo, centenas de milhares de dólares; multiplicando por 100.000, ele fica em dólares.

**Nada mais foi alterado.**
- Não há valores ausentes em nenhum dos arquivos.
- A resposta é numérica em todos e foi mantida assim; nenhuma tarefa foi convertida em classificação.
- Não há reescala, padronização nem imputação, nem pré-processamento aprendido no treino.

**Particularidades registradas, sem tratamento:**
- **Abalone:** 2 linhas com altura 0.
- **California:** a resposta é truncada em 5,00001 (992 linhas) e a idade mediana em 52 anos (1.273 linhas). É a censura da fonte original, mantida.

## Matriz usada por todos os métodos

`data/processed/<conjunto>.csv` tem as colunas dos autores, a resposta `y` e a coluna `grupo`. Todos os métodos recebem as mesmas linhas e colunas. Nos códigos, as colunas são renomeadas para `c01…cNN`, e o mapa coluna → variável original fica em `configs/mapa_variaveis.json`. No Abalone, `male_col` e `female_col` → `sex`.

## Dependência entre observações e unidade de partição

| Conjunto | Estrutura verificada | Unidade de partição |
|---|---|---|
| Concrete | 53 linhas têm vetor X repetido, em 19 grupos de 2 a 4 linhas; 36 delas são duplicatas completas (X e y); 9 grupos têm respostas diferentes | grupo de X idêntico (996 grupos), para manter as duplicatas juntas |
| Airfoil | as linhas vêm de **106 configurações experimentais** (ângulo, corda, velocidade, espessura), cada uma uma varredura de frequências medida no mesmo ensaio, com 8 a 19 linhas por configuração | **configuração** (106 grupos). Os autores do RSRF dividiram por linha; aqui o RMSE estima o erro em **configurações novas** dentro das faixas observadas, e não é diretamente comparável ao da figura 6 do artigo |
| Abalone | sem duplicatas; sem grupos conhecidos | linha |
| Robot | conjunto simulado (DELVE), sem duplicatas | linha |
| California | grupos de quarteirões censitários, com dependência espacial; sem duplicatas; não há identificador de condado | linha. **Limitação:** partições aleatórias estimam o desempenho em regiões semelhantes às observadas (interpolação espacial), não a extrapolação geográfica. Uma sensibilidade espacial (por exemplo, blocos de longitude × latitude) ficou planejada, mas **não foi executada** nesta rodada (ver `DECISOES.md`) |

## Partições

`data/processed/particoes/<conjunto>.json` (índices 1-based) e `manifesto_particoes.json` (sha256). Foram geradas por `scripts/02_particoes.py` antes de qualquer ajuste.
- 5 folds externos × 2 repetições, por grupo.
- 3 folds internos por grupo dentro de cada treino externo.
- 20 subamostras de 80 % dos grupos do treino externo designado (repetição 1, fold 1).

Para cada partição, o script verifica que nenhum grupo cai dos dois lados.

As partições dos autores (`data_examples_nestedcv/folds`: 5 × 2 externos, 5 internos, por linha) foram exportadas para registro (`data/raw/autores_rsrf/*_folds_autores.json`) e **não** foram usadas: dividem duplicatas do Concrete e configurações do Airfoil, e usam 5 folds internos em vez de 3.
