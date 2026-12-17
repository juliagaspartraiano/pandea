"""
estilo.py — o vocabulário visual da tela, em CSS
=================================================

Quase toda a aparência está em `.streamlit/config.toml`, e é lá que ela deve
continuar. Este arquivo cobre o que o tema do Streamlit não sabe fazer: os
desenhos próprios do PANDEA (a assinatura, o brasão, a faixa de convite, os
passos, as etiquetas de situação) e alguns ajustes de respiro.

A regra, e vale segui-la ao acrescentar qualquer coisa: **se o tema do
Streamlit consegue, é no tema.** Um valor no tema sobrevive a atualização do
Streamlit; uma regra de CSS colada por cima da estrutura interna dele quebra
quando essa estrutura muda, e quebra em silêncio.

Para estilizar um bloco específico, dê a ele uma chave
(`st.container(key="algo")`) e escreva a regra para `.st-key-algo`. É o jeito
que o próprio Streamlit oferece, e não depende de adivinhar nomes internos.

O vocabulário completo, com o nome e o papel de cada valor, está em
docs/design.md.
"""

from base64 import b64encode
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import streamlit as st


# Onde ficam os arquivos oficiais das marcas institucionais, com o LEIA-ME
# que registra de onde veio cada um e que regra do manual manda nele.
PASTA_DAS_MARCAS = Path(__file__).resolve().parent / "marcas"

# A nossa marca mora em pasta separada, no singular. A distinção não é
# capricho: em `marcas/` valem manuais de terceiro, e aqui valem as nossas
# regras, que estão em `marca/LEIA-ME.md`.
PASTA_DA_MARCA = Path(__file__).resolve().parent / "marca"

# Formatos aceitos para uma marca. Vetor primeiro, que é o que se pede a
# uma instituição; PNG entra porque nem toda uma publica a marca em vetor.
TIPOS_DE_MARCA = {
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


CSS = """
<style>
/* ==========================================================================
   Tokens do mockup.
   Os mesmos valores estão em .streamlit/config.toml; aqui aparecem de novo
   porque o CSS não consegue ler o tema. Mexeu num, mexa no outro.
   ========================================================================== */
:root {
  --p-surface:      #FFFFFF;
  --p-surface-2:    #F4F7FA;
  --p-surface-sunk: #E4EAF0;
  --p-ink:          #101E2B;
  --p-ink-2:        #4E6076;
  --p-ink-3:        #657892;
  --p-line:         #D3DCE5;
  --p-brass:        #8A5E14;
  --p-dado:         #1F6FA8;
  --p-dado-lavado:  #E3EDF5;
  --p-good:         #1F8A5F;
  --p-good-lavado:  #E1F0E9;
  --p-warm:         #C05F1E;
  --p-warm-lavado:  #F7E8DC;
  --p-mono: "Cascadia Mono", Consolas, "SF Mono", ui-monospace, "Roboto Mono", monospace;
  --p-serif: Georgia, "Iowan Old Style", "Palatino Linotype", "Times New Roman", serif;
}
@media (prefers-color-scheme: dark) {
  :root {
    --p-surface:      #111E2A;
    --p-surface-2:    #16242F;
    --p-surface-sunk: #0D1922;
    --p-ink:          #E9EFF5;
    --p-ink-2:        #A2B3C5;
    --p-ink-3:        #8496AA;
    --p-line:         #26343F;
    --p-brass:        #D4A659;
    --p-dado:         #027AC0;
    --p-dado-lavado:  #10293A;
    --p-good:         #36AD7B;
    --p-good-lavado:  #113026;
    --p-warm:         #B7591A;
    --p-warm-lavado:  #2E1D10;
  }
}

/* Os mesmos tokens, agora pelo tema que está mesmo ativo no site (17/12/2026).
   O bloco acima troca pelo tema do SISTEMA operacional, e o Streamlit tem o
   próprio seletor de tema, em Configurações e Aparência. Com o Windows claro
   e o site escuro, os fundos ficavam claros e o texto do Streamlit ficava
   branco: a faixa "Nunca usou? Comece pelo exemplo." não dava para ler.

   `light-dark()` resolve pelo `color-scheme`, que o Streamlit escreve no
   contêiner do app a partir do tema ativo (o mesmo sinal do rótulo do botão
   primário, mais abaixo). Navegador anterior a 2024 ignora este bloco e fica
   com o de cima. Mexeu numa cor aqui, mexa nas duas listas acima também. */
@supports (color: light-dark(#000000, #FFFFFF)) {
  :root {
    --p-surface:      light-dark(#FFFFFF, #111E2A);
    --p-surface-2:    light-dark(#F4F7FA, #16242F);
    --p-surface-sunk: light-dark(#E4EAF0, #0D1922);
    --p-ink:          light-dark(#101E2B, #E9EFF5);
    --p-ink-2:        light-dark(#4E6076, #A2B3C5);
    --p-ink-3:        light-dark(#657892, #8496AA);
    --p-line:         light-dark(#D3DCE5, #26343F);
    --p-brass:        light-dark(#8A5E14, #D4A659);
    --p-dado:         light-dark(#1F6FA8, #027AC0);
    --p-dado-lavado:  light-dark(#E3EDF5, #10293A);
    --p-good:         light-dark(#1F8A5F, #36AD7B);
    --p-good-lavado:  light-dark(#E1F0E9, #113026);
    --p-warm:         light-dark(#C05F1E, #B7591A);
    --p-warm-lavado:  light-dark(#F7E8DC, #2E1D10);
  }
}

/* ==========================================================================
   A assinatura da barra lateral, no alto de tudo: bicho, nome, fio e a sigla
   por extenso.

   Ela só pode ficar acima do menu porque o menu passou a ser desenhado por
   nós, e não pelo Streamlit, que põe a navegação dele sempre no topo. O
   porquê está em `principal.py`.

   O fio curto de latão, e não uma linha inteira: fio curto é assinatura,
   linha inteira seria separador.
   ========================================================================== */
.pandea-assinatura {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 18px;
}
.pandea-assinatura .simbolo {
  width: 60px; height: 60px; flex: none;
  display: block;
}
.pandea-assinatura b {
  display: block;
  font-family: var(--p-serif);
  font-size: 25px;
  font-weight: 700;
  letter-spacing: .015em;
  line-height: 1;
  color: var(--p-ink);
}
.pandea-assinatura .fio {
  height: 2px;
  width: 34px;
  background: var(--p-brass);
  margin: 9px 0 7px;
}
.pandea-assinatura span {
  display: block;
  font-size: 11px;
  line-height: 1.4;
  color: var(--p-ink-3);
}

/* A linha de olho: maiúsculas pequenas e espaçadas. */
.pandea-olho {
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: .14em;
  text-transform: uppercase;
  color: var(--p-ink-3);
  margin-bottom: 6px;
}

/* ==========================================================================
   A caixa de sugestões e feedback, no fim de "Sobre o projeto" e do
   Relatório. Fundo do bambu da marca clareado pela metade (#D8BE91), com
   borda no bambu cheio (#B07C22), a pedido de Julia em 09/11/2026: o bambu
   cheio ficou pesado demais como fundo.

   As cores são as fixas da marca, e não tokens, pelo mesmo motivo da marca:
   a caixa é da mesma cor nos dois modos. Texto em tinta (#101E2B) sobre esse
   fundo dá cerca de 9:1.
   O botão é tinta com letra no papel da marca, para ser a coisa mais escura
   da caixa e chamar o clique.
   ========================================================================== */
.pandea-sugestoes {
  background: #D8BE91;
  border: 1px solid #B07C22;
  color: #101E2B;
  border-radius: 10px;
  padding: 20px 24px;
  margin: 8px 0 16px;
}
.pandea-sugestoes .titulo {
  font-size: 18px;
  font-weight: 700;
  margin: 0 0 6px;
}
.pandea-sugestoes p {
  margin: 0 0 14px;
  font-size: 15px;
  line-height: 1.5;
}
.pandea-sugestoes .centro { text-align: center; }
.pandea-sugestoes a.botao,
.pandea-sugestoes a.botao:visited {
  display: inline-block;
  background: #101E2B;
  color: #F7FAFC !important;
  text-decoration: none !important;
  font-weight: 600;
  font-size: 15px;
  padding: 10px 18px;
  border-radius: 8px;
}
.pandea-sugestoes a.botao:hover { background: #22364A; }
.pandea-sugestoes .outro {
  margin-top: 10px;
  font-size: 13px;
}
.pandea-sugestoes .outro a,
.pandea-sugestoes .outro a:visited {
  color: #101E2B !important;
  font-weight: 600;
  text-decoration: underline !important;
}
.pandea-sugestoes a.botao:focus-visible {
  outline: 3px solid #101E2B;
  outline-offset: 2px;
}

/* O link de sugestões da barra lateral, logo abaixo do menu (pedido de Julia
   em 09/11/2026). Primeiro foi uma caixa cheia, como a das páginas, e ficou
   chamativa demais para a barra. Agora é só um contorno no bambu, sem fundo,
   com a letra no latão do sistema, que tem contraste nos dois modos. */
a.pandea-sugestoes-lateral,
a.pandea-sugestoes-lateral:visited {
  display: block;
  margin: 10px 0 4px;
  padding: 7px 12px;
  border: 1px solid #B07C22;
  border-radius: 8px;
  color: var(--p-brass) !important;
  text-decoration: none !important;
  font-size: 14px;
  font-weight: 600;
}
a.pandea-sugestoes-lateral:hover { background: rgba(176, 124, 34, 0.10); }

/* O rodapé da barra lateral: a filiação institucional. */
.pandea-rodape {
  font-size: 11px;
  line-height: 1.6;
  color: var(--p-ink-3);
}

/* ==========================================================================
   A abertura da página inicial.

   O símbolo fica na altura do nome mais a linha de baixo, que é a proporção
   registrada no LEIA-ME da marca. A folga em volta dele já vem dentro do
   próprio arquivo, e é por isso que aqui não há margem nenhuma somada.
   ========================================================================== */
.pandea-abertura .titulo {
  display: flex;
  align-items: center;
  gap: 14px;
}
.pandea-abertura .simbolo {
  width: 78px; height: 78px; flex: none;
  display: block;
}
.pandea-abertura .nome {
  font-family: var(--p-serif);
  font-size: 40px;
  font-weight: 700;
  letter-spacing: .01em;
  line-height: 1;
  color: var(--p-ink);
  margin: 8px 0 0;
}
.pandea-abertura .extenso {
  font-size: 14.5px;
  color: var(--p-ink-2);
  margin-top: 6px;
}
.pandea-abertura .fio {
  height: 2px;
  width: 34px;
  background: var(--p-brass);
  margin: 12px 0 10px;
}
.pandea-abertura .lede {
  font-size: 15px;
  line-height: 1.55;
  color: var(--p-ink-2);
  max-width: 62ch;
  margin: 0;
}

/* A abertura centralizada, desde 09/11/2026: o símbolo em cima, grande, e o
   nome embaixo, sem o quadro das instituições ao lado (foi para o fim da
   página). */
.pandea-abertura.centro {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 8px 0 4px;
}
/* 09/11/2026, pedido de Julia: abertura menor, símbolo colado no nome e a
   frase de abertura ocupando mais da largura. */
.pandea-abertura.centro .simbolo {
  width: 108px; height: 108px; flex: none;
  display: block;
}
.pandea-abertura.centro .nome {
  font-family: var(--p-serif);
  font-size: 46px;
  font-weight: 700;
  letter-spacing: .01em;
  line-height: 1;
  color: var(--p-ink);
  margin: -6px 0 0;
}
.pandea-abertura.centro .extenso { font-size: 16px; margin-top: 6px; }
.pandea-abertura.centro .fio { width: 48px; margin: 12px auto 12px; }
.pandea-abertura.centro .lede { font-size: 16px; max-width: 110ch; }

/* ==========================================================================
   O brasão: as marcas institucionais.

   Dois estados por quadro. Com o arquivo oficial em app/marcas/, sai a marca
   de verdade sobre uma placa branca; sem ele, sai o quadro tracejado com a
   sigla, que é reserva declarada e não substituto desenhado por nós.

   A placa branca não é enfeite. O manual da UFF sanciona a assinatura em
   preto ou em Azul UFF, e não tem versão branca da vertical. Recolorir seria
   alterar a marca, e azul sobre o fundo quase preto do modo escuro não teria
   contraste. Dar à marca o próprio campo branco resolve os dois de uma vez, e
   é o que o manual espera: a marca sobre fundo claro, como foi desenhada.
   ========================================================================== */
.pandea-brasao {
  border: 1px solid var(--p-line);
  border-radius: 7px;
  padding: 18px 20px;
  background: var(--p-surface-2);
  display: flex;
  flex-direction: column;
  gap: 16px;
}
/* Duas colunas iguais: em cima as instituições, embaixo orientação e aluna,
   alinhadas com elas. Em tela estreita vira uma coluna só. */
.pandea-brasao .grade {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px 28px;
}
@media (max-width: 640px) {
  .pandea-brasao .grade { grid-template-columns: 1fr; }
}
.pandea-brasao .rotulo {
  display: block;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: .12em;
  text-transform: uppercase;
  color: var(--p-ink-3);
  margin-bottom: 2px;
}
.pandea-brasao .linha { display: flex; align-items: center; gap: 14px; }
.pandea-brasao .marca {
  width: 76px; height: 76px; flex: none;
  border-radius: 5px;
  display: grid; place-items: center;
}
.pandea-brasao .marca.reservada {
  border: 1px dashed var(--p-brass);
  font-family: var(--p-serif);
  font-size: 14px; font-weight: 700;
  color: var(--p-brass);
}
.pandea-brasao .marca.oficial {
  background: #FFFFFF;
  padding: 6px;
}
/* Cabe em 64x64, o miolo da placa, seja a marca alta ou deitada: limitar os
   dois lados e nao fixar nenhum e o que faz uma assinatura vertical e uma
   horizontal conviverem no mesmo quadro sem estourar a borda. A vertical da
   UFF sai com 62px de largura, acima do minimo de 1,5 cm que o manual dela
   permite, que da cerca de 57px. */
.pandea-brasao .marca.oficial img {
  display: block;
  max-width: 64px; max-height: 64px;
  width: auto; height: auto;
}
.pandea-brasao .txt { font-size: 13px; line-height: 1.45; color: var(--p-ink-2); }
.pandea-brasao .txt b {
  display: block; font-size: 15px; color: var(--p-ink); font-weight: 600;
}
.pandea-brasao .pe {
  border-top: 1px solid var(--p-line);
  padding-top: 14px;
  margin: 0;
  font-size: 14px;
  color: var(--p-ink);
}

/* ==========================================================================
   A faixa de convite: o exemplo pronto.
   É o único bloco da tela inicial com fundo azul, porque é o único convite.
   Se outro bloco ganhar a mesma cor, este deixa de chamar atenção.
   ========================================================================== */
.st-key-faixa_convite {
  border: 1px solid var(--p-dado);
  background: var(--p-dado-lavado);
  border-radius: 8px;
  padding: 16px 20px;
}
.st-key-faixa_convite h3 { margin: 0 0 4px; }

/* ==========================================================================
   Os três passos.
   ========================================================================== */
.pandea-passo {
  border: 1px solid var(--p-line);
  border-radius: 7px;
  padding: 15px 16px;
  background: var(--p-surface);
  height: 100%;
}
.pandea-passo .n {
  font-family: var(--p-mono);
  font-size: 11px;
  font-weight: 700;
  color: var(--p-brass);
  letter-spacing: .08em;
}
.pandea-passo h4 {
  font-size: 13.5px; font-weight: 600; color: var(--p-ink);
  margin: 6px 0 6px;
}
.pandea-passo p {
  font-size: 12.5px; line-height: 1.5; color: var(--p-ink-2); margin: 0;
}

/* ==========================================================================
   Os cartões de modelo, na página 2.
   Três lado a lado, o escolhido em azul de dado. O azul aqui não é decoração:
   é a mesma cor que a tela usa para dizer "isto é o dado em questão".

   O realce do escolhido não está nesta folha: ele é emitido a cada desenho da
   página, porque só o Python sabe qual está escolhido. Ver cartao_modelo.
   ========================================================================== */
.pandea-modelo {
  border: 1px solid var(--p-line);
  border-radius: 8px;
  padding: 14px 16px 12px;
  background: var(--p-surface);
  height: 100%;
}
.pandea-modelo h4 {
  font-size: 15px; font-weight: 600; color: var(--p-ink);
  margin: 0 0 2px;
}
.pandea-modelo .desc {
  font-size: 12px; color: var(--p-ink-3); margin: 0 0 10px;
}
.pandea-modelo .ficha {
  display: grid; gap: 5px; margin: 0;
  border-top: 1px solid var(--p-line); padding-top: 9px;
}
.pandea-modelo .ficha .par {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  font-size: 12px;
}
.pandea-modelo .ficha .rot { color: var(--p-ink-3); }
.pandea-modelo .ficha .val { color: var(--p-ink-2); text-align: right; }

/* ==========================================================================
   Etiquetas de situação, na tabela de validação.
   ========================================================================== */
.pandea-etiqueta {
  display: inline-flex; align-items: center; gap: 5px;
  font-size: 11px; font-weight: 600;
  border-radius: 999px; padding: 2px 9px; white-space: nowrap;
}
.pandea-etiqueta i {
  width: 7px; height: 7px; border-radius: 50%;
  background: currentColor; flex: none;
}
.pandea-etiqueta.conferido { color: var(--p-good); background: var(--p-good-lavado); }
.pandea-etiqueta.andamento { color: var(--p-warm); background: var(--p-warm-lavado); }
.pandea-etiqueta.parado    { color: var(--p-ink-3); background: var(--p-surface-sunk); }

/* A tabela de validação, escrita à mão para caber as etiquetas. */
.pandea-tabela { width: 100%; border-collapse: collapse; font-size: 12.5px; }
.pandea-tabela thead th {
  background: var(--p-surface-2);
  font-size: 10.5px; font-weight: 700;
  letter-spacing: .07em; text-transform: uppercase;
  color: var(--p-ink-3);
  text-align: left; padding: 8px 11px;
  border-bottom: 1px solid var(--p-line);
}
.pandea-tabela td {
  padding: 9px 11px;
  border-bottom: 1px solid var(--p-line);
  color: var(--p-ink-2);
}
.pandea-tabela tbody tr:last-child td { border-bottom: none; }
.pandea-tabela .num {
  text-align: right;
  font-family: var(--p-mono);
  font-variant-numeric: tabular-nums;
}
.pandea-moldura {
  overflow-x: auto;
  border: 1px solid var(--p-line);
  border-radius: 6px;
}

/* ==========================================================================
   O rótulo do botão primário.
   O tema já diz de que cor é o FUNDO do botão: a tinta, que no modo escuro é
   clara. O que falta no tema é a cor do RÓTULO. O Streamlit a fixa em branco
   dentro do próprio código, e nenhum valor de config.toml alcança essa linha:
   no modo escuro isso punha branco sobre tinta clara, contraste de 1,1:1, e o
   rótulo praticamente sumia.

   O rótulo é sempre a SUPERFÍCIE, que é o oposto da tinta: branco sobre tinta
   escura no modo claro, tinta escura sobre superfície clara no modo escuro.

   Os dois valores estão escritos à mão aqui em vez de virem de --p-surface, e
   é de propósito. Os tokens lá em cima trocam por `prefers-color-scheme`, que
   é o tema do SISTEMA operacional. O Streamlit tem o próprio seletor de tema,
   em Configurações e Aparência, e quem escolher um contra o outro dessincroniza
   os dois. Nos outros lugares isso dá uma cor fora de tom; aqui daria o rótulo
   sumindo de novo, e nas duas direções.

   `light-dark()` resolve pelo `color-scheme`, que o Streamlit escreve no
   contêiner do app a partir do tema que está mesmo ativo. É o único sinal
   disponível na tela que acerta nas quatro combinações. A primeira declaração
   é a reserva, para navegador anterior a 2024, que ignora a segunda e fica com
   o comportamento antigo, o do sistema operacional.

   O estado desabilitado fica de fora de propósito. A regra do Streamlit para
   ele é mais específica que esta e continua valendo, que é o desejado: os três
   "Calcular" e o "Baixar PDF" precisam continuar parecendo desligados.
   ========================================================================== */
[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-primaryFormSubmit"] {
  color: var(--p-surface);
  color: light-dark(#FFFFFF, #111E2A);
}

/* As etiquetas de uma seleção múltipla, como a "Orientação" da DDF
   (17/12/2026). Mesmo caso do botão primário: o fundo da etiqueta é a cor
   primária do tema, que no modo escuro é a tinta clara, e o Streamlit fixa o
   texto em branco. O nome da variável escolhida sumia. `[data-tag]` é o
   atributo que o componente de seleção põe em cada etiqueta, e o X de
   remover usa `currentColor`, então acompanha. */
[data-testid="stMultiSelect"] [data-tag] {
  color: var(--p-surface);
  color: light-dark(#FFFFFF, #111E2A);
}
[data-testid="stMultiSelect"] [data-tag] span {
  color: inherit;
}

/* O sinal de marcado das caixas de marcar, como as de "O que entra no
   relatório" (17/12/2026). Mesmo caso: a caixa marcada é preenchida com a cor
   primária, clara no modo escuro, e o traço do sinal vem fixo em branco. No
   modo escuro não dava para ver o que estava marcado. */
[data-testid="stCheckbox"] label svg {
  stroke: var(--p-surface);
  stroke: light-dark(#FFFFFF, #111E2A);
}

/* ==========================================================================
   A área de arrastar arquivo.
   Tracejada em azul sobre azul lavado. O tracejado quer dizer "ainda não tem
   nada aqui", e é o mesmo sinal usado na área vazia.
   ========================================================================== */
[data-testid="stFileUploaderDropzone"] {
  border: 1px dashed var(--p-dado);
  background: var(--p-dado-lavado);
  border-radius: 8px;
  padding: 26px 22px;
}

/* ==========================================================================
   Respiro.
   O mockup separa blocos por 18px e seções por 26px. O padrão do Streamlit é
   mais apertado, e num documento denso a diferença é entre ler e escanear.
   ========================================================================== */
/* ==========================================================================
   A barra de ferramentas das tabelas.
   O Streamlit põe sobre cada st.dataframe quatro ícones (mostrar colunas,
   baixar CSV, buscar, tela cheia). As tabelas do PANDEA são curtas e o
   relatório já entrega os dados, então os ícones saem.
   ========================================================================== */
[data-testid="stElementContainer"]:has([data-testid="stDataFrame"]) [data-testid="stElementToolbar"] {
  display: none;
}

[data-testid="stVerticalBlock"] { gap: .85rem; }
h2 { margin-top: .4rem; }
hr { margin: 1.4rem 0; }

/* ==========================================================================
   O estado vazio: "ainda não há nada aqui".
   Tracejado, como a área de arrastar arquivo, porque os dois dizem a mesma
   coisa. É o sinal que o guia de design reserva para lugar ainda sem conteúdo.
   ========================================================================== */
.pandea-vazio {
  border: 1px dashed var(--p-line);
  border-radius: 8px;
  padding: 34px 26px;
  text-align: center;
  background: var(--p-surface-2);
}
.pandea-vazio h3 { font-size: 15px; font-weight: 600; color: var(--p-ink); margin: 0 0 6px; }
.pandea-vazio p {
  font-size: 13px; color: var(--p-ink-2);
  max-width: 46ch; margin: 0 auto;
}

/* ==========================================================================
   O esboço de um bloco que ainda vai existir.
   Tracejado e apagado: mostra o lugar e o que vai nele, sem fingir conteúdo.
   Números inventados aqui seriam pior que espaço vazio, porque alguém
   acabaria lendo como resultado.
   ========================================================================== */
.pandea-esboco {
  border: 1px dashed var(--p-line);
  border-radius: 7px;
  padding: 14px 16px;
  background: var(--p-surface-2);
  height: 100%;
}
.pandea-esboco .rot {
  font-size: 10.5px; font-weight: 700; letter-spacing: .08em;
  text-transform: uppercase; color: var(--p-ink-3);
}
.pandea-esboco h4 {
  font-size: 13.5px; font-weight: 600; color: var(--p-ink-2); margin: 5px 0 5px;
}
.pandea-esboco p {
  font-size: 12.5px; line-height: 1.5; color: var(--p-ink-3); margin: 0;
}
/* As barras cinzentas que representam linhas de um conteúdo por vir. */
.pandea-esboco .barra {
  height: 9px; border-radius: 3px;
  background: var(--p-surface-sunk);
  margin-top: 7px;
}
.pandea-esboco .barra.curta { width: 55%; }

/* ==========================================================================
   O cartão de etapa seguinte: o que está fora do escopo deste semestre.
   Borda tracejada em tinta apagada, para não competir com o conteúdo real.
   ========================================================================== */
.pandea-adiante {
  border: 1px dashed var(--p-ink-3);
  border-radius: 7px;
  padding: 14px 16px;
  background: var(--p-surface-2);
}
.pandea-adiante .rot {
  font-size: 10.5px; font-weight: 700; letter-spacing: .14em;
  text-transform: uppercase; color: var(--p-ink-3);
}
.pandea-adiante p {
  font-size: 12.5px; line-height: 1.5; color: var(--p-ink-2); margin: 5px 0 0;
}
</style>
"""



def aplicar():
    """Injeta o CSS. Chamada uma vez, no começo da montagem da tela."""
    st.markdown(CSS, unsafe_allow_html=True)


# ===========================================================================
# Peças reaproveitáveis
# ===========================================================================

@lru_cache(maxsize=None)
def simbolo(alternativo: str = "") -> str:
    """
    O panda no bambu, embutido em `data:`, para ficar ao lado do nome.

    Mesmo caminho da `marca()` institucional, e pelo mesmo motivo: sai junto
    com o HTML, sem depender de `enableStaticServing` nem do endereço em que a
    tela está publicada.

    O texto alternativo é vazio por padrão, e isso é de propósito. Onde o
    símbolo aparece, o nome PANDEA está escrito ao lado, em texto de verdade.
    Um leitor de tela que anunciasse os dois leria a mesma coisa duas vezes.

    Sem o arquivo, devolve string vazia: o nome sozinho continua sendo a
    assinatura, e um quadro vazio no lugar do bicho seria pior que nada.
    """
    caminho = PASTA_DA_MARCA / "pandea-simbolo.svg"
    try:
        dados = b64encode(caminho.read_bytes()).decode("ascii")
    except OSError:
        return ""
    return (
        f'<img class="simbolo" src="data:image/svg+xml;base64,{dados}" '
        f'alt="{alternativo}">'
    )


def assinatura():
    """
    A assinatura no alto da barra lateral: bicho, nome, fio e o por extenso.

    Fica acima do menu, e isso só é possível porque o menu passou a ser
    desenhado por nós. O `st.logo`, que é o slot do Streamlit acima da
    navegação, não servia: tem 32px de altura, onde a sigla por extenso sairia
    com 4px e o texto ainda viraria imagem.
    """
    st.markdown(
        '<div class="pandea-assinatura">'
        f"{simbolo()}"
        '<div class="texto">'
        "<b>PANDEA</b>"
        '<div class="fio"></div>'
        "<span>Plataforma Aberta<br>de Análise DEA</span>"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )


@lru_cache(maxsize=None)
def marca(arquivo: str, sigla: str, nome: str) -> str:
    """
    O quadro de uma marca institucional, no brasão da página inicial.

    Com o arquivo oficial em `app/marcas/`, devolve a marca sobre placa branca.
    Sem ele, devolve o quadro tracejado com a sigla. A reserva tracejada é
    declarada de propósito: marca institucional entra em arquivo oficial, com
    as regras de uso da instituição, e um desenho parecido feito por nós seria
    pior que um espaço vazio.

    O SVG vai embutido em `data:`, e não servido como arquivo estático, para
    não depender de `enableStaticServing` nem do endereço em que a tela está
    publicada. Sai de uma vez com o resto do HTML, e o `lru_cache` evita reler
    e recodificar o arquivo a cada redesenho da página.

    `nome` vira o texto alternativo, que é o que um leitor de tela anuncia.
    """
    caminho = PASTA_DAS_MARCAS / arquivo
    try:
        dados = b64encode(caminho.read_bytes()).decode("ascii")
    except OSError:
        return f'<div class="marca reservada">{sigla}</div>'

    # Nem toda instituição publica a marca em vetor. O tipo sai da extensão
    # para que trocar o arquivo por um de outro formato não exija mexer aqui.
    tipo = TIPOS_DE_MARCA.get(caminho.suffix.lower())
    if tipo is None:
        return f'<div class="marca reservada">{sigla}</div>'

    return (
        '<div class="marca oficial">'
        f'<img src="data:{tipo};base64,{dados}" alt="{nome}">'
        "</div>"
    )


def olho(texto: str):
    """A linha de olho acima de um título."""
    st.markdown(f'<div class="pandea-olho">{texto}</div>', unsafe_allow_html=True)


# Para onde vão as sugestões e os feedbacks de quem usa o site. Decisão de
# Julia em 09/11/2026: link de e-mail, e não formulário, enquanto o público for
# pequeno; o formulário volta à mesa se aparecer spam, se quase ninguém
# escrever ou quando o repositório abrir. O endereço mora só aqui, e a barra
# lateral e a página "Sobre o projeto" o importam.
EMAIL_DE_SUGESTOES = "juliatraiano@id.uff.br"
ASSUNTO_DAS_SUGESTOES = "PANDEA: sugestão"


def _gmail_de_sugestoes():
    """
    O endereço que abre o Gmail já na tela de escrever, com destinatário e
    assunto preenchidos.

    O botão era um link `mailto:`, e Julia viu em 09/11/2026 que ele só abria
    uma aba em branco: `mailto:` depende de um programa de e-mail configurado
    no computador, e quem usa e-mail só pelo navegador não tem. O Gmail pelo
    navegador é o caso mais comum (o e-mail da UFF também é Google), e quem
    usa outro serviço tem o endereço escrito logo abaixo do botão.
    """
    return (
        "https://mail.google.com/mail/?view=cm&fs=1"
        f"&to={EMAIL_DE_SUGESTOES}&su={quote(ASSUNTO_DAS_SUGESTOES)}"
    )


# Abre o Gmail numa janela pequena, por cima do site, e não numa aba cheia
# (pedido de Julia em 09/11/2026: a aba inteira era "uma janelona"). O link
# continua com o endereço do Gmail e target="_blank": se o JavaScript não
# rodar, ou se o navegador barrar a janela, abre a aba como antes.
_SCRIPT_DA_JANELA = """
<script>
(function () {
  // No celular, o Gmail pelo navegador não abre a tela de escrever, e quem
  // abre o e-mail é o aplicativo. Lá o mailto: é o que funciona, porque o
  // telefone sempre tem um aplicativo de e-mail (visto por Julia em 09/11).
  var celular = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
  document.querySelectorAll("a.pandea-gmail").forEach(function (link) {
    if (link.dataset.janela) return;
    link.dataset.janela = "1";
    if (celular) {
      link.href = link.dataset.mailto;
      link.removeAttribute("target");
      return;
    }
    link.addEventListener("click", function (evento) {
      var largura = 640, altura = 680;
      var esquerda = Math.max(0, (window.screen.width - largura) / 2);
      var topo = Math.max(0, (window.screen.height - altura) / 2);
      var janela = window.open(
        link.href, "pandea_sugestao",
        "width=" + largura + ",height=" + altura +
        ",left=" + esquerda + ",top=" + topo
      );
      if (janela) { evento.preventDefault(); janela.focus(); }
    });
  });
})();
</script>
"""


def _html_com_janela(html):
    """Põe o HTML na tela junto com o script que abre a janela pequena."""
    st.html(html + _SCRIPT_DA_JANELA, unsafe_allow_javascript=True)


def convite_de_sugestoes():
    """
    A caixa "Sugestões e feedback": título, frase, botão e endereço.

    Aparece no fim de "Sobre o projeto" e no fim do Relatório, que é onde a
    pessoa termina de usar a ferramenta (pedido de Julia em 09/11/2026). Mora
    aqui para que os dois lugares digam a mesma frase.

    O botão é um link com cara de botão, e não um `st.button`: o botão do
    Streamlit roda código no servidor, e o que precisa abrir é o e-mail de
    quem está usando. Ele abre o Gmail em outra aba; embaixo, o endereço fica
    escrito, com o `mailto:` para quem tem programa de e-mail.
    """
    assunto = quote(ASSUNTO_DAS_SUGESTOES)
    _html_com_janela(
        '<div class="pandea-sugestoes">'
        '<div class="titulo">Sugestões e feedback</div>'
        "<p>Sentiu falta de algo ou tem uma ideia para a ferramenta?</p>"
        '<div class="centro">'
        f'<a class="botao pandea-gmail" href="{_gmail_de_sugestoes()}" target="_blank" '
        f'data-mailto="mailto:{EMAIL_DE_SUGESTOES}?subject={assunto}" '
        'rel="noopener">Escrever pelo Gmail</a>'
        '<div class="outro">Usa outro e-mail? Escreva para '
        f'<a href="mailto:{EMAIL_DE_SUGESTOES}?subject={assunto}">'
        f"{EMAIL_DE_SUGESTOES}</a></div>"
        "</div></div>"
    )


def sugestoes_lateral():
    """
    O link de sugestões da barra lateral, logo abaixo do menu, com contorno.

    Substitui o link que ficava no rodapé (pedido de Julia em 09/11/2026):
    lá embaixo, em letra de 11 px, ninguém via. Abre o Gmail, pelo mesmo
    motivo do botão de `convite_de_sugestoes`.
    """
    _html_com_janela(
        f'<a class="pandea-sugestoes-lateral pandea-gmail" '
        f'href="{_gmail_de_sugestoes()}" target="_blank" rel="noopener" '
        f'data-mailto="mailto:{EMAIL_DE_SUGESTOES}?subject='
        f'{quote(ASSUNTO_DAS_SUGESTOES)}" '
        f'title="Abre o Gmail para escrever a {EMAIL_DE_SUGESTOES}">'
        "✉ Sugestões e feedback</a>"
    )


def rodape_lateral():
    """
    A filiação institucional, no pé da barra lateral.

    Aqui havia um link "Código no GitHub". Ele saiu em 05/09/2026: o
    repositório é privado, e o link devolvia 404 para quem entrasse pela tela
    pública. Ficou a frase sem link, que diz a mesma coisa e não promete uma
    porta que não abre. O link volta quando o repositório abrir, o que é a
    mesma ocasião em que a licença precisa estar escolhida.
    """
    st.markdown(
        '<div class="pandea-rodape">'
        "Universidade Federal Fluminense<br>"
        "Engenharia de Produção<br>"
        "Apoio: CNPq<br>"
        "Código aberto na publicação do trabalho"
        "</div>",
        unsafe_allow_html=True,
    )


def aviso_legivel(aviso: str) -> str:
    """
    Tira de um aviso da biblioteca a formatação que era para o terminal.

    A biblioteca escreve os avisos para serem impressos numa janela de
    terminal: começam com um travessão de lista e continuam em linhas
    indentadas. Na tela quem faz a lista é o próprio Markdown, e a indentação
    vira bloco de código sem querer. Aqui o texto volta a ser texto.

    Está em estilo.py, e não em quem mostra, porque duas páginas mostram
    avisos: a de dados, antes de calcular, e a de resultados, depois. As duas
    precisam limpar igual, senão o mesmo aviso aparece de dois jeitos.
    """
    linhas = [linha.strip() for linha in aviso.splitlines()]
    texto = " ".join(linha for linha in linhas if linha)
    if texto.startswith("- "):
        texto = texto[2:]
    return texto


def cartao_modelo(sigla, descricao, linhas, escolhido=False) -> str:
    """
    O cartão de um modelo, como no mockup: sigla, autores e uma ficha de três
    linhas.

    `linhas` é uma lista de pares (rótulo, valor). O valor pode ser HTML, o que
    permite passar uma etiqueta de situação pronta.

    Devolve o HTML do cartão. Quem marca qual está escolhido é
    `realce_do_modelo`, abaixo, porque essa informação muda a cada clique e a
    folha de estilo é escrita uma vez só.
    """
    ficha = "".join(
        f'<div class="par"><span class="rot">{rotulo}</span>'
        f'<span class="val">{valor}</span></div>'
        for rotulo, valor in linhas
    )
    classe = "pandea-modelo escolhido" if escolhido else "pandea-modelo"
    return (
        f'<div class="{classe}">'
        f"<h4>{sigla}</h4>"
        f'<p class="desc">{descricao}</p>'
        f'<div class="ficha">{ficha}</div>'
        f"</div>"
    )


def realce_do_modelo(chave_do_cartao: str):
    """
    Pinta de azul o cartão do modelo escolhido, e só ele.

    Precisa ser emitido a cada desenho da página, porque qual cartão está
    escolhido é coisa que muda a cada clique, e o CSS de `aplicar()` é enviado
    uma vez só. O seletor aponta para a classe que o próprio Streamlit dá ao
    contêiner a partir da `key`, que é comportamento documentado dele, e não
    estrutura interna.
    """
    st.markdown(
        f"""<style>
        .st-key-{chave_do_cartao} .pandea-modelo {{
          border-color: var(--p-dado);
          background: var(--p-dado-lavado);
          box-shadow: inset 0 0 0 1px var(--p-dado);
        }}
        </style>""",
        unsafe_allow_html=True,
    )


def etiqueta(texto: str, situacao: str) -> str:
    """
    Uma etiqueta de situação, para a tabela de validação.

    situacao: "conferido", "andamento" ou "parado".
    Devolve HTML, para ser embutido dentro de uma tabela.
    """
    return f'<span class="pandea-etiqueta {situacao}"><i></i>{texto}</span>'


def pagina_em_construcao(numero, titulo, descricao, quando):
    """
    O desenho das páginas que ainda não existem.

    Elas ficam visíveis de propósito. Uma ferramenta que esconde para onde vai
    obriga quem a avalia a acreditar na promessa; mostrando o lugar vazio, com
    a data ao lado, a promessa fica conferível.
    """
    olho(f"Página {numero}")
    st.title(titulo)
    st.markdown(descricao)
    st.divider()
    st.info(f"**Ainda não existe.** {quando}", icon="🚧")


def aviso_em_desenvolvimento(quando: str, ja_decidido: str = ""):
    """
    A tarja que abre uma página que ainda não está pronta.

    Fica no alto, antes de qualquer coisa, porque quem chega precisa saber o
    que está vendo antes de tentar usar. E diz **quando** chega, com a
    quinzena do cronograma: "em desenvolvimento" sem data é promessa vaga.
    """
    texto = f"**Página em desenvolvimento.** {quando}"
    if ja_decidido:
        texto += f"\n\n{ja_decidido}"
    st.warning(texto, icon="🚧")


def estado_vazio(titulo: str, explicacao: str):
    """O bloco tracejado de "ainda não há nada aqui"."""
    st.markdown(
        f'<div class="pandea-vazio"><h3>{titulo}</h3><p>{explicacao}</p></div>',
        unsafe_allow_html=True,
    )


def esboco(rotulo: str, titulo: str, texto: str, barras: int = 0) -> str:
    """
    O desenho de um bloco que ainda vai existir.

    Devolve HTML. Mostra o lugar e o que vai nele, sem inventar conteúdo:
    números falsos aqui seriam pior que espaço vazio, porque alguém acabaria
    lendo como resultado.
    """
    linhas = ""
    for i in range(barras):
        classe = "barra curta" if i == barras - 1 else "barra"
        linhas += f'<div class="{classe}"></div>'
    return (
        f'<div class="pandea-esboco">'
        f'<div class="rot">{rotulo}</div>'
        f"<h4>{titulo}</h4><p>{texto}</p>{linhas}</div>"
    )


def cartao_adiante(texto: str):
    """O cartão de "etapa seguinte": o que está fora do escopo deste semestre."""
    st.markdown(
        f'<div class="pandea-adiante"><div class="rot">Etapa seguinte</div>'
        f"<p>{texto}</p></div>",
        unsafe_allow_html=True,
    )
