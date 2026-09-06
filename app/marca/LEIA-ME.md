# A marca do PANDEA

Esta pasta guarda a marca **do projeto**. As marcas **das instituições** (UFF e
CNPq) ficam em [`../marcas/`](../marcas/), ao lado, e obedecem a manual de
terceiro. Aqui, as regras são nossas, e estão escritas abaixo.

O desenho foi aprovado em 06/09/2026, depois de seis rodadas.

---

## O que o desenho diz

Um panda apoiado num bambu inclinado. **O bambu é a fronteira de eficiência**,
e essa é a única razão de ele ser inclinado em vez de vertical, como bambu de
desenho costuma ser.

**Os dois nós do caule caem exatamente nos vértices da fronteira**, onde ela
muda de inclinação. É a peça que tira a marca do trocadilho: o nome lembra
panda, mas o desenho descreve o método. Se alguém perguntar por que um panda
numa ferramenta de eficiência, a resposta é essa, e não a piada.

O caule sai do quadro nos dois lados de propósito: a fronteira continua para
fora da moldura.

---

## Os arquivos

| Arquivo | Onde usar |
|---|---|
| `pandea-simbolo.svg` | O símbolo no quadro cheio, com folga em volta. É o que entra dentro da página, onde o espaço em volta quem dá é o layout. |
| `pandea-icone.svg` | O mesmo desenho mais perto, no recorte de ícone. É a origem dos PNG. |
| `pandea-512.png` | Avatar do repositório, imagem de compartilhamento. |
| `pandea-180.png` | Ícone de tela de celular (`apple-touch-icon`). |
| `pandea-32.png` | Aba do navegador em tela comum. |
| `pandea-16.png` | Aba do navegador em tela antiga, favoritos. |
| `pandea-horizontal.svg` | O bloco com o nome, para fundo claro. Cabeçalho, capa, rodapé de slide. |
| `pandea-horizontal-claro.svg` | O mesmo bloco com o nome em letra clara, para fundo escuro. |
| `pandea-topo.svg` | O bloco compacto, só bicho e nome, para o alto da barra lateral. |
| `marca.py` | O desenho em si, e o gerador de todos os arquivos acima. |

**Por que dois quadros.** Numa aba de navegador o quadrado tem 16 px e não há
layout nenhum. A folga do quadro cheio come um quarto da largura e a cabeça
vira um borrão cinza. O recorte de ícone não muda uma curva: só aproxima.

**Por que existe o bloco compacto.** O alto da barra lateral, acima do menu, é um
slot do próprio Streamlit (`st.logo`) com **32px de altura, no máximo**. Ali cabem
o bicho e o nome; a sigla por extenso sairia com 4px e por isso fica abaixo do
menu, em texto. É também o único arquivo da marca com CSS dentro: o nome muda de
cor entre os modos, e como o Streamlit mostra o logo dentro de uma tag `img`,
nenhuma regra da página alcança o desenho. A consulta de mídia mora no arquivo, e
responde ao tema do sistema, não ao menu do Streamlit.

**Por que três desenhos e não um reduzido.** Abaixo de 64 px o detalhe some
antes de ajudar. Em 32 px caem o brilho do olho e a boca. Em 16 px caem também
a pupila, os nós e as patas, e a mancha engorda um pouco, porque a curva fina
desaparece na grade de pixels. Reduzir a versão cheia para 16 px empasta tudo
num cinza só, e foi o que aconteceu na primeira tentativa.

---

## As quatro cores

| Nome | Valor | Onde |
|---|---|---|
| Papel | `#F7FAFC` | a cara, o branco do olho, a linha em volta da orelha e da pata |
| Tinta | `#101E2B` | a mancha, a orelha, a pata, o focinho |
| Bambu | `#B07C22` | o caule |
| Nó | `#F0E4CB` | os nós do caule |

**Estas quatro cores são fixas, e não seguem o tema.** É a única exceção do
projeto à regra de `docs/design.md` de que tudo inverte junto, e ela é
deliberada: a interface é tinta sobre papel, e inverter os dois é o certo lá;
a marca tem cor própria, e panda de mancha branca em cabeça preta não é panda.

Duas consequências, que já estão no desenho:

1. **A orelha e a pata têm uma linha clara em volta.** Sem ela, tinta sobre
   fundo escuro some, e o bicho fica sem orelha no modo escuro.
2. **O bambu não é nem o latão claro nem o escuro do sistema.** É um meio
   termo, escolhido para passar em contraste nos dois fundos: 3,7:1 sobre o
   fundo claro e 5,1:1 sobre o escuro.

---

## Regras de uso

- **Tamanho mínimo:** 16 px de lado para o símbolo, e aí use o `pandea-16.png`,
  não uma redução do arquivo grande. Para o bloco horizontal, 120 px de largura.
- **Folga em volta:** metade da altura de uma orelha, em qualquer lado.
- **Ao lado das marcas institucionais**, entra o bloco horizontal, nunca o
  símbolo sozinho. O bicho sozinho, sem o nome, é para aba, avatar e README.
- **Não recolorir.** O bambu não vira verde, e o panda não vira monocromático
  para combinar com um slide.
- **Não deitar, espelhar nem inclinar.** O caule já tem a inclinação que
  significa alguma coisa; girar a marca é mentir sobre a fronteira.
- **Não colocar sobre foto nem sobre fundo de cor média.** A cara é quase
  branca e a mancha é quase preta: em fundo cinza as duas perdem contraste ao
  mesmo tempo.

---

## Regerar os arquivos

Mexeu no desenho, rode daqui:

```
python app/marca/marca.py
```

Todos os arquivos da pasta são regravados de uma vez. É por isso que a
geometria mora num lugar só: manter o mesmo desenho copiado em oito arquivos é
como as versões começam a divergir.

**Uma ressalva sobre o bloco horizontal.** Ele leva o nome em texto de verdade,
e não em curva, então depende de a serifada estar instalada em quem abre. Isso
é proposital: texto continua sendo texto, dá para copiar e para ler em leitor
de tela. Para gráfica, ou para qualquer lugar sem Georgia, gerar um PNG a
partir dele numa máquina que tenha.
