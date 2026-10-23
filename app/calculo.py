"""
calculo.py — o botão que roda, e o resultado que fica guardado
==============================================================

A página 2 define o problema; este arquivo o resolve. A separação é de
propósito: "o problema está bem definido" e "vá lá e resolva" são duas
perguntas diferentes, e misturá-las faria a tela recalcular sozinha a cada
clique numa lista suspensa.

Duas responsabilidades, e só estas:

1. Rodar o cálculo, chamando a porta única da biblioteca (`core.calcular`).
   A tela não monta pacote de dados nem escolhe função por modelo. Ela entrega
   a tabela mais a configuração e recebe o resultado pronto.

2. Guardar o resultado enquanto ele continuar valendo. O Streamlit refaz a
   página inteira a cada clique, então um resultado que não fique guardado
   desaparece na próxima interação, e recalcular a cada clique seria pior
   ainda.

Sobre o resultado deixar de valer. Se a pessoa calcula e depois muda a
classificação de uma coluna ou troca o tipo de retorno, o resultado guardado
passa a ser de outro problema. Ele é jogado fora nesse momento, e não fica na
tela parecendo atual. É a mesma regra do resto do sistema: em vez de mostrar
um número que talvez não corresponda mais, mostra-se lugar vazio.
"""

import streamlit as st

from pandea.core import calcular

from app import navegacao
from app.carregar import CHAVE_PLANILHA


# Onde o resultado, a tabela que o produziu e o retrato do problema ficam
# guardados.
CHAVE_RESULTADO = "resultado_do_calculo"
CHAVE_TABELA = "tabela_do_calculo"
CHAVE_ASSINATURA = "assinatura_do_resultado"


def _assinatura(config):
    """
    Um retrato do problema, para saber se o resultado guardado ainda vale.

    Entra tudo o que muda o número: o arquivo, os papéis das colunas e as
    escolhas de modelo. Se qualquer coisa aí mudar, o resultado guardado é de
    outro problema.

    Guardamos o retrato do que foi PEDIDO, e não da configuração que voltou no
    resultado. As duas podem ser diferentes: quando há variável transladada, um
    pedido de CRS é calculado em VRS. Comparando com o pedido, a tela não fica
    achando que o problema mudou a cada vez que ela desenha a página.
    """
    if config is None:
        return None

    planilha = st.session_state.get(CHAVE_PLANILHA)

    return (
        planilha[0] if planilha else None,
        config.coluna_id,
        tuple(config.inputs),
        tuple(config.outputs_bons),
        tuple(config.outputs_indesejaveis),
        config.modelo,
        config.tipo_retorno,
        config.orientacao,
        config.tratamento_indesejavel,
        tuple(config.variaveis_orientadas)
        if config.variaveis_orientadas is not None
        else None,
    )


def resultado_atual():
    """O resultado guardado, ou None se não houver nenhum."""
    return st.session_state.get(CHAVE_RESULTADO)


def tabela_calculada():
    """
    A tabela que produziu o resultado guardado, ou None.

    A página de resultados precisa dela para mostrar o valor observado ao lado
    do alvo: sem o observado, o alvo é um número solto. O resultado não carrega
    os dados de origem, e nem deveria, então quem guarda é a tela.
    """
    return st.session_state.get(CHAVE_TABELA)


def esquecer():
    """Joga fora o resultado guardado."""
    st.session_state.pop(CHAVE_RESULTADO, None)
    st.session_state.pop(CHAVE_TABELA, None)
    st.session_state.pop(CHAVE_ASSINATURA, None)


def _descartar_se_o_problema_mudou(config):
    """Se o problema de agora não é o que gerou o resultado, o resultado sai."""
    if resultado_atual() is None:
        return
    if st.session_state.get(CHAVE_ASSINATURA) != _assinatura(config):
        esquecer()


def secao_calculo(tabela, config):
    """
    O botão de calcular, e o que acontece quando ele é apertado.

    `config` vale None quando o problema ainda não está completo. Nesse caso o
    botão aparece desligado, e não escondido: quem está classificando colunas
    precisa ver onde a coisa vai terminar.
    """
    _descartar_se_o_problema_mudou(config)

    st.subheader("Calcular")

    if config is None:
        st.button("Calcular", type="primary", disabled=True)
        st.caption("Desligado: resolva o que falta acima.")
        return

    if st.button("Calcular", type="primary"):
        try:
            with st.spinner("Resolvendo uma programação linear por unidade..."):
                resultado = calcular(tabela, config)
        except (ValueError, NotImplementedError) as erro:
            esquecer()
            st.error(
                "A biblioteca de cálculo não pôde resolver este problema:\n\n"
                + str(erro)
            )
            return
        except Exception as erro:
            # Um erro que a biblioteca não previu. Sem isto, o Streamlit
            # mostraria o rastro do Python, em inglês, no lugar da página. A
            # frase diz o que a pessoa pode fazer, e o rastro fica guardado
            # num painel fechado para quem for investigar. T4 da quinzena 6.
            esquecer()
            st.error(
                "**O cálculo parou com um erro que o sistema não esperava.** "
                "Não é um problema da sua planilha que a tela saiba apontar. "
                "Recarregue a página e tente de novo. Se repetir, avise quem "
                "mantém o sistema e mande junto a planilha e o painel abaixo."
            )
            with st.expander("Detalhe técnico"):
                st.exception(erro)
            return

        st.session_state[CHAVE_RESULTADO] = resultado
        st.session_state[CHAVE_TABELA] = tabela
        st.session_state[CHAVE_ASSINATURA] = _assinatura(config)
        navegacao.ir_para_resultados()

    # Já existe resultado deste mesmo problema. Dizemos, em vez de deixar a
    # pessoa apertar de novo para descobrir que já estava calculado.
    if resultado_atual() is not None:
        resumo = resultado_atual().resumo()
        st.success(
            f"**Calculado.** {resumo['dmus']} unidades, "
            f"{resumo['fortemente_eficientes']} eficientes"
            + (f" e {resumo['fracamente_eficientes']} fracamente eficientes."
               if resumo["fracamente_eficientes"] else ".")
        )
        navegacao.botao_ir_para_resultados(
            tipo="secondary", chave="ir_resultados_calculo"
        )
    else:
        st.caption(
            "O cálculo resolve uma programação linear para cada unidade, e "
            "leva alguns segundos."
        )
