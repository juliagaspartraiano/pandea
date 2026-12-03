# Roteiro da narração do vídeo "Como usar"

Os áudios desta pasta (01.mp3 a 26.mp3) foram gerados por `docs/video/narrar.py` com a voz
Thalita, uma voz sintética da Microsoft, escolhida pela Julia em 01/12/2026. Para mudar uma fala,
edite o texto abaixo, rode `narrar.py` com o número dela e grave o vídeo de novo com `gravar.py`.
Para usar uma gravação de voz de verdade no lugar de um mp3, siga as instruções abaixo.

Uma fala por arquivo de áudio. Cada fala corresponde a uma tela do vídeo: o vídeo fica parado
naquela tela o tempo que a fala durar, então não precisa correr.

## Como gravar

1. Grave num cômodo pequeno e silencioso, com o celular a um palmo da boca, um pouco de lado.
   Fone com microfone também serve.
2. Grave **uma fala por arquivo**. Espere um segundo antes de começar a falar e um segundo
   depois de terminar: o silêncio das pontas é cortado depois.
3. Salve cada arquivo com o número da fala: `01`, `02`, ..., `26`. Pode ser no formato que o
   celular ou o Gravador de Voz do Windows salvar (m4a, mp3, wav).
4. Ponha os arquivos nesta pasta (`docs/video/narracao/`).
5. Se não gostar de uma fala, é só gravar de novo aquele número.

Não precisa ler palavra por palavra. Se uma frase sair mais natural de outro jeito, fale do
seu jeito, desde que diga a mesma coisa que a legenda da tela.

## As falas

### Capa

**01.** Neste vídeo, você vai ver como usar o PANDEA, com a base de exemplo que já vem no site. São cinco passos.

### Passo 1, Abrir os dados

**02.** Passo 1: abrir os dados.

**03.** Na página Início, tem dois botões. Um abre a base de exemplo, e o outro carrega a sua planilha.

**04.** O Carregar minha planilha leva pra área de envio. O site lê CSV e Excel. A planilha só precisa ter uma linha por unidade, uma coluna por variável, e o nome das colunas na primeira linha.

**05.** Na primeira vez, use o exemplo. É só clicar em Abrir exemplo pronto. Depois, com a sua planilha, os passos são os mesmos.

**06.** O site vai pra página Dados e modelo, e mostra a planilha lida: vinte e três linhas e sete colunas. Cada linha é uma unidade avaliada, que a gente chama de DMU. Aqui, cada DMU é um navio em um ano.

### Passo 2, Dizer o que é cada coluna

**07.** Passo 2: dizer o que é cada coluna.

**08.** Aqui você escolhe o papel de cada coluna. A coluna DMU já vem marcada como identificador, e Navio e Ano ficam como ignoradas.

**09.** Input é o que a unidade consome e quer economizar. Nesse exemplo, são os custos operacionais e o tempo de parada.

**10.** Output desejável é o que ela entrega e quer aumentar. Aqui, os barris produzidos.

**11.** E o output indesejável é uma saída que a gente quer reduzir. No caso, o gás queimado.

### Passo 3, Escolher o modelo

**12.** Passo 3: escolher o modelo.

**13.** O site tem três modelos: DDF, BCC e CCR. A DDF já vem escolhida. Se quiser trocar, é só clicar em Escolher, embaixo do modelo.

**14.** Logo abaixo, ficam o tipo de retorno de escala, que pode ser variável ou constante, a orientação, e o tratamento do output indesejável. Na primeira vez, pode deixar como já vem.

### Passo 4, Calcular e ler o resultado

**15.** Passo 4: calcular e ler o resultado.

**16.** Agora, é só clicar em Calcular. Se o botão estiver cinza, é porque falta alguma coisa, e a página mostra o quê, logo acima dele.

**17.** O site vai pra página Resultados. Foram vinte e três unidades avaliadas, e oito estão na fronteira, ou seja, são eficientes. Na DDF, o índice é o beta: zero quer dizer eficiente, e quanto maior o beta, mais longe da fronteira a unidade está.

**18.** Essa tabela mostra o índice de cada unidade. As que estão na fronteira são A, D, E, I, R, S, T e W.

**19.** Em Uma DMU de cada vez, você escolhe uma unidade, e vê os alvos dela e com quem ela é comparada, que são os benchmarks.

### Passo 5, Baixar o resultado

**20.** Passo 5: baixar o resultado.

**21.** Em Exportar, tem três botões. O Excel traz cinco abas com todos os resultados, o CSV traz só os índices, e o Montar o relatório leva pro PDF.

**22.** Na página Relatório, você escolhe pra quem é o relatório e, se quiser, dá um título.

**23.** Depois, marca o que entra e escreve a sua leitura dos resultados. Se quiser uma ajuda, o botão Sugerir um rascunho monta um texto a partir dos números, pra você revisar.

**24.** E, por fim, é só clicar em Baixar PDF.

### Fechamento

**25.** Esses mesmos passos também estão escritos embaixo do vídeo, com uma imagem de cada tela.

**26.** Se ficar alguma dúvida, ou se você tiver uma sugestão, é só usar o botão Sugestões e feedback, na barra lateral.
