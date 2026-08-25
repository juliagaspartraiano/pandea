"""
resultados.py — a página 3, em desenvolvimento
==============================================

Segue a página 3 do mockup aprovado em 21/08/2026, mas em esboço: a estrutura
está montada e cada bloco diz o que vai conter, sem nenhum número.

**Por que não há números de exemplo aqui.** O mockup podia mostrar valores
ilustrativos, porque tinha um aviso na própria página dizendo que nada era
calculado. Uma ferramenta que roda de verdade não pode: alguém acabaria lendo
um número inventado como resultado, e o erro sairia daqui em um print, numa
apresentação, num relatório. Espaço vazio é pior de olhar e melhor de confiar.

O que já está decidido e não muda quando esta página for escrita: o formato do
resultado. É o `ResultadoDEA` de `pandea/contrato.py`, com escore, folgas,
benchmarks e alvos, escrito na quinzena 1 justamente para que esta página não
precise ser refeita quando o segundo e o terceiro modelo chegarem.
"""

import streamlit as st

from app import estilo, navegacao


# Os quatro blocos da página, na ordem do mockup. A ordem é uma decisão:
# primeiro o conjunto, depois uma DMU de cada vez. A divisão é por pergunta, e
# não por formato de representação, que foi a mudança feita em relação ao
# primeiro esboço de abas.
BLOCOS = [
    (
        "Resumo",
        "Quantas DMUs, quantas na fronteira",
        "Os números de cabeçalho: total de unidades, quantas estão na "
        "fronteira, e a distância média das demais.",
        0,
    ),
    (
        "Gráfico",
        "Distância até a fronteira",
        "Cada ponto é uma DMU, e o traço mede o quanto falta para alcançar a "
        "fronteira. Eixo cortado, porque escores de DEA se concentram numa "
        "faixa estreita e uma barra desde o zero achataria as diferenças.",
        3,
    ),
    (
        "Tabela",
        "Escores",
        "Uma linha por DMU, ordenadas da mais eficiente para a menos, com a "
        "indicação de eficiente ou não ao lado do número.",
        4,
    ),
    (
        "Detalhe",
        "Uma DMU de cada vez",
        "Folgas, alvos e benchmarks da unidade escolhida: o quanto falta em "
        "cada variável e contra quais unidades ela está sendo comparada.",
        3,
    ),
]


def pagina_resultados():
    estilo.olho("Página 3")
    st.title("Resultados")
    st.markdown(
        "Em cima, o conjunto: quem está na fronteira e a que distância os "
        "outros ficaram. Embaixo, uma DMU de cada vez: quanto falta e contra "
        "quem ela é comparada."
    )

    estilo.aviso_em_desenvolvimento(
        "Chega na **quinzena 2** (31/08 a 13/09), junto com o cálculo pela "
        "tela. É o Marco 1 do cronograma.",
        "O formato do resultado já está definido no contrato da biblioteca: "
        "escore, folgas, benchmarks e alvos, igual para os três modelos. Por "
        "isso esta página não vai precisar ser refeita quando o BCC e o CCR "
        "entrarem.",
    )

    st.divider()

    estilo.estado_vazio(
        "Ainda não há resultado",
        "Esta página mostra o que sair do cálculo. Por enquanto dá para "
        "carregar uma planilha e definir o problema na página anterior.",
    )
    st.write("")
    navegacao.botao_ir_para_dados(chave="ir_dados_resultados")

    st.divider()

    st.subheader("O que vai aparecer aqui")
    st.caption(
        "A estrutura da página, já decidida. Sem números: um valor inventado "
        "aqui acabaria sendo lido como resultado."
    )
    st.write("")

    primeira, segunda = st.columns(2, gap="small")
    for coluna, bloco in zip([primeira, segunda, primeira, segunda], BLOCOS):
        rotulo, titulo, texto, barras = bloco
        coluna.markdown(
            estilo.esboco(rotulo, titulo, texto, barras), unsafe_allow_html=True
        )
        coluna.write("")

    st.divider()

    estilo.cartao_adiante(
        "<b>Comparar os três modelos lado a lado.</b> A mesma base rodada em "
        "DDF, BCC e CCR, com os escores numa tabela só. Fora do escopo deste "
        "semestre, previsto para a aplicação da etapa 6."
    )
