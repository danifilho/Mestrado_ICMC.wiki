# Resumo expositivo — prever bem e apontar as mesmas combinações são coisas diferentes

*Versão para quem não é da área de computação. Os números vêm de `RELATORIO.md`, que indica a tabela de origem de cada um.*

## O que foi feito

Comparamos cinco "florestas" de árvores de decisão. Todas são modelos que aprendem a prever um número a partir de várias medidas:
- **RF:** a floresta aleatória clássica;
- **IF e iRF:** além de prever, apontam quais **pares de variáveis** atuam juntos;
- **RSRF:** "olha dois passos à frente" ao montar cada árvore;
- **PRF:** monta a previsão como uma soma de peças.

Usamos dois bancos públicos, os mesmos do artigo do RSRF:
- **Concrete:** prever a resistência do concreto (em MPa) a partir da receita (cimento, água, aditivos, idade…);
- **Airfoil:** prever o ruído de um perfil de asa (em dB) a partir da frequência, do ângulo, do tamanho e da velocidade do vento.

Cada método foi treinado e testado 10 vezes, sempre nas mesmas divisões dos dados. Para escolher seus ajustes, cada um usou só a parte de treino.

O plano original tinha cinco bancos. Ficaram dois, porque o tempo de computador autorizado (40 CPU-h) não comportava os cinco, e a execução gastou 30,9 deles. Os dois escolhidos são os menores, por uma regra definida antes de ver qualquer resultado.

## Pergunta 1: quem prevê melhor?

| | Concrete (erro típico, MPa) | Airfoil (erro típico, dB) |
|---|---:|---:|
| Chutar sempre a média | 16,7 | 6,9 |
| RF | 5,0 | 2,8 |
| IF | 4,9 | 2,7 |
| RSRF | 5,1 | 2,8 |
| iRF | 5,2 | 3,8 |
| PRF | **4,3** | 2,6 |

- **Concrete:** o PRF errou menos que os demais nas 10 divisões. RF, IF e RSRF ficaram parecidos.
- **Airfoil:** RF, IF, RSRF e PRF **não se distinguiram**. Isso quer dizer que não se demonstrou diferença, não que eles sejam iguais.
- **iRF:** errou mais nos dois bancos. Provavelmente porque, nos padrões do pacote, ele sorteia poucas variáveis em cada pergunta da árvore, e esse ajuste não foi otimizado para ele como foi para o RF. Não é um veredito sobre o método em geral.

## Pergunta 2: IF e iRF apontam as mesmas combinações?

Pegamos os **3 pares do topo** de cada método e medimos quanto as listas coincidem, numa escala de 0 (nada em comum) a 1 (iguais).

- **Concrete, quase nada em comum** (0 a 0,13), embora IF e iRF prevejam com erro próximo:
  - o **iRF** aponta cimento × idade, cimento × escória e escória × idade;
  - o **IF** aponta superplastificante × idade e cimento × água;
  - o próprio IF dá listas diferentes conforme a medida (quantitativa ou qualitativa).
- **Airfoil, coincidência parcial:** **frequência × comprimento da corda** aparece no topo de todos os detectores. A concordância geral (0,29 a 0,50) fica perto do que listas sorteadas ao acaso já dariam (0,20), porque nesse banco há apenas 10 pares possíveis.

**A diferença é real ou é ruído?** Rodamos cada método de novo em 20 sorteios diferentes dos dados. Cada método repete bastante a própria lista (0,56 a 1,0). As listas **de métodos diferentes**, na mesma amostra, coincidem bem menos. Então a divergência não é só oscilação.

## Comparação com controles simples

Também montamos duas listas "ingênuas":
- **juntar as variáveis mais importantes sozinhas:** o par das duas variáveis que mais pesam individualmente;
- **parear as variáveis mais correlacionadas entre si.**

Os resultados:
- **iRF:** no Concrete, se parece bastante com a lista ingênua das variáveis mais importantes. Os pares dele podem estar refletindo "variáveis fortes que aparecem juntas" mais do que um efeito conjunto propriamente dito.
- **IF quantitativo:** ficou longe dos dois controles no Concrete.
- **Airfoil:** o iRF destaca ângulo × corda, que também é o par mais correlacionado no ensaio. No experimento, ângulos altos só foram testados com cordas curtas.

## O que dá para concluir, e o que não dá

- **Prever igualmente bem não garante apontar as mesmas combinações.** Esse é o resultado central.
- **Listas diferentes não provam mecanismos diferentes.** As explicações alternativas também valem: oscilação do método, variáveis correlacionadas e o jeito de cada método "ler" a floresta.
- **Nenhum par foi confirmado como interação física verdadeira.** Não existe gabarito para esses bancos.
- **O alcance é limitado:** são dois bancos pequenos. Os ajustes foram compactos, e alguns métodos escolheram o maior valor testado, o que sugere que ainda poderiam melhorar.

Figuras: `figuras/fig2_previsao.png` (erros), `fig3_matriz_pares_top3.png` (quais pares cada método aponta), `fig6_sintese_top3.png` (resumo) e `fig7_exemplos.png` (dois pares mostrados nos dados brutos).
