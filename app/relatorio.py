"""
relatorio.py — a página 4, onde o resultado vira documento
==========================================================

Segue a página 4 do mockup aprovado em 21/08/2026. Era um esboço até a T7 da
quinzena 6 (22/10/2026), quando passou a gerar o PDF. Quem escreve o PDF é a
biblioteca (`pandea.relatorio`); esta página junta o que a pessoa escolheu e
escreveu e entrega para ela.

Duas coisas decididas antes de a página existir, e que continuam valendo:

**O tratamento do output indesejável precisa aparecer aqui.** É a decisão da
Profa. Lidia de 21/08/2026: o tratamento escolhido acompanha o resultado na
tela, na exportação e no relatório. Ele entra na seção de configuração do PDF,
junto com os problemas declarados daquela alternativa, os mesmos que a página
de dados mostra ao escolher.

**O campo de texto é a razão de o relatório ser uma página, e não um botão.**
A ferramenta descreve o resultado; interpretar o que ele significa é do
analista, e essa interpretação precisa de um lugar para ser escrita antes de
virar documento. Um botão "exportar" sozinho produziria um documento sem
leitura, que é justamente a parte que o relatório da IC vai cobrar.
"""

import streamlit as st

from pandea.io import nome_de_arquivo, resultado_em_csv, resultado_em_excel
from pandea.relatorio import ITENS_DO_RELATORIO, nome_do_relatorio, relatorio_em_pdf

from app import calculo, estilo, navegacao
from app.carregar import CHAVE_PLANILHA
from app.conferir import PROBLEMAS_DO_TRATAMENTO
from app.inicio import VALIDACAO


# O que o usuário escolhe incluir. A lista vem do mockup, com um item a mais:
# a classificação das colunas passou a incluir o papel "ignorada", que não
# existia no desenho. A primeira posição é a chave de `ITENS_DO_RELATORIO`,
# e o padrão de cada caixa vem de lá.
ITENS = [
    ("configuracao", "Configuração do cálculo",
     "modelo, tipo de retorno, orientação, tratamento do output indesejável e "
     "a classificação de cada coluna"),
    ("indices", "Tabela completa de índices de eficiência", ""),
    ("grafico", "Gráfico de distância até a fronteira", ""),
    ("detalhe", "Folgas, alvos e benchmarks por DMU", ""),
    ("dados", "Tabela de dados de entrada, como foi lida", ""),
    ("validacao", "Caso de referência e tolerância do modelo usado", ""),
]

# As seções do documento, para a prévia. A segunda posição diz de qual item a
# seção depende; None é a seção que entra sempre.
SECOES = [
    ("Configuração", "configuracao", "Como o cálculo foi feito, em uma lista de campos.", 3),
    ("Resumo", None, "Quantas DMUs, quantas na fronteira.", 2),
    ("Leitura dos resultados", None, "O texto escrito por quem analisou.", 3),
    ("Índices de eficiência", "indices", "A tabela completa.", 4),
    ("Distância até a fronteira", "grafico", "Uma barra por DMU, nas três cores da tela.", 3),
    ("Folgas, alvos e benchmarks", "detalhe", "Uma tabela para cada gaveta do resultado.", 4),
    ("Dados de entrada", "dados", "As colunas usadas, como foram lidas.", 3),
    ("Validação", "validacao", "Contra o que o modelo usado foi conferido, e com que tolerância.", 2),
]

CHAVE_LEITURA = "leitura_do_relatorio"


def _lembrar(chave, padrao):
    """
    Devolve o valor de um campo desta página ao campo, se ele tiver sido apagado.

    O Streamlit apaga o valor de um campo quando a pessoa vai a outra página e
    o campo deixa de ser desenhado. Sem isto, quem escrevesse a leitura, fosse
    olhar o gráfico em Resultados e voltasse encontraria o campo vazio. A cópia
    fica numa chave que não pertence a campo nenhum, e por isso não é apagada;
    é a mesma solução de `carregar.CHAVE_PLANILHA`.
    """
    guardada = f"{chave}__guardado"
    if chave not in st.session_state:
        st.session_state[chave] = st.session_state.get(guardada, padrao)
    return guardada


def _validacao_do_modelo(modelo):
    """A linha da tabela de validação da página inicial para este modelo."""
    for item in VALIDACAO:
        if item["modelo"] == modelo.upper():
            return item
    return None


def _escolhas():
    """As caixas do que entra. Devolve {chave: marcado}."""
    st.markdown("##### O que entra no relatório")
    escolhas = {}
    for chave, rotulo, detalhe in ITENS:
        guardada = _lembrar(f"rel_{chave}", ITENS_DO_RELATORIO[chave])
        escolhas[chave] = st.checkbox(
            rotulo,
            key=f"rel_{chave}",
            help=detalhe or None,
        )
        st.session_state[guardada] = escolhas[chave]
    return escolhas


def _leitura():
    st.markdown("##### Sua leitura dos resultados")
    st.caption(
        "Entra no relatório logo depois do resumo. O sistema descreve os "
        "números; interpretar o que eles significam é seu."
    )
    guardada = _lembrar(CHAVE_LEITURA, "")
    leitura = st.text_area(
        "Leitura dos resultados",
        placeholder="Ex.: as unidades na fronteira concentram-se nos anos "
        "mais recentes, o que sugere…",
        key=CHAVE_LEITURA,
        label_visibility="collapsed",
        height=160,
    )
    st.session_state[guardada] = leitura
    return leitura


def _exportar(resultado, escolhas, leitura):
    """
    Os três botões de baixar.

    O PDF é montado a cada vez que a página é desenhada, como o Excel da página
    de resultados, porque o botão de baixar precisa do arquivo pronto antes do
    clique. Com as bases do projeto isso leva uma fração de segundo.
    """
    st.markdown("##### Exportar")
    config = resultado.configuracao
    planilha = st.session_state.get(CHAVE_PLANILHA)
    problemas = (
        PROBLEMAS_DO_TRATAMENTO.get(config.tratamento_indesejavel)
        if config.tratamento_indesejavel
        else None
    )

    pdf = relatorio_em_pdf(
        resultado,
        leitura=leitura,
        incluir=escolhas,
        dados=calculo.tabela_calculada(),
        validacao=_validacao_do_modelo(config.modelo),
        problemas_do_tratamento=problemas,
        nome_da_planilha=planilha[0] if planilha else None,
    )

    um, dois, tres = st.columns(3)
    um.download_button(
        "Baixar PDF",
        data=pdf,
        file_name=nome_do_relatorio(nome_de_arquivo(resultado, "pdf")),
        mime="application/pdf",
        type="primary",
        width="stretch",
        key="baixar_pdf",
    )
    dois.download_button(
        "Baixar Excel",
        data=resultado_em_excel(resultado),
        file_name=nome_de_arquivo(resultado, "xlsx"),
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
        key="baixar_excel_relatorio",
    )
    tres.download_button(
        "Baixar CSV",
        data=resultado_em_csv(resultado),
        file_name=nome_de_arquivo(resultado, "csv"),
        mime="text/csv",
        width="stretch",
        key="baixar_csv_relatorio",
    )
    st.caption(
        "O PDF leva o que estiver marcado acima e a sua leitura. O Excel e o "
        "CSV são os mesmos da página de resultados."
    )


def _previa(resultado, escolhas):
    estilo.olho("Prévia do documento")
    st.caption(resultado.configuracao.descricao() + ".")
    for titulo, depende, texto, barras in SECOES:
        if depende is not None and not escolhas.get(depende):
            continue
        st.markdown(
            estilo.esboco("Seção", titulo, texto, barras),
            unsafe_allow_html=True,
        )
        st.write("")


def pagina_relatorio():
    estilo.olho("Página 4")
    st.title("Relatório")
    st.markdown(
        "Monte o documento que sai da análise: escolha o que entra, escreva a "
        "leitura dos resultados e exporte."
    )

    resultado = calculo.resultado_atual()

    if resultado is None:
        st.divider()
        estilo.estado_vazio(
            "Nada para exportar ainda",
            "O relatório é montado a partir de um cálculo. Carregue uma "
            "planilha, defina o problema na página de dados e aperte Calcular.",
        )
        st.write("")
        navegacao.botao_ir_para_dados(chave="ir_dados_relatorio")
        return

    st.divider()
    esquerda, direita = st.columns([1, 1.1], gap="medium")

    with esquerda:
        escolhas = _escolhas()
        st.write("")
        leitura = _leitura()
        st.write("")
        _exportar(resultado, escolhas, leitura)

    with direita:
        _previa(resultado, escolhas)
