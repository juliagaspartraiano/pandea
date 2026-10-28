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
    TRATAMENTOS_IMPLEMENTADOS,
    ConfiguracaoDEA,
)
from pandea.utils import (
    classificar_variaveis,
    colunas_com_negativos,
    conferir_inverso_possivel,
    conferir_modelo_diante_da_translacao,
    direcao_efetiva,
    lados_transladados,
    motivo_da_orientacao_diante_da_translacao,
    motivo_do_bloqueio_por_negativos,
    motivo_sem_tratamento_do_indesejavel,
)

from app import estilo
from app.classificar import PAPEIS, _e_numerica


# Os papéis que descrevem uma variável do modelo, isto é, uma coluna que
# entra na conta e por isso precisa conter números.
PAPEIS_DE_VARIAVEL = ("input", "desejavel", "indesejavel")


# Em que quinzena do cronograma chega cada modelo que ainda falta. É informação
# de calendário, e por isso mora aqui e não na biblioteca: o motor sabe o que
# calcula, não sabe quando vai passar a calcular.
#
# Vazio desde 09/10/2026, quando o CCR entrou: os três modelos do projeto
# calculam. Fica vazio, e não apagado, porque o cartão e o aviso de modelo
# ainda não implementado continuam lendo daqui se um modelo novo for previsto.
QUINZENA_DO_MODELO = {}


# Onde fica guardada a orientação da DDF, e a assinatura que diz se ela ainda
# é deste problema. Mesma ideia da assinatura das colunas em classificar.py:
# mudou a lista de variáveis, a escolha anterior era de outro problema.
CHAVE_ORIENTACAO = "orientacao_por_variavel"
CHAVE_ASSINATURA_ORIENTACAO = "assinatura_da_orientacao"

# Uma cópia da escolha, fora do campo. O Streamlit apaga o valor de um campo
# que deixa de ser desenhado, e o campo da DDF some quando outro modelo é
# escolhido. Sem a cópia, quem ia ao BCC e voltava encontrava a orientação
# vazia e o botão de calcular desligado.
CHAVE_ORIENTACAO_GUARDADA = "orientacao_por_variavel_guardada"


# As duas alternativas para o output indesejável nos modelos radiais, como a
# tela as mostra. Regra da Profa. Lidia de 21/08/2026: nenhuma é marcada por
# padrão, e cada uma aparece com o seu problema ao lado. Os problemas estão
# resumidos de `areas/dea/outputs-indesejaveis.md`, no repositório de
# trabalho, que tem a lista completa e as referências. Entrou na tela em
# 09/10/2026, na T6 da quinzena 5.
ROTULO_DO_TRATAMENTO = {
    "input": "Como input",
    "inverso": "Inverso 1/b",
}

# O que o campo mostra enquanto nada foi escolhido. É o texto do campo vazio, e
# não uma opção da lista: Julia notou em 09/10/2026 que, como opção, ele
# aparecia ao lado das duas alternativas como se fosse uma terceira.
CAMPO_DO_TRATAMENTO_VAZIO = "Escolha um tratamento"

O_QUE_O_TRATAMENTO_FAZ = {
    "input": (
        "A coluna passa para o lado dos inputs e é reduzida junto com eles."
    ),
    "inverso": (
        "A coluna vira 1/b e entra como output desejável, a ser aumentado."
    ),
}

PROBLEMAS_DO_TRATAMENTO = {
    "input": (
        "O que era resíduo da produção passa a ser tratado como recurso "
        "comprado: descreve um processo que não existe (Seiford e Zhu, 2002).",
        "Admite produzir quantidade ilimitada do indesejável com os mesmos "
        "inputs (Färe e Grosskopf, 2003).",
        "Orientado a outputs, o indesejável só diminui por folga. Orientado a "
        "inputs, ele cai na mesma proporção dos outros inputs, sem que nada "
        "no processo diga que deveria.",
    ),
    "inverso": (
        "A transformação não é linear, então o alvo do indesejável deixa de "
        "ser uma combinação das unidades observadas (Michali, Emrouznejad e "
        "Amin, 2026).",
        "O resultado muda conforme a transformação escolhida (Scheel, 2001).",
        "Não aceita zero nem valor negativo na coluna.",
    ),
}


# ===========================================================================
# O que esta tabela impede
# ===========================================================================

def _variaveis_marcadas(classificacao: dict):
    """As colunas que entram na conta, na ordem dos papéis do modelo."""
    return (
        _colunas_com(classificacao, "input")
        + _colunas_com(classificacao, "desejavel")
        + _colunas_com(classificacao, "indesejavel")
    )


def _variaveis_negativas(tabela: pd.DataFrame, classificacao: dict):
    """
    Quais variáveis marcadas têm valor negativo, e por isso serão transladadas.

    A conta é da biblioteca, e não desta tela: é a mesma função que decide, lá
    dentro, quem recebe a constante somada. A tela precisa da resposta ANTES
    de calcular, para desligar o cartão do modelo que não pode rodar e para
    tirar essas variáveis da lista de orientação.
    """
    return colunas_com_negativos(tabela, _variaveis_marcadas(classificacao))


def _modelos_bloqueados(negativas):
    """
    Quais modelos esta tabela impede, e o texto que explica cada bloqueio.

    Devolve {modelo: motivo}. Hoje há um motivo só, o da reunião de
    21/09/2026: variável negativa exige translação, translação exige VRS, e o
    CCR existe apenas em CRS. Quem escreve o motivo é a biblioteca, para que a
    frase do cartão e a frase da recusa do cálculo sejam a mesma.
    """
    bloqueados = {}
    for modelo in MODELOS:
        motivo = motivo_do_bloqueio_por_negativos(modelo, negativas)
        if motivo is not None:
            bloqueados[modelo] = motivo
    return bloqueados


# ===========================================================================
# A conferência estrutural
# ===========================================================================

def _colunas_com(classificacao: dict, papel: str):
    """Os nomes das colunas marcadas com aquele papel."""
    return [nome for nome, p in classificacao.items() if p == papel]


def _onde_estao(tabela: pd.DataFrame, nome: str, identificadores: list):
    """
    Onde estão as células que impedem a coluna de ser de números.

    Até a T4 da quinzena 6 (22/10/2026), a pendência dizia quantas células
    havia, e a pessoa tinha de procurá-las na planilha. Agora diz quais, até
    três, pelo que está escrito nelas e pela DMU da linha, que é o que a
    pessoa acha no Excel. O número da linha não serve aqui: a leitura pode ter
    descartado linhas vazias, e a contagem deixaria de bater com a do Excel.
    """
    coluna = tabela[nome]
    convertida = pd.to_numeric(coluna, errors="coerce")
    problemas = coluna[convertida.isna()]
    if problemas.empty:
        return ""

    id_unico = identificadores[0] if len(identificadores) == 1 else None
    exemplos = []
    for indice, valor in problemas.head(3).items():
        conteudo = "em branco" if pd.isna(valor) else f"`{valor}`"
        if id_unico is not None:
            exemplos.append(f"{conteudo} na DMU `{tabela.at[indice, id_unico]}`")
        else:
            exemplos.append(conteudo)
    mais = " e outras" if len(problemas) > 3 else ""
    return f" (por exemplo: {', '.join(exemplos)}{mais})"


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
            "o que economizar, e não existe problema de DEA a montar. Marque "
            "como **Input** pelo menos uma coluna, na lista acima."
        )
    if not desejaveis:
        pendencias.append(
            "Falta pelo menos um **Output desejável**. Output desejável é o "
            "que a unidade entrega e se quer aumentar (produção, vendas). Sem "
            "ele não há o que aumentar, e não existe problema de DEA a montar. "
            "Marque como **Output desejável** pelo menos uma coluna, na lista "
            "acima."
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
    #
    # Desde a T3 da quinzena 6 (22/10/2026), o `ler_dados` já descarta essas
    # linhas e diz que descartou, então esta pendência não deve mais aparecer
    # pela tela. Fica como segunda rede, para uma tabela que chegue aqui por
    # outro caminho.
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
            f"**{PAPEIS[papel]}**, mas não contém apenas números: {problema}"
            f"{_onde_estao(sem_vazias, nome, identificadores)}. "
            f"Corrija a planilha e suba de novo, ou marque esta coluna como "
            f"**Ignorada**."
        )

    return pendencias


# ===========================================================================
# A conferência do motor
# ===========================================================================

def _montar_configuracao(classificacao: dict, modelo: str, tipo_retorno: str,
                         orientacao: str,
                         variaveis_orientadas=None,
                         tratamento=None) -> ConfiguracaoDEA:
    """
    Traduz a classificação da tela mais as escolhas de modelo para o contrato.

    As duas orientações viajam em campos diferentes, porque são duas coisas
    diferentes. Um modelo radial se orienta a um lado inteiro, e isso é o
    `orientacao`. A DDF se orienta a um conjunto de variáveis, decidido pela
    pessoa, e isso é o `variaveis_orientadas`. É a instrução da Profa. Lidia
    de 21/09/2026.
    """
    return ConfiguracaoDEA(
        coluna_id=_colunas_com(classificacao, "id")[0],
        inputs=_colunas_com(classificacao, "input"),
        outputs_bons=_colunas_com(classificacao, "desejavel"),
        outputs_indesejaveis=_colunas_com(classificacao, "indesejavel"),
        modelo=modelo,
        tipo_retorno=tipo_retorno,
        orientacao=orientacao,
        tratamento_indesejavel=tratamento,
        variaveis_orientadas=variaveis_orientadas,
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
        # As duas regras de 21/09/2026, perguntadas antes de calcular e não
        # descobertas no meio do cálculo: o modelo aguenta a translação, e a
        # direção escolhida não inclui variável transladada.
        conferir_modelo_diante_da_translacao(dados, config)
        # E a regra do "inverso", de 09/10/2026: coluna com zero ou negativo
        # não admite 1/b.
        conferir_inverso_possivel(dados, config)
        if REGRAS_DO_MODELO[config.modelo]["orienta_variaveis"]:
            direcao_efetiva(dados, config.variaveis_orientadas)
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


def _cartoes_de_modelo(bloqueados: dict):
    """
    Os três modelos lado a lado, como no mockup. Devolve o escolhido.

    Os três aparecem, e não só o que funciona. É a mesma decisão de 24/08 das
    páginas que ficam visíveis e vazias: esconder faria a ferramenta parecer
    menor do que o projeto é, e quem procura o BCC prefere achar o nome com a
    data ao lado a não achar nada.

    `bloqueados` é {modelo: motivo}, e vale para esta tabela. O cartão de um
    modelo bloqueado fica com o botão desligado e a etiqueta trocada. O motivo
    por extenso não cabe no cartão, que tem três linhas: ele aparece embaixo,
    em `_secao_modelo`, para o modelo que estiver escolhido. Escondê-lo faria
    a tela recusar sem dizer por quê, que é exatamente o que a instrução de
    21/09/2026 manda não fazer.
    """
    if CHAVE_MODELO not in st.session_state:
        st.session_state[CHAVE_MODELO] = MODELOS_IMPLEMENTADOS[0]

    escolhido = st.session_state[CHAVE_MODELO]
    colunas = st.columns(len(MODELOS), gap="small")

    for coluna, modelo in zip(colunas, MODELOS):
        sigla, descricao, medida, indesejaveis = FICHA_DO_MODELO[modelo]

        if modelo in bloqueados:
            estado = estilo.etiqueta("Bloqueado nesta tabela", "parado")
        elif modelo in MODELOS_IMPLEMENTADOS:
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
            elif modelo in bloqueados:
                st.button(
                    "Bloqueado", key=f"escolher_{modelo}",
                    disabled=True, width="stretch",
                    help="Esta tabela tem variável negativa. Veja a explicação "
                         "abaixo dos cartões.",
                )
            elif st.button(
                "Escolher", key=f"escolher_{modelo}", width="stretch"
            ):
                st.session_state[CHAVE_MODELO] = modelo
                st.rerun()

    estilo.realce_do_modelo(f"cartao_{escolhido}")
    return escolhido


def _parametros(tabela: pd.DataFrame, modelo: str, classificacao: dict):
    """
    Os três parâmetros do modelo, em linha, como no mockup.

    Quantos valores cada um admite é teoria, e quem responde é o contrato da
    biblioteca. A tela pergunta em vez de saber de cor, e assim o BCC não vai
    aparecer aqui oferecendo CRS, que para ele não existe. Onde só há um valor
    possível, o campo aparece desligado, mostrando qual é: some da tela seria
    esconder uma escolha que foi feita.

    O campo do meio muda de natureza conforme o modelo, e é a novidade de
    21/09/2026. Modelo radial escolhe um lado, e uma lista suspensa basta. A
    DDF escolhe um conjunto de variáveis, e aí a lista é de marcar várias.

    Devolve (tipo_retorno, orientacao, variaveis_orientadas, tratamento). A
    terceira vale None para os modelos que não se orientam por variável; a
    quarta, para quem não escolheu tratamento ou não precisa de um.
    """
    tipos = REGRAS_DO_MODELO[modelo]["tipos_retorno"]
    orientacoes = REGRAS_DO_MODELO[modelo]["orientacoes"]
    orienta_variaveis = REGRAS_DO_MODELO[modelo]["orienta_variaveis"]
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

    orientacao = orientacoes[0]
    variaveis_orientadas = None

    with duas:
        if orienta_variaveis:
            variaveis_orientadas = _campo_da_orientacao_por_variavel(
                tabela, classificacao, modelo, disponivel
            )
        else:
            orientacao = st.selectbox(
                "Orientação",
                options=orientacoes,
                format_func=lambda o: NOME_DA_ORIENTACAO[o]
                .replace("orientação ", "")
                .capitalize(),
                key=f"orientacao_{modelo}",
                disabled=(len(orientacoes) == 1 or not disponivel),
            )
            st.caption("O que a unidade ajusta para chegar à fronteira.")

    with tres:
        tratamento = _campo_do_indesejavel(modelo, classificacao, disponivel)

    # As duas alternativas e os seus problemas, na largura inteira: a coluna do
    # campo é estreita demais para seis frases, e quem escolhe precisa ver as
    # duas lado a lado antes de escolher.
    if (
        _colunas_com(classificacao, "indesejavel")
        and not REGRAS_DO_MODELO[modelo]["trata_indesejavel"]
        and disponivel
    ):
        _quadro_dos_tratamentos(modelo)

    return tipo_retorno, orientacao, variaveis_orientadas, tratamento


def _campo_da_orientacao_por_variavel(tabela: pd.DataFrame, classificacao: dict,
                                      modelo: str, disponivel: bool):
    """
    A que variáveis a DDF vai ser orientada. Devolve a lista escolhida.

    A instrução da Profa. Lidia, de 21/09/2026: pode ser qualquer combinação,
    quantas variáveis a pessoa quiser, de qualquer papel. Um output e um
    input é uma escolha válida, e todos os outputs é a de sempre.

    Começa marcada a direção clássica da DDF, todos os outputs, que é a
    orientação C do trabalho de referência e a que o gabarito dos 23 navios
    guarda. Quem não quiser escolher nada recebe o cálculo que a ferramenta
    sempre fez.

    Variável transladada não entra na lista, e a linha de baixo diz por quê. É
    a segunda metade da mesma instrução: uma variável deslocada para o
    positivo entra no cálculo como referência e não recebe melhoria. Deixá-la
    na lista desligada seria mais confuso que não a mostrar, porque a pessoa
    tentaria marcar e não entenderia a recusa.
    """
    inputs = _colunas_com(classificacao, "input")
    desejaveis = _colunas_com(classificacao, "desejavel")
    indesejaveis = _colunas_com(classificacao, "indesejavel")

    negativas = _variaveis_negativas(tabela, classificacao)
    disponiveis = [
        nome for nome in inputs + desejaveis + indesejaveis
        if nome not in negativas
    ]
    padrao = [
        nome for nome in desejaveis + indesejaveis if nome not in negativas
    ]

    # A escolha guardada tem de ser deste problema. Mudou a lista de
    # variáveis, a anterior era de outra classificação, e o Streamlit recusa
    # um valor que não está mais entre as opções.
    assinatura = tuple(disponiveis)
    if st.session_state.get(CHAVE_ASSINATURA_ORIENTACAO) != assinatura:
        st.session_state[CHAVE_ORIENTACAO] = list(padrao)
        st.session_state[CHAVE_ORIENTACAO_GUARDADA] = list(padrao)
        st.session_state[CHAVE_ASSINATURA_ORIENTACAO] = assinatura
    elif CHAVE_ORIENTACAO not in st.session_state:
        # O campo voltou depois de outro modelo: volta a escolha de antes.
        st.session_state[CHAVE_ORIENTACAO] = list(
            st.session_state.get(CHAVE_ORIENTACAO_GUARDADA, padrao)
        )

    escolhidas = st.multiselect(
        "Orientação",
        options=disponiveis,
        key=CHAVE_ORIENTACAO,
        disabled=(not disponivel or not disponiveis),
        placeholder="Escolha as variáveis",
    )
    st.session_state[CHAVE_ORIENTACAO_GUARDADA] = list(escolhidas)

    if negativas:
        fora = ", ".join(f"`{c}`" for c in negativas)
        st.caption(
            f"Quais variáveis recebem melhoria. Pode ser qualquer combinação. "
            f"{fora} não aparece na lista: tem valor negativo, vai ser "
            f"transladada, e variável transladada entra como referência, sem "
            f"receber melhoria."
        )
    else:
        st.caption(
            "Quais variáveis recebem melhoria. Pode ser qualquer combinação, "
            "de qualquer papel. Começa com todos os outputs, que é a "
            "orientação do trabalho de referência."
        )

    return list(escolhidas)


def _campo_do_indesejavel(modelo: str, classificacao: dict, disponivel: bool):
    """
    O que vai acontecer com a coluna marcada como output indesejável.

    Devolve o tratamento escolhido ("input" ou "inverso"), ou None.

    A DDF trata dentro da própria formulação, e o campo aparece desligado,
    dizendo isso. Nos modelos radiais, desde a T6 da quinzena 5 (09/10/2026),
    é uma escolha de verdade, com as duas alternativas de 21/08 e nenhuma
    marcada: o campo começa vazio, mostrando "Escolha um tratamento", e o
    cálculo não sai enquanto ele estiver assim. Sem coluna indesejável não há
    o que escolher, e o campo fica desligado.

    As opções saem de TRATAMENTOS_IMPLEMENTADOS, e não são escritas aqui: a
    tela oferece o que a biblioteca sabe calcular.

    Os campos desligados têm chave própria, separada da do campo de escolha.
    Com a mesma chave, quem marcasse e desmarcasse a coluna indesejável
    deixaria guardado um "Nenhum" que não é opção do campo de escolha.
    """
    colunas = _colunas_com(classificacao, "indesejavel")
    nomes = ", ".join(f"`{c}`" for c in colunas)

    if REGRAS_DO_MODELO[modelo]["trata_indesejavel"]:
        st.selectbox(
            "Output indesejável",
            options=["Tratado na formulação"],
            key=f"indesejavel_fixo_{modelo}",
            disabled=True,
        )
        nota = (
            "A DDF aumenta o desejável e reduz o indesejável na mesma conta, "
            "sem alterar o dado."
        )
        st.caption(
            f"{nomes} entra como output indesejável. {nota}" if colunas
            else f"Nenhuma coluna marcada como indesejável. {nota}"
        )
        return None

    if not colunas:
        st.selectbox(
            "Output indesejável",
            options=["Nenhum"],
            key=f"indesejavel_fixo_{modelo}",
            disabled=True,
        )
        st.caption(
            "Nenhuma coluna marcada como indesejável, então não há tratamento "
            "a escolher."
        )
        return None

    tratamento = st.selectbox(
        "Output indesejável",
        options=list(TRATAMENTOS_IMPLEMENTADOS),
        index=None,
        placeholder=CAMPO_DO_TRATAMENTO_VAZIO,
        format_func=lambda t: ROTULO_DO_TRATAMENTO[t],
        key=f"indesejavel_{modelo}",
        disabled=not disponivel,
    )
    st.caption(
        f"{nomes} está marcada como indesejável, e o "
        f"{FICHA_DO_MODELO[modelo][0]} não trata indesejável. Nenhuma "
        f"alternativa vem marcada: as duas estão logo abaixo."
    )
    return tratamento


def _trocar_para_ddf(modelo: str):
    """
    Troca o modelo para a DDF. Chamada pelo botão do quadro dos tratamentos.

    Roda antes de a página ser redesenhada (é um `on_click`), e por isso a
    página já volta com o cartão da DDF escolhido, sem um clique a mais.

    O que fica e o que sai. A classificação das colunas fica, porque é a mesma
    para os três modelos: é o problema de DEA. O tratamento escolhido para o
    modelo radial sai, porque a DDF não usa tratamento, e quem voltasse ao
    radial depois o encontraria marcado sem ter escolhido de novo. A orientação
    da DDF volta à que estava guardada, que é a padrão (todos os outputs) se a
    pessoa nunca a mudou.
    """
    st.session_state[CHAVE_MODELO] = "ddf"
    st.session_state.pop(f"indesejavel_{modelo}", None)


def _quadro_dos_tratamentos(modelo: str):
    """
    As duas alternativas, o que cada uma faz e os problemas de cada uma.

    É a segunda metade da regra de 21/08/2026: cada alternativa com o seu
    problema declarado ao lado. A DDF vem lembrada antes, porque é a
    formulação adequada para esse dado, e trocar de modelo também é uma
    resposta.
    """
    sigla = FICHA_DO_MODELO[modelo][0]
    st.info(
        f"**A DDF é a formulação adequada para output indesejável:** ela o "
        f"reduz na própria conta, sem alterar o dado. Para seguir com o "
        f"{sigla}, escolha no campo **Output indesejável** uma das duas "
        f"alternativas abaixo. As duas têm problema documentado, e por isso "
        f"nenhuma é escolhida por padrão.",
        icon="ℹ️",
    )
    # A troca com um clique, que é o que faltava da regra de 21/08/2026:
    # avisar E oferecer a troca. T5 da quinzena 6.
    st.button(
        "Usar a DDF",
        key="trocar_para_ddf",
        on_click=_trocar_para_ddf,
        args=(modelo,),
        help="Troca o modelo para a DDF. A classificação das colunas fica "
             "como está.",
    )
    colunas = st.columns(len(TRATAMENTOS_IMPLEMENTADOS), gap="medium")
    for coluna, tratamento in zip(colunas, TRATAMENTOS_IMPLEMENTADOS):
        with coluna, st.container(border=True):
            st.markdown(f"**{ROTULO_DO_TRATAMENTO[tratamento]}**")
            st.caption(O_QUE_O_TRATAMENTO_FAZ[tratamento])
            st.markdown(
                "\n".join(f"- {p}" for p in PROBLEMAS_DO_TRATAMENTO[tratamento])
            )


def _secao_modelo(tabela: pd.DataFrame, classificacao: dict):
    """
    A escolha do modelo e dos seus parâmetros.

    Devolve (modelo, tipo_retorno, orientacao, variaveis_orientadas,
    tratamento). Os quatro últimos voltam None quando o modelo escolhido não
    pode produzir cálculo, seja porque ainda não foi implementado, seja porque
    esta tabela o bloqueia.
    """
    st.caption(
        "Os três resolvem a mesma tabela e devolvem a mesma estrutura de "
        "resultado. O que muda é a formulação."
    )

    negativas = _variaveis_negativas(tabela, classificacao)
    bloqueados = _modelos_bloqueados(negativas)

    modelo = _cartoes_de_modelo(bloqueados)

    # O bloqueio é dito por extenso, e antes dos parâmetros: quem escolheu um
    # modelo que esta tabela não admite precisa ler o motivo antes de mexer em
    # tipo de retorno e orientação. A frase é a da biblioteca, a mesma que o
    # cálculo usaria para recusar.
    if modelo in bloqueados:
        st.error(bloqueados[modelo], icon="⛔")
        return modelo, None, None, None, None

    st.write("")
    tipo_retorno, orientacao, variaveis_orientadas, tratamento = _parametros(
        tabela, modelo, classificacao
    )

    if modelo not in MODELOS_IMPLEMENTADOS:
        st.info(
            f"**{FICHA_DO_MODELO[modelo][0]} ainda não calcula.** Ele entra na "
            f"quinzena {QUINZENA_DO_MODELO[modelo]} do cronograma. Até lá, o "
            f"modelo disponível é a DDF.",
            icon="🚧",
        )
        return modelo, None, None, None, None

    # Bloqueio que não é deste modelo, mas vale ser dito: a pessoa pode estar
    # procurando o CCR e não entender por que ele está desligado.
    if bloqueados:
        siglas = ", ".join(FICHA_DO_MODELO[m][0] for m in bloqueados)
        colunas = ", ".join(f"`{c}`" for c in negativas)
        st.info(
            f"**{siglas} está bloqueado para esta tabela**, porque {colunas} "
            f"tem valor negativo. O tratamento de valor negativo exige "
            f"retornos variáveis de escala (VRS), e o {siglas} existe apenas "
            f"com retornos constantes (CRS). O modelo escolhido, "
            f"{FICHA_DO_MODELO[modelo][0]}, calcula em VRS e não tem esse "
            f"impedimento.",
            icon="ℹ️",
        )

    return modelo, tipo_retorno, orientacao, variaveis_orientadas, tratamento


def secao_conferencia(tabela: pd.DataFrame, classificacao: dict):
    """
    Monta o painel de prontidão e devolve a configuração, ou None.

    Devolver None significa que ainda não dá para calcular: ou faltam peças na
    classificação, ou o modelo escolhido ainda não existe, ou a biblioteca
    recusou os dados. Quem chama usa isso para ligar ou não o botão.
    """
    st.subheader("Modelo")

    modelo, tipo_retorno, orientacao, variaveis_orientadas, tratamento = (
        _secao_modelo(tabela, classificacao)
    )

    st.write("")
    pendencias = _conferir_estrutura(tabela, classificacao)

    # A orientação vazia é pendência, e não erro de biblioteca: a pessoa
    # desmarcou tudo e o que falta é remarcar alguma coisa.
    if (
        tipo_retorno is not None
        and REGRAS_DO_MODELO[modelo]["orienta_variaveis"]
        and not variaveis_orientadas
    ):
        pendencias.append(
            "Falta dizer **a que variáveis o modelo é orientado**. A direção é "
            "o que o cálculo mede: sem nenhuma variável marcada, não há em que "
            "medir a melhoria. Marque pelo menos uma no campo **Orientação**."
        )

    # Modelo radial com coluna indesejável e nenhum tratamento escolhido: é
    # pendência, como a orientação vazia, porque o que falta é uma escolha da
    # pessoa, e o campo está logo acima. A frase é a da biblioteca.
    if tipo_retorno is not None:
        motivo = motivo_sem_tratamento_do_indesejavel(
            modelo, _colunas_com(classificacao, "indesejavel"), tratamento
        )
        if motivo is not None:
            pendencias.append(motivo.replace("\n", " "))

    # Modelo radial orientado ao lado de uma variável transladada: também é
    # pendência, porque basta trocar a orientação no campo acima. Regra da
    # Profa. Lidia de 27/10/2026. A frase é a da biblioteca, a mesma da recusa
    # do cálculo.
    if tipo_retorno is not None:
        lados = lados_transladados(
            _variaveis_negativas(tabela, classificacao),
            inputs=_colunas_com(classificacao, "input"),
            outputs_bons=_colunas_com(classificacao, "desejavel"),
            outputs_indesejaveis=_colunas_com(classificacao, "indesejavel"),
            tratamento=tratamento,
        )
        motivo = motivo_da_orientacao_diante_da_translacao(modelo, orientacao, lados)
        if motivo is not None:
            pendencias.append(motivo.replace("\n", " "))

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
            classificacao, modelo, tipo_retorno, orientacao, variaveis_orientadas,
            tratamento,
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
            + f"\n- **Orientação:** {config.descricao_da_orientacao()}"
            + (
                f"\n- **Tratamento do output indesejável:** "
                f"{ROTULO_DO_TRATAMENTO[config.tratamento_indesejavel]}"
                if config.tratamento_indesejavel
                else ""
            )
            + f"\n- **DMUs:** {len(tabela)}"
        )

    return config
