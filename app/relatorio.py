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

from pandea.explicacao import rascunho_da_leitura
from pandea.io import nome_de_arquivo, resultado_em_csv, resultado_em_excel
from pandea.relatorio import (
    ITENS_DO_RELATORIO,
    PUBLICOS,
    nome_do_relatorio,
    relatorio_em_pdf,
)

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

# A prévia da versão para quem não conhece DEA. As tabelas técnicas vão para
# um anexo, e por isso aparecem no fim, com "Anexo" no nome.
SECOES_PARA_QUEM_NAO_CONHECE = [
    ("O que esta análise faz", None, "A DEA em dois parágrafos, e como ler o número deste modelo.", 3),
    ("Resumo", None, "Quantas unidades estão na fronteira e quantas podem melhorar.", 2),
    ("Leitura dos resultados", None, "O texto escrito por quem analisou.", 3),
    ("Unidade por unidade", "indices", "Uma frase por unidade: o que poderia mudar e quem serve de exemplo (referência).", 4),
    ("Distância até a fronteira", "grafico", "Uma barra por unidade, em porcentagem.", 3),
    ("Como ler com cuidado", None, "O que o resultado não diz, em linguagem simples.", 3),
    ("Os cálculos foram conferidos", "validacao", "Contra qual resultado publicado o modelo foi conferido.", 2),
    ("Anexo técnico", "anexo", "Configuração e tabelas marcadas, para quem quiser conferir os números.", 3),
]

CHAVE_LEITURA = "leitura_do_relatorio"
CHAVE_PUBLICO = "rel_publico"
CHAVE_TITULO = "rel_titulo"
CHAVE_SOBRE = "rel_sobre_os_dados"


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


def _para_quem():
    """
    Para quem é o relatório, e o que os dados são.

    A pergunta é sobre quem vai LER, e não sobre quanto sabe quem gera o PDF:
    quem usa a ferramenta normalmente conhece DEA, e quem recebe o relatório
    (um cliente, outro setor) muitas vezes não. Dois níveis, decididos por
    Julia em 22/10/2026.

    O título e o "Sobre os dados" existem porque a ferramenta não sabe o que
    os dados são. O que ela sabe (planilha, unidades, colunas) entra sozinho
    no cabeçalho, logo depois do que a pessoa escrever aqui.

    Devolve (publico, titulo, sobre_os_dados).
    """
    st.markdown("##### Para quem é este relatório?")
    guardada = _lembrar(CHAVE_PUBLICO, "tecnico")
    publico = st.radio(
        "Para quem é este relatório?",
        options=list(PUBLICOS),
        format_func=lambda p: PUBLICOS[p],
        key=CHAVE_PUBLICO,
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state[guardada] = publico
    if publico == "leigo":
        st.caption(
            "O relatório explica o que a análise faz e diz, em uma frase por "
            "unidade, o que ela poderia mudar e quem serve de exemplo (referência). As "
            "tabelas técnicas marcadas abaixo vão para um anexo no fim."
        )
    else:
        st.caption("O relatório usa os termos de DEA: índice, folgas, alvos, lambdas.")

    st.write("")
    st.markdown("##### Título e dados")
    guardada = _lembrar(CHAVE_TITULO, "")
    titulo = st.text_input(
        "Título do relatório",
        key=CHAVE_TITULO,
        placeholder="Relatório de eficiência",
    )
    st.session_state[guardada] = titulo
    guardada = _lembrar(CHAVE_SOBRE, "")
    sobre = st.text_area(
        "Sobre os dados",
        key=CHAVE_SOBRE,
        placeholder="Ex.: seis navios-plataforma acompanhados de 2020 a 2023; "
        "cada linha é um navio em um ano.",
        height=80,
        help="O que os dados são: origem, período, o que é cada unidade. A "
        "planilha, o número de unidades e as colunas usadas entram sozinhos.",
    )
    st.session_state[guardada] = sobre
    return publico, titulo, sobre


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


def _usar_rascunho(resultado, dados):
    """
    Põe no campo da leitura o rascunho montado a partir do resultado.

    Roda antes de a página ser redesenhada (é um `on_click`), que é o único
    momento em que o Streamlit deixa trocar o valor de um campo com chave.
    """
    texto = rascunho_da_leitura(resultado, dados)
    st.session_state[CHAVE_LEITURA] = texto
    st.session_state[f"{CHAVE_LEITURA}__guardado"] = texto


def _leitura(resultado):
    st.markdown("##### Sua leitura dos resultados")
    st.caption(
        "Entra no relatório logo depois do resumo. O sistema descreve os "
        "números; interpretar o que eles significam é seu. O rascunho aponta "
        "padrões que estão nos números (onde as unidades na fronteira se "
        "concentram, quem mais serve de exemplo (referência), o que mais precisa mudar), "
        "e deixa as causas para você."
    )
    guardada = _lembrar(CHAVE_LEITURA, "")
    vazio = not str(st.session_state.get(CHAVE_LEITURA, "")).strip()
    st.button(
        "Sugerir um rascunho" if vazio else "Trocar pelo rascunho",
        key="sugerir_rascunho",
        on_click=_usar_rascunho,
        args=(resultado, calculo.tabela_calculada()),
        help=None if vazio else "Apaga o que está escrito e põe o rascunho no lugar.",
    )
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


def _exportar(resultado, escolhas, leitura, publico, titulo, sobre):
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
        publico=publico,
        titulo=titulo,
        descricao_dos_dados=sobre,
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
        "CSV são os mesmos da página de resultados. O CSV é para programas; "
        "para abrir no Excel, use o botão Excel."
    )


def _previa(resultado, escolhas, publico, titulo_do_relatorio):
    estilo.olho("Prévia do documento")
    st.markdown(f"**{titulo_do_relatorio.strip() or 'Relatório de eficiência'}**")
    st.caption(resultado.configuracao.descricao() + ".")
    secoes = SECOES_PARA_QUEM_NAO_CONHECE if publico == "leigo" else SECOES
    # O anexo da versão simples entra se houver qualquer item técnico marcado.
    escolhas = dict(escolhas)
    escolhas["anexo"] = any(
        escolhas.get(c) for c in ("configuracao", "indices", "detalhe", "dados")
    )
    for titulo, depende, texto, barras in secoes:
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
        publico, titulo, sobre = _para_quem()
        st.write("")
        escolhas = _escolhas()
        st.write("")
        leitura = _leitura(resultado)
        st.write("")
        _exportar(resultado, escolhas, leitura, publico, titulo, sobre)

    with direita:
        _previa(resultado, escolhas, publico, titulo)

    # Depois de exportar, a pessoa terminou de usar: é a hora de pedir a
    # opinião dela. Só aparece com cálculo feito, que é quando há uso a avaliar.
    st.divider()
    estilo.convite_de_sugestoes()
