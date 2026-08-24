"""
conferir.py — a classificação vira um problema de DEA, ou diz o que falta
=========================================================================

Esta é a tarefa T6 da quinzena 1, e é onde as peças anteriores se encontram:
a tabela que a T4 leu, a classificação que a T5 coletou e o contrato que a T3
escreveu. O resultado é uma ConfiguracaoDEA pronta, ou uma lista do que ainda
falta.

Há duas camadas de conferência, e a diferença entre elas importa.

A PRIMEIRA é estrutural e mora aqui: existe identificador? existe só um?
existe insumo? existe output desejável? as colunas marcadas como variável têm
mesmo números? São perguntas sobre o que o usuário marcou na tela, e a
resposta precisa ser dada na hora, apontando a coluna e dizendo o que fazer.

A SEGUNDA é do motor, e não é reescrita aqui. Quando a estrutura está de pé,
chamamos classificar_variaveis, que é a mesma função que os notebooks chamam,
e mostramos o que ela disser. Assim a tela e o notebook aplicam exatamente as
mesmas regras, e o "Pronto para calcular" quer dizer que o motor aceitou os
dados, e não apenas que a tela achou que estava tudo bem.

O que NÃO está aqui: a escolha do modelo e do tipo de retorno, que é da
quinzena 2. Enquanto isso, a configuração é montada com a DDF, que é o modelo
que já existe.
"""

import pandas as pd
import streamlit as st

from pandea.contrato import ConfiguracaoDEA
from pandea.utils import classificar_variaveis

from app.classificar import PAPEIS, _e_numerica


# Os papéis que descrevem uma variável do modelo, isto é, uma coluna que
# entra na conta e por isso precisa conter números.
PAPEIS_DE_VARIAVEL = ("insumo", "desejavel", "indesejavel")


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
    insumos = _colunas_com(classificacao, "insumo")
    desejaveis = _colunas_com(classificacao, "desejavel")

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
    if not insumos:
        pendencias.append(
            "Falta pelo menos um **Insumo**. Insumo é o que a unidade consome "
            "e se quer economizar (custo, tempo, energia). Sem insumo não há "
            "o que economizar, e não existe problema de DEA a montar."
        )
    if not desejaveis:
        pendencias.append(
            "Falta pelo menos um **Output desejável**. Output desejável é o "
            "que a unidade entrega e se quer aumentar (produção, vendas). Sem "
            "ele não há o que aumentar, e não existe problema de DEA a montar."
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

def _montar_configuracao(classificacao: dict) -> ConfiguracaoDEA:
    """
    Traduz a classificação da tela para o contrato da biblioteca.

    O modelo é a DDF, com tipo de retorno VRS e orientação simultânea, porque
    é o modelo que existe hoje e porque a escolha do modelo é da quinzena 2.
    Quando o seletor de modelo chegar, é só esta função que muda.
    """
    return ConfiguracaoDEA(
        coluna_id=_colunas_com(classificacao, "id")[0],
        insumos=_colunas_com(classificacao, "insumo"),
        outputs_bons=_colunas_com(classificacao, "desejavel"),
        outputs_indesejaveis=_colunas_com(classificacao, "indesejavel"),
        modelo="ddf",
        tipo_retorno="VRS",
        orientacao="simultanea",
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
            insumos=config.insumos,
            outputs_bons=config.outputs_bons,
            outputs_indesejaveis=config.outputs_indesejaveis,
        )
    except ValueError as erro:
        return False, [], str(erro)

    return True, [_limpar_aviso(a) for a in dados.avisos], None


def _limpar_aviso(aviso: str) -> str:
    """
    Tira do aviso a formatação que era para o terminal.

    A biblioteca escreve os avisos para serem impressos numa janela de
    terminal: começam com um travessão de lista e continuam em linhas
    indentadas. Na tela quem faz a lista é o próprio Markdown, e a indentação
    vira bloco de código sem querer. Aqui o texto volta a ser texto.
    """
    linhas = [linha.strip() for linha in aviso.splitlines()]
    texto = " ".join(linha for linha in linhas if linha)
    if texto.startswith("- "):
        texto = texto[2:]
    return texto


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


def secao_conferencia(tabela: pd.DataFrame, classificacao: dict):
    """
    Monta o painel de prontidão e devolve a configuração, ou None.

    Devolver None significa que ainda não dá para calcular. Quem chama usa
    isso para decidir se o botão de calcular pode ser ligado, o que passa a
    valer de verdade na quinzena 2.
    """
    st.subheader("Modelo")

    pendencias = _conferir_estrutura(tabela, classificacao)

    if pendencias:
        _mostrar_pendencias(pendencias)
        st.button("Calcular", type="primary", disabled=True)
        st.caption("Desligado: resolva as pendências acima.")
        return None

    # A estrutura está de pé. Agora a palavra é do motor.
    config = _montar_configuracao(classificacao)
    aceitou, avisos, erro = _perguntar_ao_motor(tabela, config)

    if not aceitou:
        st.error(
            "A biblioteca de cálculo recusou estes dados:\n\n" + str(erro)
        )
        st.button("Calcular", type="primary", disabled=True)
        st.caption("Desligado: a biblioteca recusou os dados.")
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
            f"- **Insumos:** {', '.join(f'`{c}`' for c in config.insumos)}\n"
            f"- **Outputs desejáveis:** "
            f"{', '.join(f'`{c}`' for c in config.outputs_bons)}\n"
            f"- **Outputs indesejáveis:** "
            + (
                ", ".join(f"`{c}`" for c in config.outputs_indesejaveis)
                if config.outputs_indesejaveis
                else "nenhum"
            )
            + f"\n- **DMUs:** {len(tabela)}"
        )

    st.write("")
    st.button("Calcular", type="primary", disabled=True)
    st.caption(
        "Desligado de propósito: os dados já estão prontos, mas o cálculo "
        "pela tela chega na quinzena 2."
    )

    return config
