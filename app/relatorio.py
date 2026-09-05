"""
relatorio.py — a página 4, em desenvolvimento
=============================================

Segue a página 4 do mockup aprovado em 21/08/2026, em esboço: a estrutura
montada, cada bloco dizendo o que vai conter, sem gerar arquivo nenhum.

Duas coisas já decididas e registradas, que valem para quando esta página for
escrita de verdade:

**O tratamento do output indesejável precisa aparecer aqui.** É a decisão da
Profa. Lidia de 21/08/2026: o tratamento escolhido acompanha o resultado na
tela, na exportação e no relatório. É por isso que o `ResultadoDEA` carrega a
configuração junto com os números, em vez de só os números.

**O campo de texto é a razão de o relatório ser uma página, e não um botão.**
A ferramenta descreve o resultado; interpretar o que ele significa é do
analista, e essa interpretação precisa de um lugar para ser escrita antes de
virar documento. Um botão "exportar" sozinho produziria um documento sem
leitura, que é justamente a parte que o relatório da IC vai cobrar.
"""

import streamlit as st

from app import estilo, navegacao


# O que o usuário poderá escolher incluir. A lista vem do mockup, com um item
# a mais: a classificação das colunas passou a incluir o papel "ignorada", que
# não existia no desenho.
ITENS = [
    ("Configuração do cálculo", True,
     "modelo, tipo de retorno, orientação, tratamento do output indesejável e "
     "a classificação de cada coluna"),
    ("Tabela completa de índices de eficiência", True, ""),
    ("Gráfico de distância até a fronteira", True, ""),
    ("Folgas, alvos e benchmarks por DMU", True, ""),
    ("Tabela de dados de entrada, como foi lida", False, ""),
    ("Caso de referência e tolerância do modelo usado", True, ""),
]

# As seções do documento que sai. É o esqueleto da prévia do mockup.
SECOES = [
    ("Configuração", "Como o cálculo foi feito, em uma lista de campos.", 3),
    ("Resumo", "Quantas DMUs, quantas na fronteira.", 2),
    ("Leitura dos resultados", "O texto escrito por quem analisou.", 3),
    ("Índices de eficiência", "A tabela completa.", 4),
    ("Validação", "Contra o que o modelo usado foi conferido, e com que tolerância.", 2),
]


def pagina_relatorio():
    estilo.olho("Página 4")
    st.title("Relatório")
    st.markdown(
        "Monte o documento que sai da análise: escolha o que entra, escreva a "
        "leitura dos resultados e exporte."
    )

    estilo.aviso_em_desenvolvimento(
        "Chega na **quinzena 6** (26/10 a 08/11), com o acabamento da tela.",
        "Já está decidido que o tratamento escolhido para o output indesejável "
        "acompanha o resultado até aqui, conforme combinado em 21/08. O "
        "contrato da biblioteca já carrega essa informação junto com os "
        "números, para que ela não se perca no caminho.",
    )

    st.divider()

    estilo.estado_vazio(
        "Nada para exportar ainda",
        "O relatório é montado a partir de um cálculo. Por enquanto dá para "
        "carregar uma planilha e definir o problema na página anterior.",
    )
    st.write("")
    navegacao.botao_ir_para_dados(chave="ir_dados_relatorio")

    st.divider()

    st.subheader("O que vai aparecer aqui")
    st.caption("A estrutura da página, já decidida. Nada aqui gera arquivo.")
    st.write("")

    esquerda, direita = st.columns([1, 1.1], gap="medium")

    with esquerda:
        st.markdown("##### O que entra no relatório")
        for rotulo, marcado, detalhe in ITENS:
            st.checkbox(
                rotulo,
                value=marcado,
                disabled=True,
                key=f"rel_{rotulo[:18]}",
                help=detalhe or None,
            )

        st.write("")
        st.markdown("##### Sua leitura dos resultados")
        st.caption(
            "Entra no relatório como texto de abertura. O sistema descreve os "
            "números; interpretar o que eles significam é seu."
        )
        st.text_area(
            "Leitura dos resultados",
            placeholder="Ex.: as unidades na fronteira concentram-se nos anos "
            "mais recentes, o que sugere…",
            disabled=True,
            label_visibility="collapsed",
            height=100,
        )

        st.write("")
        st.markdown("##### Exportar")
        um, dois, tres = st.columns(3)
        um.button("Baixar PDF", type="primary", disabled=True, width="stretch")
        dois.button("Baixar Excel", disabled=True, width="stretch")
        tres.button("Baixar CSV", disabled=True, width="stretch")
        st.caption("Os botões estão desligados: nada aqui gera arquivo ainda.")

    with direita:
        estilo.olho("Prévia do documento")
        for titulo, texto, barras in SECOES:
            st.markdown(
                estilo.esboco("Seção", titulo, texto, barras),
                unsafe_allow_html=True,
            )
            st.write("")
