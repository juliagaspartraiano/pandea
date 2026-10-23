"""
carregar.py — a parte da tela que traz a planilha para dentro
=============================================================

Esta é a tarefa T4 da quinzena 1: subir o arquivo, ler, e mostrar o que foi
lido. Nada aqui classifica coluna e nada aqui calcula.

A ordem das coisas nesta tela é deliberada, e está registrada como Nota 4 do
mockup aprovado em 21/08: o sistema LÊ PRIMEIRO e só oferece ajuste DEPOIS.
Pedir para o usuário informar separador e decimal antes de ele ver o arquivo é
onde a maioria desiste. Ele confere olhando a tabela, não preenchendo um
formulário sobre um arquivo que ainda não viu.

Desde a T3 da quinzena 6 (22/10/2026), a leitura é tolerante: a biblioteca
reconhece sozinha o CSV com ponto e vírgula e vírgula decimal, descarta linha
e coluna inteiramente vazias e mantém como texto o código com zero à
esquerda. Tudo o que ela ajusta volta em `tabela.attrs["leitura"]`, e esta
tela mostra logo abaixo da faixa do que foi lido. O ajuste manual continua
sendo o que não dá para adivinhar: pular linhas do topo e escolher a aba.
"""

import io as biblioteca_io
from pathlib import Path

import streamlit as st

from pandea.contrato import MINIMO_DE_VARIAVEIS
from pandea.io import ler_dados, listar_abas


# Onde mora a planilha de exemplo. Calculada a partir do lugar DESTE arquivo,
# e não da pasta em que o terminal está aberto, para funcionar em qualquer
# situação, inclusive depois de publicada.
ARQUIVO_DE_EXEMPLO = Path(__file__).resolve().parent.parent / "data" / "DMUs_Inputs_Outputs.xlsx"

LINHAS_NA_PREVIA = 8

# Onde a planilha em uso fica guardada entre um clique e outro, como
# (nome, conteúdo em bytes).
#
# Por que não guardamos direto o que o campo de upload devolve: o Streamlit
# apaga sozinho o valor de um campo que deixa de aparecer na tela. Como o
# campo de upload some assim que a planilha é carregada (dá lugar à tabela),
# o arquivo sumiria junto no clique seguinte, e a tela voltaria sozinha para
# o começo. Copiando o conteúdo para uma chave que não pertence a campo
# nenhum, ele fica.
CHAVE_PLANILHA = "planilha_em_uso"

# O campo de upload precisa de um nome que muda quando se quer um campo
# limpo. É assim que "Usar outra planilha" consegue esvaziar o campo: em vez
# de apagar o valor, cria um campo novo.
CHAVE_CONTADOR = "contador_de_upload"


# ===========================================================================
# A leitura em si
# ===========================================================================
# O decorador @st.cache_data faz o Streamlit guardar o resultado destas
# funções e reaproveitá-lo enquanto os argumentos não mudarem. Isto importa
# porque o Streamlit reexecuta a página inteira a cada clique: sem guardar, a
# planilha seria lida do zero toda vez que alguém mexesse em qualquer campo.
#
# Repare que as funções recebem os BYTES do arquivo, e não o arquivo. É de
# propósito: para saber se pode reaproveitar, o Streamlit compara os
# argumentos, e bytes ele compara bem.

@st.cache_data(show_spinner=False)
def _ler_do_conteudo(conteudo: bytes, nome: str, linhas_a_pular: int, aba):
    """Lê a planilha a partir do conteúdo do arquivo. Devolve a tabela."""
    arquivo = biblioteca_io.BytesIO(conteudo)
    arquivo.name = nome                  # ler_dados usa o nome para saber o formato
    return ler_dados(arquivo, linhas_a_pular=linhas_a_pular, aba=aba)


@st.cache_data(show_spinner=False)
def _abas_do_conteudo(conteudo: bytes, nome: str):
    """Diz quais abas o arquivo tem. Lista vazia se for CSV."""
    arquivo = biblioteca_io.BytesIO(conteudo)
    arquivo.name = nome
    return listar_abas(arquivo)


# ===========================================================================
# De onde vem o arquivo
# ===========================================================================

def _nome_do_campo_de_upload():
    """O nome do campo de upload nesta rodada."""
    return f"upload_{st.session_state.get(CHAVE_CONTADOR, 0)}"


def guardar_exemplo():
    """
    Põe a planilha de exemplo em uso.

    Sem underline no nome porque a página inicial também chama: o botão
    "Abrir exemplo pronto" de lá carrega o exemplo e leva para cá.
    """
    st.session_state[CHAVE_PLANILHA] = (
        ARQUIVO_DE_EXEMPLO.name,
        ARQUIVO_DE_EXEMPLO.read_bytes(),
    )


def _largar_planilha():
    """
    Larga a planilha atual e volta ao começo. Chamada pelo botão.

    Aumentar o contador faz o campo de upload da próxima rodada ser um campo
    novo, e portanto vazio. É mais confiável do que tentar apagar o valor do
    campo antigo.
    """
    st.session_state.pop(CHAVE_PLANILHA, None)
    st.session_state[CHAVE_CONTADOR] = st.session_state.get(CHAVE_CONTADOR, 0) + 1


def _obter_arquivo():
    """
    Descobre com qual arquivo estamos trabalhando.

    Há duas portas: o usuário sobe uma planilha, ou pede o exemplo pronto. Se
    ele acabou de subir alguma coisa, o que ele subiu ganha, porque foi o
    gesto mais recente e mais explícito.

    Devolve (nome, conteudo_em_bytes), ou (None, None) se ainda não há nada.
    """
    enviado = st.session_state.get(_nome_do_campo_de_upload())
    if enviado is not None:
        st.session_state[CHAVE_PLANILHA] = (enviado.name, enviado.getvalue())

    if CHAVE_PLANILHA in st.session_state:
        return st.session_state[CHAVE_PLANILHA]

    return None, None


# ===========================================================================
# Os pedaços da tela
# ===========================================================================

def _area_vazia():
    """A tela de quando ainda não há planilha nenhuma."""
    st.file_uploader(
        "Arraste sua planilha aqui, ou clique para procurar",
        type=["csv", "xlsx", "xls"],
        key=_nome_do_campo_de_upload(),
        help="CSV ou Excel. Uma linha por DMU.",
    )
    st.caption(
        f"Uma linha por DMU. Uma coluna por variável, mais a coluna que "
        f"identifica cada unidade. O modelo precisa de pelo menos "
        f"{MINIMO_DE_VARIAVEIS} variáveis entre inputs e outputs."
    )

    if ARQUIVO_DE_EXEMPLO.exists():
        st.button(
            "Usar o exemplo pronto",
            type="primary",
            on_click=guardar_exemplo,
            help="Carrega a base de 6 navios em 4 anos, com 23 DMUs.",
        )
    else:
        st.caption(
            f"(A planilha de exemplo deveria estar em `{ARQUIVO_DE_EXEMPLO}`, "
            f"mas não encontrei o arquivo lá.)"
        )


def _faixa_do_que_foi_lido(nome, aba_lida, tabela):
    """
    A faixa de confirmação: o que foi lido, em uma linha.

    Vem do mockup. Responde de imediato à pergunta que o usuário faz assim que
    sobe um arquivo, que é "será que ele entendeu a minha planilha?".
    """
    n_linhas = len(tabela)
    n_colunas = len(tabela.columns)

    partes = [f"**{nome}**"]
    if aba_lida:
        partes.append(f"aba “{aba_lida}”")
    partes.append(f"{n_linhas} linha" + ("s" if n_linhas != 1 else ""))
    partes.append(f"{n_colunas} coluna" + ("s" if n_colunas != 1 else ""))
    st.success("Lido: " + " · ".join(partes))

    # O que a biblioteca ajustou sozinha. Vem logo abaixo, e não escondido,
    # porque a pessoa precisa saber que a tabela que ela vê não é exatamente
    # a do arquivo: uma linha a menos, uma coluna lida como texto.
    ajustes = tabela.attrs.get("leitura") or []
    if ajustes:
        st.info(
            "**Ajustei a leitura:**\n\n" + "\n".join(f"- {a}" for a in ajustes),
            icon="🔧",
        )


def _ajuste_de_leitura(abas):
    """
    O painel "Ajustar leitura", recolhido por padrão.

    Fica recolhido porque a maioria das planilhas é lida certo de primeira, e
    quem não precisa não deve nem ver o painel. Quem precisa, abre.

    Os campos aqui não levam nome próprio de propósito: assim, quando a
    planilha muda e as abas passam a ser outras, eles se renovam sozinhos em
    vez de guardar a escolha feita para o arquivo anterior.

    Devolve (linhas_a_pular, aba).
    """
    with st.expander("Ajustar leitura"):
        st.caption(
            "Mexa aqui se a tabela abaixo não saiu como devia: por exemplo, se "
            "a planilha tem linhas de título antes do cabeçalho, ou se os "
            "dados estão em outra aba."
        )

        linhas = st.number_input(
            "Linhas a pular no topo, antes do cabeçalho",
            min_value=0,
            max_value=100,
            value=0,
            step=1,
        )

        aba = 0
        if len(abas) > 1:
            aba = st.selectbox("Aba da planilha", options=abas)
        elif len(abas) == 1:
            st.caption(f"A planilha tem uma aba só: “{abas[0]}”.")

        return int(linhas), aba


def _tabela_lida(tabela):
    """A prévia: a tabela como o sistema a entendeu."""
    st.markdown("#### Tabela lida")
    total = len(tabela)
    if total > LINHAS_NA_PREVIA:
        st.caption(f"Mostrando {LINHAS_NA_PREVIA} de {total} linhas.")
    st.dataframe(
        tabela.head(LINHAS_NA_PREVIA),
        width="stretch",
        hide_index=True,
    )


# ===========================================================================
# A tela
# ===========================================================================

def secao_planilha():
    """
    Monta a seção "Planilha" da tela e devolve a tabela lida.

    Devolve None enquanto não houver planilha carregada, ou quando a leitura
    falhar. Quem chama usa esse None para saber que ainda não dá para seguir
    para a classificação das colunas.
    """
    st.subheader("Planilha")

    nome, conteudo = _obter_arquivo()

    if conteudo is None:
        _area_vazia()
        return None

    botao_largar = lambda: st.button("Usar outra planilha", on_click=_largar_planilha)

    # --- Quais abas este arquivo tem? --------------------------------------
    # Precisamos saber antes de ler, para poder oferecer a escolha. Num CSV a
    # lista vem vazia e o assunto não aparece na tela.
    try:
        abas = _abas_do_conteudo(conteudo, nome)
    except Exception as erro:
        st.error(f"Não consegui abrir **{nome}**.\n\n{erro}")
        botao_largar()
        return None

    linhas_a_pular, aba = _ajuste_de_leitura(abas)

    # --- A leitura ---------------------------------------------------------
    try:
        tabela = _ler_do_conteudo(conteudo, nome, linhas_a_pular, aba)
    except Exception as erro:
        # A mensagem vem da própria biblioteca, que já escreve em português e
        # já diz o que fazer. A tela não reescreve: mostra.
        st.error(f"Não consegui ler **{nome}**.\n\n{erro}")
        botao_largar()
        return None

    if tabela.empty:
        st.warning(
            f"Li **{nome}**, mas não encontrei nenhuma linha de dados. "
            f"Confira se a aba está certa e se o número de linhas a pular no "
            f"topo não está grande demais."
        )
        botao_largar()
        return None

    aba_lida = aba if isinstance(aba, str) else (abas[0] if abas else None)
    _faixa_do_que_foi_lido(nome, aba_lida, tabela)
    _tabela_lida(tabela)
    botao_largar()

    return tabela
