# Evolução do PANDEA

## O que já foi entregue

### 16/12/2026 · Licença aberta e declaração de uso de IA

O código ganhou a licença MIT, com a aluna e a orientadora como titulares: qualquer pessoa
pode usar, copiar e modificar, desde que mantenha o aviso de autoria. As páginas "Sobre o
projeto" e "Referências" passaram a trazer a declaração de uso de inteligência artificial
no desenvolvimento. A orientação testou a ferramenta pelo site.

### 02/12/2026 · A página "Como usar"

Um passo a passo dentro do site, da planilha ao resultado, partindo do exemplo pronto, com
uma captura de tela por passo. No topo, o mesmo roteiro em vídeo narrado, com legendas e
botões de velocidade. O aviso sobre a eficiência da DDF passou a citar Pal e Mitra (2016).

### 09/11/2026 · A base dos navios nos três modelos

A base das 23 embarcações rodou pelo site em oito configurações dos três modelos, e os
resultados foram comparados. Três unidades ficam na fronteira em todas elas. A DDF que só
reduz o gás queimado passou a ser conferida contra o trabalho publicado, como já era a DDF
que aumenta os barris e reduz o gás. No BCC, uma variável com valor negativo, que é
transladada, deixou de poder receber a orientação, regra combinada com a orientação. Os
arquivos baixados passaram a dizer a direção da DDF no nome, e o PDF passou a trazer a
eficiência ao lado do β, com a conta no cabeçalho.

O site ganhou a página de referências, com as obras que a ferramenta cita, e um botão para
mandar sugestões por e-mail. O Excel sai formatado, os benchmarks vêm numa linha por
unidade, e a página de resultados mostra quanto ainda dá para melhorar pelas folgas.

### 22/10/2026 · Acabamento e relatório em PDF

A planilha passou a ser lida com mais tolerância, inclusive no formato brasileiro de
números, e cada mensagem de erro diz o que fazer. Com output indesejável no BCC ou no CCR,
um clique troca o cálculo para a DDF. A planilha exportada informa como o resultado foi
calculado. A nova página de relatório gera um PDF com os dados e os resultados, em uma
versão para quem não conhece DEA, e pode sugerir um rascunho da leitura dos resultados. Os
gráficos de barras distinguem as unidades eficientes, as fracamente eficientes e as
ineficientes. A conferência contra os casos publicados passou a rodar sozinha a cada envio
de código.

### 09/10/2026 · Output indesejável no BCC e no CCR

Com uma coluna marcada como output indesejável, o BCC e o CCR passaram a calcular, com um
de dois tratamentos que quem calcula escolhe: a coluna tratada como input, ou transformada
em 1/b e tratada como output desejável. Nenhum vem marcado, e a tela mostra os problemas de
cada um ao lado, como foi combinado com a orientação em agosto, e lembra que a DDF é a
formulação adequada para esse dado. Os dois tratamentos reproduzem trabalhos publicados: o
primeiro, os navios; o segundo, o varejo. O tratamento escolhido aparece no resultado e na
planilha exportada.

### 09/10/2026 · O CCR calcula pela tela

O terceiro modelo da ferramenta, nas duas orientações. Ele reproduz os 69 cursos de
engenharia de um trabalho publicado e calculado no SIAD, com as mesmas unidades eficientes.
Como em retornos constantes o índice não muda com a orientação, o mesmo número publicado
confere as duas. Uma unidade fica no meio da última casa publicada, e a diferença está
explicada nos gabaritos. Nas quatro bases que o projeto tem com resultado publicado, o
índice do BCC nunca fica abaixo do índice do CCR, como a teoria manda.

### 25/09/2026 · O BCC calcula pela tela

O segundo modelo da ferramenta, nas duas orientações. Orientado a outputs, ele reproduz
quatro trabalhos publicados, calculados no SIAD: 171 unidades de varejo, de cursos de
engenharia e de navios, com os mesmos índices nas casas publicadas, as mesmas unidades
eficientes e as mesmas referências. Orientado a inputs, nenhum desses trabalhos publica
resultado, e a conferência é por propriedade: as mesmas unidades eficientes, o índice entre
0 e 1 e as eficientes sem nenhum movimento.

A página de resultados passou a falar a língua do modelo que rodou: o nome do índice, um
gráfico com o eixo cortado perto de 1 e os alvos nas variáveis da orientação escolhida.

### 16/09/2026 · O cálculo reorganizado para os três modelos

Reorganização por dentro, para que os três modelos dividam a mesma base. Na tela nada
mudou, e é esse o sinal de que deu certo: os mesmos índices de antes. Os casos de
referência passaram a rodar sozinhos a cada alteração no programa.

### 05/09/2026 · A DDF calcula pela tela

A ferramenta passou a calcular de ponta a ponta, sem exigir que ninguém saiba programar.
Sobe a planilha, marca o papel de cada coluna, escolhe o tipo de retorno, clica em
calcular e recebe índice de eficiência, folgas, benchmarks e alvos, com o resultado pronto
para baixar em Excel ou CSV.

Os 23 índices da base de referência batem com os guardados da rodada anterior, em VRS e em
CRS, o que mostra que o cálculo não mudou ao virar tela. Em 16/09/2026 eles foram conferidos
também contra o Projeto Final de onde a base saiu, e batem nas duas casas publicadas.

### 24/08/2026 · A tela lê a planilha

Leitura de CSV e Excel, com a tabela na tela para conferência, e classificação de cada
coluna: identificador da DMU, input, output desejável, output indesejável ou ignorada.
Nessa etapa ainda não calculava.

### 21/08/2026 · Cronograma aprovado

O plano de trabalho ganhou datas, de agosto a dezembro de 2026, em conversa com a
orientação.

### 17/08/2026 · Desenho das quatro telas

O fluxo inteiro desenhado e navegável, do carregamento da planilha até a exportação do
relatório, antes de escrever uma linha da tela de verdade. As quatro páginas de hoje
seguem esse desenho.

### 09/08/2026 · Proposta de Iniciação Científica

O plano escrito: uma plataforma aberta de análise DEA, com a validação de cada modelo
declarada na própria tela, para que a análise de eficiência deixe de depender de planilha
montada à mão ou de programa fechado.

## O que vem pela frente

### Dezembro de 2026

Relatório final da Iniciação Científica e abertura do código no GitHub.

### Depois

Estudar outros modelos, como o índice de Malmquist e a fronteira invertida, e outras
análises dos resultados, como a análise de sensibilidade.

---

*Última atualização: 17/12/2026.*
