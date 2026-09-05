"""
conferir.py — a classificação vira um problema de DEA, ou diz o que falta
=========================================================================

Esta é a tarefa T6 da quinzena 1, e é onde as peças anteriores se encontram:
a tabela que a T4 leu, a classificação que a T5 coletou e o contrato que a T3
escreveu. O resultado é uma ConfiguracaoDEA pronta, ou uma lista do que ainda
falta.

Há duas camadas de conferência, e a diferença entre elas importa.

A PRIMEIRA é estrutural e mora aqui: existe identificador? existe só um?
existe input? existe output desejável? as colunas marcadas como variável têm
mesmo números? São perguntas sobre o que o usuário marcou na tela, e a
resposta precisa ser dada na hora, apontando a coluna e dizendo o que fazer.

A SEGUNDA é do motor, e não é reescrita aqui. Quando a estrutura está de pé,
chamamos classificar_variaveis, que é a mesma função que os notebooks chamam,
e mostramos o que ela disser. Assim a tela e o notebook aplicam exatamente as
mesmas regras, e o "Pronto para calcular" quer dizer que o motor aceitou os
dados, e não apenas que a tela achou que estava tudo bem.

A escolha do modelo e do tipo de retorno também é feita aqui, desde a quinzena
2. O que NÃO está aqui é rodar o cálculo: isso é do calculo.py, para que "o
problema está bem definido" e "vá lá e resolva" continuem sendo duas perguntas
separadas.
"""

import pandas as pd
import streamlit as st

from pandea.contrato import (
    MINIMO_DE_VARIAVEIS,
    MODELOS,
    MODELOS_IMPLEMENTADOS,
    NOME_DA_ORIENTACAO,
    NOME_DO_MODELO,
    NOME_DO_TIPO_RETORNO,
    REGRAS_DO_MODELO,
    ConfiguracaoDEA,
)
from pandea.utils import classificar_variaveis

from app import estilo
from app.classificar import PAPEIS, _e_numerica


# Os papéis que descrevem uma variável do modelo, isto é, uma coluna que
# entra na conta e por isso precisa conter números.
PAPEIS_DE_VARIAVEL = ("input", "desejavel", "indesejavel")


# Em que quinzena do cronograma chega cada modelo que ainda falta. É informação
# de calendário, e por isso mora aqui e não na biblioteca: o motor sabe o que
# calcula, não sabe quando vai passar a calcular.
QUINZENA_DO_MODELO = {"bcc": 4, "ccr": 5}


# ===========================================================================
# A conferência estrutural
# ===========================================================================

def _colunas_com(classificacao: dict, papel: str):
    """Os nomes das colunas marcadas com aquele papel."""
    return [nome for nome, p in classificacao.items() if p == papel]


def _conferir_estrutura(tabela: pd.DataFrame, classificacao: dict):
    """
    Confere se a classificação forma um problema de DEA.

    Devolve uma lista de pendências. Cada pendência é um texto que diz o que
    está errado E o que fazer a respeito: uma mensagem que só aponta o
    problema deixa a pessoa parada no mesmo lugar.

    Lista vazia significa que está tudo de pé.
    """
    pendencias = []

    identificadores = _colunas_com(classificacao, "id")
    inputs = _colunas_com(classificacao, "input")
    desejaveis = _colunas_com(classificacao, "desejavel")
    indesejaveis = _colunas_com(classificacao, "indesejavel")

    # --- O identificador da DMU --------------------------------------------
    if len(identificadores) == 0:
        pendencias.append(
            "Falta dizer qual coluna identifica cada DMU. Marque como "
            "**Identificador da DMU** a coluna que traz o nome ou o código de "
            "cada unidade avaliada."
        )
    elif len(identificadores) > 1:
        nomes = ", ".join(f"`{c}`" for c in identificadores)
        pendencias.append(
            f"Há mais de uma coluna marcada como identificador da DMU: {nomes}. "
            f"Só pode haver uma. Deixe uma delas como identificador e mude as "
            f"outras para **Ignorada** ou para o papel que couber."
        )
    else:
        # Um identificador só. Ele serve para identificar de verdade?
        coluna = tabela[identificadores[0]]
        repetidos = coluna.duplicated().sum()
        if repetidos:
            exemplos = coluna[coluna.duplicated(keep=False)].unique()[:3]
            lista = ", ".join(f"`{v}`" for v in exemplos)
            pendencias.append(
                f"A coluna `{identificadores[0]}` está marcada como "
                f"identificador, mas repete valores em {repetidos} linhas "
                f"(por exemplo: {lista}). Um identificador precisa ter um "
                f"valor diferente por linha, senão duas DMUs diferentes ficam "
                f"com o mesmo nome no resultado. Escolha outra coluna, ou "
                f"corrija a planilha."
            )

    # --- As peças do problema ----------------------------------------------
    if not inputs:
        pendencias.append(
            "Falta pelo menos um **Input**. Input é o que a unidade consome "
            "e se quer economizar (custo, tempo, energia). Sem input não há "
            "o que economizar, e não existe problema de DEA a montar."
        )
    if not desejaveis:
        pendencias.append(
            "Falta pelo menos um **Output desejável**. Output desejável é o "
            "que a unidade entrega e se quer aumentar (produção, vendas). Sem "
            "ele não há o que aumentar, e não existe problema de DEA a montar."
        )

    # --- Variáveis suficientes? --------------------------------------------
    # Um input e um output desejável bastam para montar a programação linear,
    # e mesmo assim não bastam: com duas variáveis a fronteira engole quase
    # toda a amostra e o resultado para de comparar. O mínimo é da biblioteca,
    # e não desta tela, para que o notebook recuse o mesmo que a tela recusa.
    # Orientação da professora em 04/09/2026.
    n_variaveis = len(inputs) + len(desejaveis) + len(indesejaveis)
    if inputs and desejaveis and n_variaveis < MINIMO_DE_VARIAVEIS:
        pendencias.append(
            f"O modelo precisa de pelo menos **{MINIMO_DE_VARIAVEIS} "
            f"variáveis**, e há {n_variaveis}. Com duas variáveis quase toda "
            f"unidade sai eficiente, e a comparação deixa de distinguir. "
            f"Marque mais uma coluna como Input, Output desejável ou Output "
            f"indesejável."
        )

    # --- Há linhas inteiramente vazias? ------------------------------------
    # Esta conferência vem ANTES da conferência coluna a coluna, e o motivo é
    # prático. Uma linha vazia põe uma célula vazia em TODAS as colunas de uma
    # vez, e sem este aviso a tela reclamaria de cada coluna separadamente,
    # mandando o usuário corrigir seis colunas quando o que existe é uma linha
    # sobrando. A causa é uma só e precisa ser dita uma vez.
    #
    # O caso mais comum é o cabeçalho que ocupa duas linhas na planilha
    # (células mescladas): a segunda linha do cabeçalho é lida como se fosse
    # um dado, e vem vazia.
    vazias = tabela.index[tabela.isna().all(axis=1)]
    if len(vazias) > 0:
        posicoes = [tabela.index.get_loc(i) + 1 for i in vazias]
        if len(posicoes) == 1:
            onde = f"a {posicoes[0]}ª linha depois do cabeçalho está vazia"
        else:
            lista = ", ".join(f"{p}ª" for p in posicoes[:5])
            onde = (
                f"{len(posicoes)} linhas depois do cabeçalho estão vazias "
                f"({lista}{' e outras' if len(posicoes) > 5 else ''})"
            )
        pendencias.append(
            f"A planilha tem linha sem dado nenhum: {onde}. Uma linha vazia "
            f"deixa uma célula vazia em toda coluna, e é por isso que colunas "
            f"de números podem aparecer aqui como se tivessem texto.\n\n"
            f"    O caso mais comum é o cabeçalho ocupar duas linhas na "
            f"planilha, com células mescladas: a segunda linha do cabeçalho "
            f"acaba lida como se fosse um dado. Se for isso, desfaça a mescla "
            f"e deixe o cabeçalho em uma linha só, ou apague a linha em branco."
        )

    # --- As variáveis contêm números? --------------------------------------
    # Conferimos ignorando as linhas totalmente vazias, que já foram
    # apontadas acima. Assim, o que sobrar aqui é problema de verdade daquela
    # coluna, e não eco do problema anterior.
    sem_vazias = tabela.drop(index=vazias) if len(vazias) > 0 else tabela

    for nome, papel in classificacao.items():
        if papel not in PAPEIS_DE_VARIAVEL:
            continue
        if _e_numerica(sem_vazias[nome]):
            continue

        coluna = sem_vazias[nome]
        n_vazias = int(coluna.isna().sum())
        convertida = pd.to_numeric(coluna, errors="coerce")
        n_texto = int((convertida.isna() & coluna.notna()).sum())

        if n_texto and n_vazias:
            problema = (
                f"há {n_texto} célula(s) com texto e {n_vazias} célula(s) em branco"
            )
        elif n_texto:
            problema = f"há {n_texto} célula(s) com texto em vez de número"
        else:
            problema = f"há {n_vazias} célula(s) em branco"

        pendencias.append(
            f"A coluna `{nome}` está marcada como "
            f"**{PAPEIS[papel]}**, mas não contém apenas números: {problema}. "
            f"Corrija a planilha, ou marque esta coluna como **Ignorada**."
        )

    return pendencias


# ===========================================================================
# A conferência do motor
# ===========================================================================

def _montar_configuracao(classificacao: dict, modelo: str, tipo_retorno: str,
                         orientacao: str) -> ConfiguracaoDEA:
    """
    Traduz a classificação da tela mais as escolhas de modelo para o contrato.

    A orientação vem escolhida de cima, mesmo tendo hoje um valor só: a DDF
    melhora outputs desejáveis e indesejáveis ao mesmo tempo, e a dela é sempre
    a simultânea. Quando os modelos radiais entrarem, eles pedem inputs ou
    outputs, e o caminho já estará aberto.
    """
    return ConfiguracaoDEA(
        coluna_id=_colunas_com(classificacao, "id")[0],
        inputs=_colunas_com(classificacao, "input"),
        outputs_bons=_colunas_com(classificacao, "desejavel"),
        outputs_indesejaveis=_colunas_com(classificacao, "indesejavel"),
        modelo=modelo,
        tipo_retorno=tipo_retorno,
        orientacao=orientacao,
    )


def _perguntar_ao_motor(tabela: pd.DataFrame, config: ConfiguracaoDEA):
    """
    Entrega os dados à mesma função que os notebooks usam e vê o que ela diz.

    Devolve (deu_certo, avisos, erro). Os avisos vêm da própria biblioteca, em
    português, e a tela não os reescreve: mostra.
    """
    try:
        dados = classificar_variaveis(
            tabela,
            coluna_id=config.coluna_id,
            inputs=config.inputs,
            outputs_bons=config.outputs_bons,
            outputs_indesejaveis=config.outputs_indesejaveis,
        )
    except ValueError as erro:
        return False, [], str(erro)

    return True, [estilo.aviso_legivel(a) for a in dados.avisos], None


# ===========================================================================
# O painel
# ===========================================================================

def _mostrar_pendencias(pendencias):
    st.warning(
        "**Falta isto antes de calcular:**\n\n"
        + "\n\n".join(f"{i}. {p}" for i, p in enumerate(pendencias, start=1))
    )


def _mostrar_avisos(avisos):
    """
    Avisos não impedem o cálculo, mas mudam como o resultado deve ser lido.

    Ficam num bloco à parte, e não junto das pendências, porque misturar "isto
    impede" com "isto vale saber" faz a pessoa tratar os dois do mesmo jeito:
    ou leva os dois a sério demais, ou ignora os dois.
    """
    if not avisos:
        return
    st.info(
        "**Vale conferir, mas não impede o cálculo:**\n\n"
        + "\n\n".join(f"- {a}" for a in avisos),
        icon="ℹ️",
    )


# A ficha de cada modelo, como no mockup: a sigla, quem o formulou e as três
# linhas de característica. Medida e tratamento do indesejável são teoria; o
# estado sai do cronograma e de MODELOS_IMPLEMENTADOS, e não é escrito à mão,
# para não sobrar um "em implementação" desatualizado na tela.
FICHA_DO_MODELO = {
    "ddf": ("DDF", "Função Distância Direcional", "direcional", "trata"),
    "bcc": ("BCC", "Banker, Charnes e Cooper", "radial", "por transformação"),
    "ccr": ("CCR", "Charnes, Cooper e Rhodes", "radial", "por transformação"),
}

CHAVE_MODELO = "escolha_do_modelo"


def _cartoes_de_modelo():
    """
    Os três modelos lado a lado, como no mockup. Devolve o escolhido.

    Os três aparecem, e não só o que funciona. É a mesma decisão de 24/08 das
    páginas que ficam visíveis e vazias: esconder faria a ferramenta parecer
    menor do que o projeto é, e quem procura o BCC prefere achar o nome com a
    data ao lado a não achar nada.
    """
    if CHAVE_MODELO not in st.session_state:
        st.session_state[CHAVE_MODELO] = MODELOS_IMPLEMENTADOS[0]

    escolhido = st.session_state[CHAVE_MODELO]
    colunas = st.columns(len(MODELOS), gap="small")

    for coluna, modelo in zip(colunas, MODELOS):
        sigla, descricao, medida, indesejaveis = FICHA_DO_MODELO[modelo]

        if modelo in MODELOS_IMPLEMENTADOS:
            estado = estilo.etiqueta("Conferida", "conferido")
        else:
            estado = estilo.etiqueta(
                f"Quinzena {QUINZENA_DO_MODELO[modelo]}", "parado"
            )

        with coluna, st.container(key=f"cartao_{modelo}"):
            st.markdown(
                estilo.cartao_modelo(
                    sigla,
                    descricao,
                    [
                        ("Medida", medida),
                        ("Indesejáveis", indesejaveis),
                        ("Estado", estado),
                    ],
                ),
                unsafe_allow_html=True,
            )
            if modelo == escolhido:
                st.button(
                    "Escolhido", key=f"escolher_{modelo}",
                    disabled=True, width="stretch",
                )
            elif st.button(
                "Escolher", key=f"escolher_{modelo}", width="stretch"
            ):
                st.session_state[CHAVE_MODELO] = modelo
                st.rerun()

    estilo.realce_do_modelo(f"cartao_{escolhido}")
    return escolhido


def _parametros(modelo: str, classificacao: dict):
    """
    Os três parâmetros do modelo, em linha, como no mockup.

    Quantos valores cada um admite é teoria, e quem responde é o contrato da
    biblioteca. A tela pergunta em vez de saber de cor, e assim o BCC não vai
    aparecer aqui oferecendo CRS, que para ele não existe. Onde só há um valor
    possível, o campo aparece desligado, mostrando qual é: some da tela seria
    esconder uma escolha que foi feita.

    Devolve (tipo_retorno, orientacao).
    """
    tipos = REGRAS_DO_MODELO[modelo]["tipos_retorno"]
    orientacoes = REGRAS_DO_MODELO[modelo]["orientacoes"]
    disponivel = modelo in MODELOS_IMPLEMENTADOS

    uma, duas, tres = st.columns(3, gap="medium")

    with uma:
        tipo_retorno = st.selectbox(
            "Tipo de retorno",
            options=tipos,
            index=tipos.index("VRS") if "VRS" in tipos else 0,
            format_func=lambda t: NOME_DO_TIPO_RETORNO[t],
            key=f"tipo_de_retorno_{modelo}",
            disabled=(len(tipos) == 1 or not disponivel),
        )
        st.caption(
            f"O {FICHA_DO_MODELO[modelo][0]} existe apenas com "
            f"{NOME_DO_TIPO_RETORNO[tipos[0]]}."
            if len(tipos) == 1
            else "Retornos variáveis (VRS) ou constantes (CRS) de escala."
        )

    with duas:
        orientacao = st.selectbox(
            "Orientação",
            options=orientacoes,
            format_func=lambda o: NOME_DA_ORIENTACAO[o]
            .replace("orientação ", "")
            .capitalize(),
            key=f"orientacao_{modelo}",
            disabled=(len(orientacoes) == 1 or not disponivel),
        )
        st.caption(
            "A DDF ajusta inputs e outputs ao mesmo tempo."
            if modelo == "ddf"
            else "O que a unidade ajusta para chegar à fronteira."
        )

    with tres:
        _campo_do_indesejavel(modelo, classificacao)

    return tipo_retorno, orientacao


def _campo_do_indesejavel(modelo: str, classificacao: dict):
    """
    O que vai acontecer com a coluna marcada como output indesejável.

    Ainda não é uma escolha: a DDF trata dentro da própria formulação, e os
    modelos radiais, que são os que precisam escolher, não calculam. O campo
    aparece assim mesmo, desligado, dizendo o que vale hoje. É a regra de
    21/08 aparecendo na tela antes de ser cobrada.
    """
    colunas = _colunas_com(classificacao, "indesejavel")

    if REGRAS_DO_MODELO[modelo]["trata_indesejavel"]:
        valor = "Tratado na formulação"
        nota = (
            "A DDF aumenta o desejável e reduz o indesejável na mesma conta, "
            "sem alterar o dado."
        )
    else:
        valor = "A escolher"
        nota = (
            "Modelo radial não trata output indesejável. Quando ele entrar, "
            "aqui aparecem as duas alternativas, nenhuma marcada por padrão."
        )

    st.selectbox(
        "Output indesejável",
        options=[valor],
        key=f"indesejavel_{modelo}",
        disabled=True,
    )

    if colunas:
        nomes = ", ".join(f"`{c}`" for c in colunas)
        st.caption(f"{nomes} entra como output indesejável. {nota}")
    else:
        st.caption(f"Nenhuma coluna marcada como indesejável. {nota}")


def _secao_modelo(classificacao: dict):
    """
    A escolha do modelo e dos seus parâmetros.

    Devolve (modelo, tipo_retorno, orientacao). Os dois últimos voltam None
    quando o modelo escolhido ainda não calcula.
    """
    st.caption(
        "Os três resolvem a mesma tabela e devolvem a mesma estrutura de "
        "resultado. O que muda é a formulação."
    )

    modelo = _cartoes_de_modelo()

    st.write("")
    tipo_retorno, orientacao = _parametros(modelo, classificacao)

    if modelo not in MODELOS_IMPLEMENTADOS:
        st.info(
            f"**{FICHA_DO_MODELO[modelo][0]} ainda não calcula.** Ele entra na "
            f"quinzena {QUINZENA_DO_MODELO[modelo]} do cronograma. Até lá, o "
            f"modelo disponível é a DDF.",
            icon="🚧",
        )
        return modelo, None, None

    return modelo, tipo_retorno, orientacao


def secao_conferencia(tabela: pd.DataFrame, classificacao: dict):
    """
    Monta o painel de prontidão e devolve a configuração, ou None.

    Devolver None significa que ainda não dá para calcular: ou faltam peças na
    classificação, ou o modelo escolhido ainda não existe, ou a biblioteca
    recusou os dados. Quem chama usa isso para ligar ou não o botão.
    """
    st.subheader("Modelo")

    modelo, tipo_retorno, orientacao = _secao_modelo(classificacao)

    st.write("")
    pendencias = _conferir_estrutura(tabela, classificacao)

    if pendencias:
        _mostrar_pendencias(pendencias)
        return None

    if tipo_retorno is None:
        return None

    # A estrutura está de pé. Agora a palavra é do motor, em duas etapas: o
    # contrato confere se a combinação de escolhas existe em teoria, e a
    # classificação confere se os dados servem para ela.
    try:
        config = _montar_configuracao(
            classificacao, modelo, tipo_retorno, orientacao
        )
    except ValueError as erro:
        st.error(
            "A biblioteca de cálculo recusou esta combinação:\n\n" + str(erro)
        )
        return None

    aceitou, avisos, erro = _perguntar_ao_motor(tabela, config)

    if not aceitou:
        st.error(
            "A biblioteca de cálculo recusou estes dados:\n\n" + str(erro)
        )
        return None

    st.success("**Pronto para calcular.** " + config.descricao() + ".")
    _mostrar_avisos(avisos)

    with st.expander("O que vai ser enviado ao cálculo"):
        st.caption(
            "Isto é o problema inteiro. Junto com a tabela, é tudo o que o "
            "cálculo recebe, qualquer que seja o modelo."
        )
        st.markdown(
            f"- **Identificador da DMU:** `{config.coluna_id}`\n"
            f"- **Inputs:** {', '.join(f'`{c}`' for c in config.inputs)}\n"
            f"- **Outputs desejáveis:** "
            f"{', '.join(f'`{c}`' for c in config.outputs_bons)}\n"
            f"- **Outputs indesejáveis:** "
            + (
                ", ".join(f"`{c}`" for c in config.outputs_indesejaveis)
                if config.outputs_indesejaveis
                else "nenhum"
            )
            + f"\n- **Modelo:** {NOME_DO_MODELO[config.modelo]}"
            + f"\n- **Tipo de retorno:** {NOME_DO_TIPO_RETORNO[config.tipo_retorno]}"
            + f"\n- **Orientação:** {NOME_DA_ORIENTACAO[config.orientacao]}"
            + f"\n- **DMUs:** {len(tabela)}"
        )

    return config
