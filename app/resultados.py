"""
resultados.py — a página 3, o que saiu do cálculo
=================================================

Segue a página 3 do mockup aprovado em 21/08/2026, na mesma ordem: primeiro o
conjunto, depois uma DMU de cada vez. A divisão é por pergunta, e não por
formato de representação, que foi a mudança feita em relação ao primeiro
esboço de abas.

Quatro blocos:

    Resumo    quantas unidades, quantas na fronteira
    Gráfico   a distância de cada uma até a fronteira
    Tabela    os escores, da melhor para a pior
    Detalhe   uma DMU por vez: folgas, alvos e benchmarks
    Baixar    o resultado inteiro, para levar embora

Duas regras atravessam a página inteira, e as duas vêm de decisões tomadas, e
não de gosto:

**Número nenhum aparece sem dizer de onde veio.** O escore não significa a
mesma coisa nos três modelos (na DDF zero é eficiente, nos radiais é 1), então
o modelo fica visível ao lado e a frase que explica a escala vem junto. É a
decisão de 24/08/2026.

**Enquanto não houver cálculo, a página fica vazia.** Sem número de exemplo,
sem valor ilustrativo. O mockup podia mostrar valores inventados, porque
avisava na própria página que nada era calculado. Uma ferramenta que roda de
verdade não pode: alguém acabaria lendo o número inventado como resultado, e o
erro sairia daqui em um print, numa apresentação, num relatório.
"""

import pandas as pd
import streamlit as st

from pandea.io import nome_de_arquivo, resultado_em_csv, resultado_em_excel
from pandea.viz import plotar_betas

from app import calculo, estilo, navegacao


# ===========================================================================
# Blocos da página
# ===========================================================================

def _papel_de_cada_variavel(config):
    """
    De que papel é cada coluna que entrou na conta, na ordem em que ela aparece.

    Serve à tabela de detalhe: sem o papel ao lado, "folga de 5,55" não diz se
    é coisa que sobra ou que falta.
    """
    papeis = {}
    for nome in config.insumos:
        papeis[nome] = "insumo"
    for nome in config.outputs_bons:
        papeis[nome] = "output desejável"
    for nome in config.outputs_indesejaveis:
        papeis[nome] = "output indesejável"
    return papeis


def _bloco_resumo(resultado):
    """Os números de cabeçalho, e como ler o escore deste modelo."""
    resumo = resultado.resumo()

    st.subheader("Resumo")
    st.caption(resumo["configuracao"])

    escores = resultado.escores
    fora = escores.loc[~escores["eficiente"], "escore"].dropna()

    primeira, segunda, terceira = st.columns(3)
    primeira.metric("Unidades avaliadas", resumo["dmus"])
    segunda.metric("Na fronteira", resumo["eficientes"])
    terceira.metric(
        "Distância média das demais",
        f"{fora.mean():.3f}" if len(fora) else "não se aplica",
    )

    st.info(resumo["leitura_do_escore"], icon="ℹ️")

    # Os avisos que vieram do cálculo. Chegam aqui, e não só no terminal,
    # porque numa tela o que foi impresso no terminal não existe.
    if resultado.avisos:
        st.warning(
            "**Vale saber, ao ler estes números:**\n\n"
            + "\n\n".join(f"- {estilo.aviso_legivel(a)}" for a in resultado.avisos)
        )


def _bloco_grafico(resultado):
    """
    A distância de cada unidade até a fronteira.

    Reaproveita a figura da biblioteca, que é a mesma que o notebook desenha.
    Foi escrita assim de propósito: gráfico da tela e gráfico do notebook não
    deveriam poder discordar.

    O fundo é forçado a transparente porque a figura da biblioteca nasceu
    branca, para o notebook, e a tela tem modo claro e modo escuro.

    Esta figura é da DDF, e fala em beta. Quando os modelos radiais chegarem,
    ela precisa de uma versão com o eixo cortado, porque escore radial se
    amontoa perto de 1 e uma barra desde o zero achataria as diferenças. Para o
    beta, a barra desde o zero é a leitura certa.
    """
    st.subheader("Distância até a fronteira")

    grafico = pd.DataFrame({
        "DMU": resultado.escores[resultado.configuracao.coluna_id],
        "beta": resultado.escores["escore"],
        "situacao": resultado.escores["situacao"],
    })

    figura = plotar_betas(
        grafico,
        titulo="Quanto cada unidade ainda pode melhorar",
    )
    figura.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(figura, width="stretch")


def _bloco_tabela(resultado):
    """Os escores, da unidade mais eficiente para a menos."""
    st.subheader("Escores")
    st.caption(
        "Da mais eficiente para a menos. Quem ordena é a biblioteca, porque a "
        "ponta boa da escala muda com o modelo."
    )

    # A coluna "eficiente" não aparece aqui, e a "situacao" sim, embora as duas
    # digam quase a mesma coisa. A diferença está no caso que quase nunca
    # acontece: quando o solver não fecha uma unidade, "eficiente" diz não, do
    # mesmo jeito que diria para uma unidade ineficiente de verdade, e as duas
    # situações são bem diferentes. A "situacao" distingue as três.
    #
    # A coluna "eficiente" continua no resultado e no arquivo baixado, onde ela
    # serve: em planilha, um sim ou não é mais fácil de filtrar do que texto.
    tabela = resultado.escores_ordenados().drop(columns=["eficiente"])

    st.dataframe(
        tabela,
        width="stretch",
        hide_index=True,
        column_config={
            "escore": st.column_config.NumberColumn("escore", format="%.4f"),
            "situacao": st.column_config.TextColumn("situação"),
        },
    )


def _bloco_detalhe(resultado, tabela_de_dados):
    """Uma DMU por vez: quanto falta em cada variável e contra quem ela é comparada."""
    st.subheader("Uma DMU de cada vez")

    config = resultado.configuracao
    coluna_id = config.coluna_id
    unidades = list(resultado.escores_ordenados()[coluna_id])

    escolhida = st.selectbox(
        "Unidade", options=unidades, key="dmu_em_detalhe"
    )

    linha = resultado.escores.loc[resultado.escores[coluna_id] == escolhida].iloc[0]

    esquerda, direita = st.columns([2, 1], gap="medium")

    with esquerda:
        st.markdown("**O que falta em cada variável**")

        papeis = _papel_de_cada_variavel(config)
        variaveis = list(papeis)

        observados = None
        if tabela_de_dados is not None:
            fonte = tabela_de_dados.set_index(coluna_id)
            observados = [fonte.loc[escolhida, nome] for nome in variaveis]

        alvos = resultado.alvos.loc[resultado.alvos[coluna_id] == escolhida]
        folgas = resultado.folgas.loc[resultado.folgas[coluna_id] == escolhida]

        detalhe = pd.DataFrame({
            "variável": variaveis,
            "papel": [papeis[nome] for nome in variaveis],
            "alvo": [float(alvos[nome].iloc[0]) for nome in variaveis],
            "folga": [float(folgas[nome].iloc[0]) for nome in variaveis],
        })
        if observados is not None:
            detalhe.insert(2, "observado", observados)

        st.dataframe(detalhe, width="stretch", hide_index=True)
        st.caption(
            "O alvo é onde a unidade estaria na fronteira. A folga é o que "
            "ainda sobra naquela variável depois do movimento, e não aparece "
            "no escore."
        )

    with direita:
        st.markdown("**Comparada com**")

        pares = resultado.benchmarks
        pares = pares.loc[pares[coluna_id] == escolhida]

        if len(pares) == 0:
            st.caption(
                "Sem referências: ou a unidade não foi resolvida, ou ela "
                "própria está na fronteira sozinha."
            )
        else:
            st.dataframe(
                pares[["referencia", "peso"]],
                width="stretch",
                hide_index=True,
                column_config={
                    "peso": st.column_config.NumberColumn("peso", format="%.4f"),
                },
            )
            st.caption(
                "As unidades que formam a referência desta, e o peso de cada "
                "uma na mistura."
            )

        st.metric(
            "Escore",
            "não resolvido" if pd.isna(linha["escore"]) else f"{linha['escore']:.4f}",
        )
        st.caption(linha["situacao"])


def _bloco_baixar(resultado):
    """
    O resultado inteiro em arquivo, para sair daqui.

    Os bytes são montados a cada vez que a página é desenhada, porque o botão
    de baixar do Streamlit precisa do arquivo pronto antes de alguém clicar.
    Com 23 unidades isso não se percebe. Se um dia pesar, o lugar de resolver é
    guardar os bytes junto do resultado, e não adiar a montagem.
    """
    st.subheader("Levar embora")

    esquerda, direita = st.columns(2, gap="medium")

    esquerda.download_button(
        "Baixar Excel",
        data=resultado_em_excel(resultado),
        file_name=nome_de_arquivo(resultado, "xlsx"),
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
        width="stretch",
    )
    esquerda.caption(
        "Cinco abas: a configuração que gerou os números, os escores, as "
        "folgas, os alvos e os benchmarks."
    )

    direita.download_button(
        "Baixar CSV",
        data=resultado_em_csv(resultado),
        file_name=nome_de_arquivo(resultado, "csv"),
        mime="text/csv",
        width="stretch",
    )
    direita.caption(
        "Só os escores. CSV não tem abas, e quatro arquivos soltos seriam "
        "piores de usar do que um Excel só."
    )

    st.caption(
        "O nome do arquivo traz o modelo e o tipo de retorno, para que dois "
        "downloads da mesma tarde não fiquem indistinguíveis na pasta."
    )


# ===========================================================================
# A página
# ===========================================================================

def pagina_resultados():
    estilo.olho("Página 3")
    st.title("Resultados")
    st.markdown(
        "Em cima, o conjunto: quem está na fronteira e a que distância os "
        "outros ficaram. Embaixo, uma DMU de cada vez: quanto falta e contra "
        "quem ela é comparada."
    )

    resultado = calculo.resultado_atual()

    if resultado is None:
        st.divider()
        estilo.estado_vazio(
            "Ainda não há resultado",
            "Esta página mostra o que sair do cálculo. Carregue uma planilha, "
            "defina o problema na página anterior e aperte Calcular.",
        )
        st.write("")
        navegacao.botao_ir_para_dados(chave="ir_dados_resultados")
        return

    st.divider()
    _bloco_resumo(resultado)

    st.divider()
    _bloco_grafico(resultado)

    st.divider()
    _bloco_tabela(resultado)

    st.divider()
    _bloco_detalhe(resultado, calculo.tabela_calculada())

    st.divider()
    _bloco_baixar(resultado)

    st.divider()
    estilo.cartao_adiante(
        "<b>Comparar os três modelos lado a lado.</b> A mesma base rodada em "
        "DDF, BCC e CCR, com os escores numa tabela só. Fora do escopo deste "
        "semestre, previsto para a aplicação da etapa 6."
    )
