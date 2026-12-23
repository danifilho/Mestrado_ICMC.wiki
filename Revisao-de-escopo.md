# Revisão de escopo

Registro de 23 de dezembro de 2026. **Título:** O que os métodos baseados em árvores chamam de interação: uma revisão de escopo.

**Estado:** busca concluída e lotes de triagem prontos. Nenhum artigo foi triado. Faltam o piloto e o registro do protocolo no OSF.

**Fontes deste registro:** conversas de trabalho do pesquisador entre 16 e 23/12/2026, exportações das bases e scripts preservados. Arquivos em [`revisao-escopo/`](https://github.com/danifilho/Mestrado_ICMC/tree/main/revisao-escopo).

## Pergunta

Como os métodos que reportam interações entre variáveis a partir de modelos baseados em árvores definem, medem, avaliam e interpretam essas interações? Pergunta secundária: existem métodos desse tipo, com qualquer modelo, para respostas multirrótulo ou hierárquicas?

A revisão deve embasar a escolha dos algoritmos do ensaio preliminar e situar a lacuna em classificação hierárquica multirrótulo. Ausência será relatada como "não encontrado nas fontes e com a string descritas".

## Decisões

O registro completo, com justificativas, está no [protocolo](https://github.com/danifilho/Mestrado_ICMC/blob/main/revisao-escopo/PROTOCOLO.md).

| Data | Decisão |
|---|---|
| 16/12/2026 | Revisão refeita do zero, como revisão de escopo; só artigos de método, qualquer domínio, sem limite de ano, com preprints e anais |
| 21/12/2026 | ACM excluída, por falta de acesso à busca avançada; sem busca sistemática no arXiv; mantidos anais e *snowballing* |
| 21/12/2026 | Inglês e português; teses, dissertações e relatórios técnicos fora; revisor único, declarado como limitação; Rayyan; OSF |
| 23/12/2026 | Escopo restrito a métodos baseados em árvores, com segunda via para respostas multirrótulo ou hierárquicas (string v3) |
| 23/12/2026 | Anais buscados por título no dblp; resumos obtidos à parte, para que todos passem pela mesma triagem |
| 23/12/2026 | Critérios E7, E8 e E9 criados; métodos agnósticos ao modelo entram só se aplicados a árvores ou a resposta multirrótulo ou hierárquica |

## Busca

| Etapa | Registros |
|---|---|
| Scopus, Web of Science, PubMed e IEEE (657 + 621 + 322 + 308) | 1.908 |
| Únicos nas bases | 1.043 |
| Anais no dblp (ICLR, ICML, NeurIPS, AISTATS, KDD) | 517 |
| Novos nos anais | 469 |
| **Total para triagem** | **1.512** |

**Teste de sensibilidade.** As bases recuperaram Li et al. (2025), Wright, Ziegler & König (2016), Basu et al. (2018), Lengerich et al. (2020) e Hornung & Boulesteix (2022). Não recuperaram Friedman & Popescu (2008), Lou et al. (2013), Lundberg et al. (2020) nem Hiabu, Mammen & Meyer (2020), que são sementes do *snowballing*. Lou et al. (2013) foi depois recuperado nos anais do KDD.

**Correção preservada.** Na v2, a primeira junção fundia por engano registros sem DOI e contava 3.281 únicos. O valor correto é 3.437. A v2 foi substituída pela v3.

## Critérios de elegibilidade

**Inclusão (todos)**

- I1. Propõe um método novo, ou modifica um existente, que produz um escore, um teste ou um componente de interação entre variáveis.
- I2. A interação é lida de um modelo preditivo ajustado, baseado em árvores ou com resposta multirrótulo ou hierárquica.
- I3. É artigo de periódico, de anais ou preprint.

**Exclusão (qualquer um)**

- E1. Aplica um método existente sem modificá-lo.
- E2. Testa interações sem ajustar um modelo preditivo.
- E3. É revisão, tutorial ou comparação sem método novo.
- E4. "Interação" não é entre variáveis preditoras.
- E5. Trata só de importância individual de variáveis.
- E6. O texto completo não pôde ser obtido.
- E7. O modelo não é baseado em árvores, e a resposta não é multirrótulo nem hierárquica.
- E8. Usa interações para melhorar a previsão, mas não reporta quais variáveis interagem.
- E9. Idioma ou tipo de documento fora do previsto.

## Diretrizes

- Relato: Tricco et al. (2018), *PRISMA Extension for Scoping Reviews (PRISMA-ScR): checklist and explanation*, [doi:10.7326/M18-0850](https://doi.org/10.7326/M18-0850). Consultado por checklists preenchidos.
- Atualização em andamento: Tricco et al. (2026), *Updating the PRISMA reporting guideline for scoping reviews: a scoping review*, [doi:10.1016/j.jclinepi.2026.112314](https://doi.org/10.1016/j.jclinepi.2026.112314). Texto e Apêndice 13 consultados. Os 37 itens são candidatos, não uma nova versão em vigor.
- Condução: [manual do JBI, seção 10.2.6, *Source of evidence selection*](https://jbi-global.atlassian.net/wiki/spaces/MANUAL/pages/355862749/10.2.6+Source+of+evidence+selection). Recomenda piloto com 25 registros, 75% de concordância e dois ou mais revisores independentes.

## Limitações

- Seleção e extração por um único revisor, em desacordo com a recomendação do JBI.
- A busca nos anais usa só o título.
- A busca preliminar por revisões existentes foi feita em buscador geral e não é reproduzível.
- Onze registros não têm resumo na exportação; serão avaliados na página do artigo ou no texto completo.
- Referências marcadas com † no protocolo ainda precisam de conferência do conteúdo.

## Pendências

- [ ] Sortear e triar o piloto de 50 registros, registrando a semente
- [ ] Rever os critérios depois do piloto
- [ ] Declarar conflitos de interesse e definir onde ficarão os dados
- [ ] Decidir sobre um segundo revisor, ao menos em amostra
- [ ] Registrar o protocolo no OSF
- [ ] Triagem completa, *snowballing* e extração

## Histórico

- 2026-12-23: página criada.
