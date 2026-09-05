# Marcas institucionais

Arquivos oficiais das instituições, e não desenhos nossos. Cada um veio do
canal oficial da instituição e segue o manual dela.

## uff-vertical.svg

Assinatura vertical da UFF, em Azul UFF, extraída do pacote oficial de
logotipos publicado pela Superintendência de Comunicação Social:
https://www.uff.br/scs/identidade-visual/

O arquivo original é `Logos UFF Pack/PDF/logoUFF vertical (azul).pdf`. Aqui ele
está recortado na caixa do desenho e convertido para SVG, sem redesenho: as
curvas são as mesmas do arquivo oficial.

**Três regras do `Manual LogoUFF.pdf` que decidiram o encaixe na tela:**

1. **O símbolo sozinho não pode ser usado aqui.** O manual libera o "uff" sem o
   nome apenas em lombada de publicação, em broche e em fundo por repetição.
   Uma página de internet não é nenhum dos três, então vai a assinatura
   inteira, com o nome por extenso.
2. **Redução mínima.** Três das quatro versões só descem até 3 cm de largura.
   A vertical desce até 1,5 cm, e é por isso que é ela que está aqui: é a
   única que cabe num quadro pequeno sem violar o manual. Na tela ela sai com
   64 px de largura, acima do mínimo.
3. **Cor.** O manual sanciona duas versões, preto e Azul UFF (Pantone 286 CV,
   CMYK 100/70/0/0). Não existe versão branca da assinatura vertical. Por isso
   a marca vai sobre uma placa branca na tela, em vez de ser recolorida: no
   modo escuro, azul sobre fundo quase preto não teria contraste, e recolorir
   a marca seria alterá-la.

O pacote oficial também traz a versão em preto e branco, caso um dia seja
necessária.

## cnpq.png

Marca institucional do CNPq, na versão horizontal: o símbolo da cabeça mais o
nome. Página de identidade visual do órgão:
https://www.gov.br/cnpq/pt-br/canais_atendimento/identidade-visual

**O uso já é previamente autorizado** para projeto de Iniciação Científica
financiado pelo CNPq, e não precisa de pedido caso a caso. A regra principal é
que a palavra "apoio" apareça junto da marca, e a tela cumpre: o texto ao lado
diz "Apoio CNPq". O manual é o `CNPq_ManualIdentidade_2021_web.pdf`, na mesma
página.

**Por que não a marca de 75 anos.** Havia duas candidatas em 05/09/2026: esta e
a comemorativa do aniversário, com o "75" grande. A comemorativa tem resolução
muito melhor, mas o CNPq é de 1951 e faz 75 anos em 2026: é marca de um ano só,
e esta página continua no ar depois dele. Escolha de Julia, pela permanente.

**Limitação conhecida.** O arquivo de origem era um JPEG de 200x61, e é o que
existe aqui, convertido para PNG de paleta com 16 cores. A redução de paleta
derrubou o peso de 19,5 KB para 4,2 KB sem diferença visível no tamanho em que
a marca aparece: o que pesava era o ruído de compressão do JPEG de origem, e
não desenho. Chega para os 64 px em que a marca aparece na
tela, inclusive em tela de alta densidade, mas não sobra margem: se um dia a
marca precisar aparecer maior, vale procurar o arquivo vetorial na página
oficial e trocar. `estilo.marca()` aceita SVG e PNG, então trocar é só pôr o
arquivo novo aqui e mudar o nome na chamada, em `app/inicio.py`.
