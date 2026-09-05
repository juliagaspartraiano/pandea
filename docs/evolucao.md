# Evolução do PANDEA

Esta é a linha do tempo pública do projeto, da entrega mais recente para a mais antiga.
Ela existe para responder duas perguntas sem que ninguém precise perguntar: o que a
ferramenta já faz hoje, e o que ainda vai entrar.

O trabalho está dividido em oito quinzenas e sete marcos, de agosto a dezembro de 2026,
em cronograma aprovado pela orientação em 21/08/2026.

## O que já foi entregue

### 05/09/2026 · Marco 1: a DDF calcula pela tela

A ferramenta passou a calcular de ponta a ponta, sem exigir que ninguém saiba programar.
Sobe a planilha, marca o papel de cada coluna, escolhe o tipo de retorno, clica em
calcular e recebe índice de eficiência, folgas, benchmarks e alvos, com o resultado
pronto para baixar.

Os 23 índices da base de referência batem com o gabarito conferido, dentro da tolerância
declarada de 0,010. Esse era o compromisso do primeiro marco.

### 24/08/2026 · Quinzena 1 fechada, seis dias antes do prazo

A tela passou a ler CSV e Excel e a aceitar a classificação das colunas: identificador da
DMU, input, output desejável, output indesejável ou ignorada.

Nessa etapa ainda não calculava nada, e o botão de calcular ficava visível e desligado, de
propósito. Esconder para onde a ferramenta vai obriga quem a avalia a acreditar na
promessa; mostrar o lugar vazio deixa a promessa conferível.

### 21/08/2026 · Cronograma aprovado

Oito quinzenas e sete marcos. Em setembro a ferramenta fica utilizável, em outubro entram
os outros dois modelos, e novembro e dezembro são de aplicação, acabamento e fechamento.

### 17/08/2026 · Mockup das quatro telas

O desenho navegável do fluxo inteiro, do carregamento da planilha até a exportação do
relatório, feito antes de escrever uma linha da tela de verdade. As quatro páginas de hoje
seguem esse desenho.

### 09/08/2026 · Proposta de Iniciação Científica

O plano de trabalho escrito: uma plataforma aberta de análise DEA, com a validação de cada
modelo declarada na própria tela, para que a análise de eficiência deixe de depender de
planilha montada à mão ou de programa fechado.

## O que vem pela frente

### Quinzena 3 · 14/09 a 27/09 · Marco 2

Reorganização do cálculo por dentro, para que os três modelos dividam a mesma base. Na
tela nada muda, e é esse justamente o sinal de que deu certo: os mesmos 23 índices de
antes. Os casos de referência passam a rodar sozinhos a cada alteração no programa.

### Quinzena 4 · 28/09 a 11/10 · Marco 3

O BCC entra, com retornos variáveis e orientação a inputs ou a outputs, conferido contra
um caso de referência antes de aparecer na tela.

### Quinzena 5 · 12/10 a 25/10 · Marco 4

O CCR entra, e com ele o tratamento do output indesejável nos dois modelos radiais. Os
três modelos passam a estar disponíveis.

### Quinzena 6 · 26/10 a 08/11 · Marco 5

Acabamento: leitura de planilha em mais formatos, mensagem de erro que diz o que fazer,
gráficos e exportação do relatório.

### Quinzena 7 · 09/11 a 22/11 · Marco 6

A base de embarcações roda nos três modelos, de ponta a ponta.

### Quinzena 8 · 23/11 a 06/12 · Marco 7

Relatório final e publicação do código com licença aberta.

---

*Última atualização: 05/09/2026.*
