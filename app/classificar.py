"""
classificar.py — a parte da tela em que cada coluna ganha um papel
==================================================================

Esta é a tarefa T5 da quinzena 1. É a tela mais importante do sistema, e o
mockup diz por quê em uma frase: "esta classificação é o problema de DEA.
Nada mais precisa ser definido."

Cinco papéis, e não quatro. A proposta fala em input, output desejável,
output indesejável e identificador da DMU. Falta um: IGNORADA. A base de
navios tem sete colunas, e três delas não são variável nenhuma. "DMU"
identifica, e "Navio" e "Ano" sobram. Sem um papel para o que sobra, a
primeira planilha real já não caberia na tela.

Uma consequência de desenhar assim, com um seletor por coluna: uma coluna não
pode receber dois papéis, porque só existe um seletor para ela. Todo um tipo
de erro deixa de ser possível em vez de precisar ser conferido depois. O que
ainda pode dar errado (nenhum identificador, dois identificadores, coluna de
texto marcada como input) é conferido na T6.

Este arquivo NÃO calcula e NÃO monta a configuração final: ele devolve o que o
usuário disse, e a T6 transforma isso numa ConfiguracaoDEA depois de conferir.
"""

import pandas as pd
import streamlit as st

from pandea.contrato import MINIMO_DE_VARIAVEIS


# Os cinco papéis. A ordem aqui é a ordem em que aparecem no seletor, e ela é
# pensada: "Ignorada" vem primeiro por ser o padrão, e o identificador vem
# logo depois por ser o primeiro que a pessoa procura.
PAPEIS = {
    "ignorada": "Ignorada",
    "id": "Identificador da DMU",
    "input": "Input",
    "desejavel": "Output desejável",
    "indesejavel": "Output indesejável",
}

PAPEL_PADRAO = "ignorada"

# Guarda quais colunas estavam na tela da última vez. Serve para perceber que
# a planilha mudou e jogar fora a classificação antiga, que era de outro
# arquivo.
CHAVE_ASSINATURA = "assinatura_das_colunas"


# ===========================================================================
# O que há dentro de cada coluna
# ===========================================================================

def _e_numerica(coluna: pd.Series) -> bool:
    """
    Diz se a coluna serve como variável de um modelo DEA.

    Usamos o mesmo critério que a biblioteca usa mais adiante, em
    classificar_variaveis: tentar converter tudo para número e ver se sobra
    alguma célula que não converteu. Assim, o que a tela chama de numérico é
    exatamente o que o cálculo vai aceitar, e não uma segunda opinião.
    """
    if len(coluna) == 0:
        return False
    return pd.to_numeric(coluna, errors="coerce").notna().all()


def _exemplo(coluna: pd.Series) -> str:
    """Um valor da coluna, para a pessoa reconhecer do que se trata."""
    sem_vazios = coluna.dropna()
    if sem_vazios.empty:
        return "(vazia)"
    valor = sem_vazios.iloc[0]
    if isinstance(valor, float):
        texto = f"{valor:g}"
    else:
        texto = str(valor)
    return texto if len(texto) <= 24 else texto[:21] + "..."


def _descrever(coluna: pd.Series) -> str:
    """
    A linha de apoio embaixo do nome da coluna.

    Separa "texto" de "números com célula em branco", porque as duas coisas
    pedem providências diferentes e chamar as duas de texto confunde: uma
    coluna de valores que tem um buraco não é uma coluna de texto, e quem lê
    "texto" ali vai procurar palavras onde só falta um número.
    """
    em_branco = int(coluna.isna().sum())
    numeros = pd.to_numeric(coluna, errors="coerce")
    tem_texto = bool((numeros.isna() & coluna.notna()).any())

    if tem_texto:
        tipo = "texto"
    elif em_branco:
        tipo = f"números · {em_branco} em branco"
    else:
        tipo = "números"

    distintos = coluna.nunique(dropna=True)
    plural = "valores distintos" if distintos != 1 else "valor"
    return f"{tipo} · ex.: {_exemplo(coluna)} · {distintos} {plural}"


# ===========================================================================
# O palpite inicial
# ===========================================================================

def _palpitar_identificador(tabela: pd.DataFrame):
    """
    Tenta adivinhar qual coluna identifica cada DMU.

    A regra é a definição de identificador, e não um chute sobre nomes: a
    coluna que identifica é aquela que tem um valor diferente em cada linha.
    Na base de navios isso acerta "DMU" e descarta "Navio" (6 valores em 23
    linhas) e "Ano" (4 valores em 23 linhas), que é justamente o que se quer.

    Havendo empate, preferimos uma coluna de texto: código de unidade
    costuma ser texto, e uma coluna numérica com todos os valores distintos
    tem chance grande de ser uma medida, não um nome.

    Devolve o nome da coluna, ou None quando nenhuma serve.
    """
    n = len(tabela)
    if n == 0:
        return None

    candidatas = [c for c in tabela.columns if tabela[c].nunique(dropna=False) == n]
    if not candidatas:
        return None

    de_texto = [c for c in candidatas if not _e_numerica(tabela[c])]
    return (de_texto or candidatas)[0]


def _palpite_inicial(tabela: pd.DataFrame) -> dict:
    """
    O ponto de partida da classificação.

    Só o identificador é palpitado. Input e output NÃO são: não há como saber,
    olhando os números, se uma coluna é algo a economizar ou algo a aumentar,
    e um palpite errado aí seria pior que nenhum, porque a pessoa poderia
    aceitá-lo sem perceber. Tudo o mais começa como ignorada, e quem classifica
    é o usuário.
    """
    palpite = {coluna: PAPEL_PADRAO for coluna in tabela.columns}
    identificador = _palpitar_identificador(tabela)
    if identificador is not None:
        palpite[identificador] = "id"
    return palpite


# ===========================================================================
# Memória da classificação
# ===========================================================================

def _chave_da_coluna(nome: str) -> str:
    """O nome do seletor daquela coluna, dentro do estado da sessão."""
    return f"papel__{nome}"


def _preparar_estado(tabela: pd.DataFrame):
    """
    Garante que a classificação guardada é desta planilha, e não da anterior.

    Quando a pessoa troca de planilha, as colunas mudam, e a classificação
    antiga não quer dizer mais nada. Comparamos a lista de colunas com a da
    última vez: se mudou, jogamos fora e recomeçamos do palpite.
    """
    assinatura = tuple(tabela.columns)

    if st.session_state.get(CHAVE_ASSINATURA) == assinatura:
        return

    # Limpamos os seletores da planilha anterior, para não sobrar lixo no
    # estado da sessão.
    for chave in [c for c in st.session_state if c.startswith("papel__")]:
        st.session_state.pop(chave, None)

    for coluna, papel in _palpite_inicial(tabela).items():
        st.session_state[_chave_da_coluna(coluna)] = papel

    st.session_state[CHAVE_ASSINATURA] = assinatura


def _redefinir(tabela: pd.DataFrame):
    """Volta tudo ao palpite inicial. Chamada pelo botão."""
    for coluna, papel in _palpite_inicial(tabela).items():
        st.session_state[_chave_da_coluna(coluna)] = papel


# ===========================================================================
# Os pedaços da tela
# ===========================================================================

def _cabecalho_da_tabela():
    esquerda, meio, direita = st.columns([3, 4, 3])
    esquerda.markdown("**Coluna**")
    meio.markdown("**O que tem nela**")
    direita.markdown("**Papel**")


def _linha_da_coluna(nome: str, coluna: pd.Series):
    """Uma linha: o nome, o que há dentro, e o seletor de papel."""
    esquerda, meio, direita = st.columns([3, 4, 3], vertical_alignment="center")

    esquerda.markdown(f"`{nome}`")
    meio.caption(_descrever(coluna))

    direita.selectbox(
        f"Papel de {nome}",
        options=list(PAPEIS.keys()),
        format_func=lambda papel: PAPEIS[papel],
        key=_chave_da_coluna(nome),
        label_visibility="collapsed",
    )


def _contagem(classificacao: dict):
    """Um resumo do que foi marcado, para conferir sem recontar na mão."""
    contagem = {papel: 0 for papel in PAPEIS}
    for papel in classificacao.values():
        contagem[papel] += 1

    partes = []
    for papel, rotulo in PAPEIS.items():
        if papel == "ignorada":
            continue
        partes.append(f"{rotulo}: **{contagem[papel]}**")
    partes.append(f"Ignoradas: **{contagem['ignorada']}**")
    st.caption(" · ".join(partes))


# ===========================================================================
# A tela
# ===========================================================================

def secao_classificacao(tabela: pd.DataFrame) -> dict:
    """
    Monta a seção "O que é cada coluna" e devolve a classificação.

    Devolve um dicionário {nome da coluna: papel}, com um papel para cada
    coluna da planilha. Quem chama confere se essa classificação forma um
    problema de DEA válido; aqui só se coleta o que o usuário disse.
    """
    st.subheader("O que é cada coluna")
    st.caption(
        f"Esta classificação é o problema de DEA. Nada mais precisa ser "
        f"definido. São necessárias pelo menos {MINIMO_DE_VARIAVEIS} "
        f"variáveis: um input, um output desejável e mais uma, do papel que "
        f"couber."
    )

    _preparar_estado(tabela)

    identificador_palpitado = _palpitar_identificador(tabela)
    if identificador_palpitado is not None:
        st.info(
            f"Comecei marcando `{identificador_palpitado}` como identificador da "
            f"DMU, por ser a única coluna com um valor diferente em cada linha. "
            f"O resto começa ignorado: qual coluna é input e qual é output não "
            f"dá para adivinhar olhando os números, então essa parte é sua.",
            icon="💡",
        )
    else:
        st.info(
            "Nenhuma coluna tem um valor diferente em cada linha, então não "
            "arrisquei palpite de identificador. Marque você qual delas "
            "identifica cada DMU.",
            icon="💡",
        )

    st.write("")
    _cabecalho_da_tabela()

    for nome in tabela.columns:
        _linha_da_coluna(nome, tabela[nome])

    classificacao = {
        nome: st.session_state[_chave_da_coluna(nome)] for nome in tabela.columns
    }

    st.write("")
    _contagem(classificacao)
    st.button(
        "Recomeçar a classificação",
        on_click=_redefinir,
        args=(tabela,),
        help="Volta tudo ao ponto de partida.",
    )

    return classificacao
