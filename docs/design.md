# Guia de design do PANDEA

**O que é isto.** O vocabulário visual da ferramenta: cada cor, tamanho e canto,
com o nome que ele tem e o trabalho que ele faz. Serve para que a tela de hoje e a
tela daqui a três modelos continuem parecendo a mesma ferramenta.

**De onde vem.** Do mockup apresentado e aprovado pela Profa. Lidia em 21/08/2026,
em `mockup/index.html` (na pasta acadêmica). O mockup é a fonte; este documento
é a leitura dele; `.streamlit/config.toml` é a aplicação.

**Onde cada coisa mora.**

| Arquivo | O que guarda |
|---|---|
| `docs/design.md` | este documento: os nomes e o porquê |
| `.streamlit/config.toml` | os valores, aplicados pelo tema do Streamlit |
| `app/estilo.py` | o pouco que o tema não cobre, em CSS |

**A regra que evita bagunça:** o que o tema do Streamlit consegue fazer, é feito no
tema. Só o que ele não consegue vai para o CSS. Um valor no tema sobrevive a
atualização do Streamlit; uma regra de CSS colada por cima da estrutura interna
dele quebra quando essa estrutura muda, e quebra em silêncio.

---

## 1. O tom

Documento, não painel de controle. Denso, quieto, com informação em vez de
enfeite. Quem usa está avaliando eficiência produtiva, não navegando um site.

Três consequências práticas, que explicam quase todas as escolhas abaixo:

- **A escala de texto é apertada.** O corpo é 15px e o maior título é 26px. Um
  título de 40px empurraria o conteúdo para baixo da dobra sem dizer nada de novo.
- **A cor é escassa e tem significado.** Nada é colorido por decoração. Quando
  aparece cor, ela quer dizer alguma coisa, e a seção 3 diz o quê.
- **O azul não é cor de ação.** É cor de dado. Botão colorido de azul competiria
  com o gráfico, e num sistema cujo produto é o número, o número ganha.

---

## 2. Cores

Duas paletas completas, claro e escuro. A de dados muda entre os dois modos, e não
por gosto: as cores claras não têm contraste suficiente sobre fundo escuro. Os
valores do mockup foram validados para daltonismo e para contraste mínimo de 3:1.

### Superfícies e tinta

| Nome | Claro | Escuro | Onde |
|---|---|---|---|
| `ground` | `#EDF1F5` | `#0A121B` | o fundo atrás de tudo |
| `surface` | `#FFFFFF` | `#111E2A` | a área de trabalho |
| `surface-2` | `#F4F7FA` | `#16242F` | barra lateral, cabeçalho de tabela, faixas |
| `surface-sunk` | `#E4EAF0` | `#0D1922` | o que está abaixo do nível da página |
| `ink` | `#101E2B` | `#E9EFF5` | texto principal **e cor do botão primário** |
| `ink-2` | `#4E6076` | `#A2B3C5` | texto de apoio, linha de abertura |
| `ink-3` | `#657892` | `#8496AA` | legenda, linha de olho, cabeçalho de tabela |
| `line` | `#D3DCE5` | `#26343F` | bordas |
| `line-soft` | `#E4EAF0` | `#1B2933` | divisões internas |

### Cores com significado

Cada uma tem três valores: a cor cheia (borda e ícone), o fundo lavado, e o texto
sobre esse fundo.

| Nome | Claro | Escuro | O que quer dizer |
|---|---|---|---|
| `good` | `#1F8A5F` / `#E1F0E9` | `#36AD7B` / `#113026` | deu certo: "Lido", "Pronto para calcular" |
| `data-1` | `#1F6FA8` / `#E3EDF5` | `#027AC0` / `#10293A` | dado, e aviso que não impede |
| `warm` | `#C05F1E` / `#F7E8DC` | `#B7591A` / `#2E1D10` | pendência: falta isto antes de calcular |
| `warm-fundo` | `#9B3412` / `#F5DFD5` | `#A8451A` / `#2A1610` | recusa: a biblioteca não aceitou |
| `brass` | `#8A5E14` / `#F0E4CB` | `#D4A659` / `#3A2F1B` | anotação, comentário à margem |
| `neutral-mark` | `#B9C4D0` | `#43535F` | marca sem destaque em gráfico |

`warm-fundo` é o único valor que não está no mockup: é o `warm` escurecido, criado
para separar "falta isto" de "recusei isto", que são coisas diferentes e não podiam
dividir a mesma cor.

### A regra do azul

`data-1` é cor de dado. Ela aparece em gráfico, em link, na área de arrastar
arquivo e no botão primário **ao passar o mouse**, nunca em repouso. O botão
primário em repouso é `ink`.

### O rótulo do botão primário

O fundo do botão primário é `ink`. **O rótulo é `surface`**, e não branco fixo.

Vale escrever porque a distinção não é decorativa: `ink` e `surface` são um par
que se inverte junto. No modo claro dá branco sobre tinta escura; no modo escuro,
tinta escura sobre superfície clara.

Esta é a única regra de botão que mora no CSS (`app/estilo.py`) e não no tema, e
o motivo é que não há para onde ela ir: o Streamlit fixa o rótulo do botão
primário em branco dentro do próprio código, e nenhuma chave de
`.streamlit/config.toml` alcança essa linha. Enquanto a paleta clara era a única,
o branco coincidia com `surface` e o defeito não aparecia. No modo escuro ele
punha branco sobre `#E9EFF5`, contraste de 1,1:1.

E é a única regra do arquivo que **não** lê os tokens, escrevendo os dois valores
à mão dentro de `light-dark()`. O motivo está na seção 9.

### A exceção da marca

Tudo nesta seção inverte junto entre os dois modos. **A marca é a única coisa da
tela que não inverte**, e as quatro cores dela são fixas. O porquê está na
seção 10.

---

## 3. As caixas de aviso, e por que são três

A tela distingue três coisas que se parecem e não são iguais. Misturá-las faz a
pessoa tratar as três do mesmo jeito: ou leva tudo a sério demais, ou ignora tudo.

| Caixa | Cor | Quer dizer | Exemplo |
|---|---|---|---|
| Verde | `good` | aconteceu, está certo | "Lido: 23 linhas, 7 colunas" |
| Amarelo | `warm` | **impede** o cálculo, e é você que resolve | "Falta pelo menos um Input" |
| Azul | `data-1` | **não impede**, mas muda como ler o resultado | "3 unidades para 4 variáveis" |
| Vermelho | `warm-fundo` | a biblioteca recusou os dados | "Não consegui ler o arquivo" |

**Toda mensagem que impede diz o que fazer.** Apontar o problema sem dizer a saída
deixa a pessoa parada no mesmo lugar, e o usuário-alvo desta ferramenta é
justamente quem não vai deduzir a saída sozinho.

---

## 4. Tipografia

Uma família para tudo que é interface, títulos incluídos:

```
"Segoe UI Variable Text", "Segoe UI", system-ui, -apple-system,
"Helvetica Neue", Arial, sans-serif
```

**A serifada é reservada ao nome PANDEA, e só a ele.**

```
Georgia, "Iowan Old Style", "Palatino Linotype", "Times New Roman", serif
```

É o que faz o nome parecer assinatura em vez de mais um título. Usá-la em qualquer
outro lugar gasta o efeito.

Monoespaçada para código e nome de coluna:

```
"Cascadia Mono", Consolas, "SF Mono", ui-monospace, "Roboto Mono", monospace
```

### Escala

| Papel | Tamanho | Peso | Cor |
|---|---|---|---|
| Título de página | 26px | 600 | `ink` |
| Título de seção | 17px | 600 | `ink` |
| Título de bloco | 13.5px | 600 | `ink` |
| Corpo | 15px, entrelinha 1.55 | 400 | `ink` |
| Abertura da página | 15px, máx. 62 caracteres por linha | 400 | `ink-2` |
| Apoio | 12.5px | 400 | `ink-2` |
| Legenda | 11.5px | 400 | `ink-3` |
| Linha de olho | 10.5px, caixa alta, espaçamento .14em | 700 | `ink-3` |
| Cabeçalho de tabela | 10.5px, caixa alta, espaçamento .07em | 700 | `ink-3` |
| Nome PANDEA, na abertura | 40px serifada, espaçamento .01em | 700 | `ink` |
| Assinatura PANDEA, na barra lateral | 25px serifada, espaçamento .015em | 700 | `ink` |

O limite de 62 caracteres por linha na abertura não é capricho: linha longa demais
faz o olho perder o começo da linha seguinte.

---

## 5. Formas

| Elemento | Canto | Borda | Fundo |
|---|---|---|---|
| Cartão | 8px | 1px `line` | `surface` |
| Área de arrastar arquivo | 8px | 1px **tracejada** `data-1` | `data-1` lavado |
| Caixa de aviso | 8px | 1px da cor, esquerda 3px | a cor lavada |
| Área vazia | 8px | 1px **tracejada** `line` | `surface-2` |
| Bloco pequeno | 7px | 1px `line` | `surface` |
| Botão | 6px | 1px | ver abaixo |
| Faixa de confirmação | 6px | 1px `good` | `good` lavado |

**O tracejado quer dizer "ainda não tem nada aqui".** Área de arrastar arquivo e
área vazia são tracejadas; tudo que já tem conteúdo é contínuo.

### Botões

| Tipo | Fundo | Texto | Borda |
|---|---|---|---|
| Primário | `ink` | `surface` | nenhuma |
| Primário, mouse em cima | `data-1` | `surface` | nenhuma |
| Secundário | `surface` | `ink` | 1px `line` |

Tamanho: 14px, peso 600, espaçamento interno 9px por 17px.

**Um botão primário por tela.** Se dois competem, nenhum é o próximo passo.

### Espaçamento

Blocos dentro de uma seção: 18px. Entre seções: 26px. Margem da página: 28px no
topo, 26px nas laterais. Largura máxima do conteúdo: 1180px.

---

## 6. Padrões de tela

Coisas que já foram decididas e não precisam ser decididas de novo.

**Ler primeiro, ajustar depois.** A tela mostra o que entendeu do arquivo antes de
pedir qualquer configuração. Pedir separador e decimal antes de a pessoa ver o
arquivo é onde a maioria desiste. O painel de ajuste fica recolhido, abaixo da
confirmação e acima da tabela.

**O estado fica visível na barra lateral.** A pergunta "em que pé está o meu
trabalho" se responde sem rolar a página.

**Nada é escolhido por padrão quando a escolha tem consequência.** O tratamento do
output indesejável tem duas alternativas, as duas com problema documentado, e
nenhuma vem marcada. Escolher por omissão esconderia do usuário uma decisão que é
dele.

**O que não existe em teoria não aparece na tela.** BCC só com retornos variáveis,
CCR só com constantes. A tela reflete a teoria em vez de oferecer combinações que
não existem.

**Um número nunca aparece sozinho.** O índice de eficiência vem sempre acompanhado do modelo que
o produziu, porque o mesmo número quer dizer coisas opostas em modelos diferentes.

---

## 7. O que nunca fazer

- **Azul em botão em repouso.** Azul é dado.
- **A serifada em qualquer coisa que não seja o nome PANDEA.**
- **Cor sem significado.** Se não cabe na tabela da seção 3, é decoração.
- **Mensagem de erro que só aponta o problema.** Sempre dizer a saída.
- **Dois botões primários na mesma tela.**
- **Título maior que 26px.** A escala é apertada de propósito.
- **Regra de CSS para algo que o tema do Streamlit resolve.**
- **Mudar um valor aqui sem mudar em `.streamlit/config.toml`,** ou o contrário.

---

## 8. Ao acrescentar uma tela nova

1. Ela cabe nos tokens que já existem? Quase sempre sim.
2. Se precisa de uma cor nova, ela quer dizer o quê? Sem resposta, não é cor nova.
3. Qual é o único botão primário dela?
4. O que a barra lateral passa a mostrar?
5. Registre aqui o que decidiu, para a próxima pessoa não decidir de novo.

---

## 9. Um limite conhecido: qual "modo escuro"

Há dois interruptores de tema, e eles são independentes:

- o do **sistema operacional**, que o CSS lê com `prefers-color-scheme`
- o do **próprio Streamlit**, em Configurações e Aparência

Os tokens de `app/estilo.py` seguem o primeiro. O tema do Streamlit, que decide a
cor de fundo, os botões e as caixas de aviso, segue o segundo. Enquanto o usuário
deixa o Streamlit em "usar a configuração do sistema", que é o padrão, os dois
coincidem e não há problema. Quem escolher um tema fixo contra o do seu sistema
dessincroniza os dois, e as cores do CSS saem da paleta.

Na maioria dos lugares o efeito é uma cor fora de tom. No rótulo do botão primário
seria o texto sumindo, então essa regra usa `light-dark()`, que resolve pelo
`color-scheme` que o Streamlit escreve no contêiner do app a partir do tema
**ativo**. É o sinal certo, e acerta nas quatro combinações.

**Resolvido em 17/12/2026: os tokens também seguem o tema ativo.** Com o Windows
claro e o site escuro, a faixa "Nunca usou? Comece pelo exemplo." ficava com fundo
claro e texto branco. Agora `app/estilo.py` declara os tokens duas vezes: primeiro
pelo `prefers-color-scheme`, como reserva para navegador anterior a 2024, e depois,
dentro de `@supports`, com `light-dark()`. Conferido no navegador com o Windows
claro, nos dois temas do site, em Início, Dados, Como usar, Sobre e Referências:
nenhum texto com contraste abaixo de 3:1.

O caminho que parece óbvio e não serve é `st.context.theme.type`, do lado do
Python: a documentação do Streamlit avisa que ele erra justamente na primeira
carga da sessão e quando o usuário troca o tema no menu, que são os dois momentos
que importam (issue [#11920](https://github.com/streamlit/streamlit/issues/11920)).

---

## 10. A marca

O desenho, os arquivos e as regras de uso estão em
[`app/marca/LEIA-ME.md`](../app/marca/LEIA-ME.md). Aqui fica só o que a marca
impõe ao resto da tela.

**As quatro cores dela são fixas**, e não tokens: papel `#F7FAFC`, tinta
`#101E2B`, bambu `#B07C22`, nó `#F0E4CB`. É a única exceção do projeto à regra da
seção 2 de que tudo inverte junto, e ela é deliberada. A interface é tinta sobre
papel, e inverter os dois é o certo lá. A marca tem cor própria: invertida, o
panda vira um urso preto de mancha branca, que é o negativo de um panda e não um
panda.

Duas consequências, que já estão dentro do desenho e não precisam de CSS:

1. A orelha e a pata têm uma linha clara em volta. Sem ela, tinta sobre o fundo
   escuro some, e o bicho fica sem orelha no modo escuro.
2. O bambu não é nem o `brass` claro nem o escuro. É um meio termo, escolhido
   para passar em contraste nos dois fundos: 3,7:1 no claro e 5,1:1 no escuro.

**O símbolo não anda sozinho na tela.** No alto da barra lateral e na abertura da
página inicial ele entra à esquerda do nome. Sozinho, ele só aparece onde não cabe
texto: a aba do navegador, o avatar do repositório, e o canto da página quando
alguém recolhe a barra lateral.

**A assinatura fica no alto da barra lateral, acima do menu**, e é por causa dela
que o menu passou a ser desenhado pela tela. O widget de navegação do Streamlit
fica sempre no topo da barra lateral, venha ele antes ou depois no código, e o
único lugar acima dele é o `st.logo`, que tem 32px de altura: ali a sigla por
extenso sairia com 4px, e o texto ainda viraria imagem. Com
`st.navigation(position="hidden")`, o roteamento continua sendo do Streamlit e só
a lista de links mudou de mão, para `st.page_link`. O que se ganha é a ordem da
coluna; o que se paga é que a lista agora é nossa para manter.

**A serifada continua sendo só do nome.** A marca não muda a regra da seção 4: o
bicho não substitui a palavra PANDEA, ele acompanha.
