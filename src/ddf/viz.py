"""
viz.py — Visualização dos resultados do Sistema DDF
===================================================

Este arquivo faz parte da BIBLIOTECA (o núcleo do sistema).
Lugar definitivo dele no projeto: src/ddf/viz.py

Responsabilidade desta camada: transformar os RESULTADOS do cálculo em
gráficos intuitivos. Ela NÃO calcula nada — recebe a tabela de β pronta
(vinda de core.calcular_ddf) e devolve uma figura.

Regra importante do projeto: as funções daqui RETORNAM a figura (em vez de
só desenhar na tela). Assim o notebook exibe com fig.show() e o futuro app
Streamlit usa a MESMA figura com st.plotly_chart(fig), sem reescrever nada.
"""

import plotly.graph_objects as go    # "Plotly": ferramenta de gráficos interativos


# Cores que CARREGAM significado (não são decoração):
#   verde  = unidade eficiente (já está na fronteira)
#   laranja = unidade ineficiente (tem espaço para melhorar)
COR_EFICIENTE = "#2E7D32"     # verde
COR_INEFICIENTE = "#EF6C00"   # laranja


def plotar_betas(resultado, piores_n=None, titulo=None):
    """
    Cria um gráfico de barras do β de cada unidade (o "ranking de melhoria").

    O que faz:
        Recebe a tabela de resultados (DMU, beta, situacao) e desenha uma
        barra por unidade, ordenadas da MAIS ineficiente para a MENOS. As
        unidades eficientes (β=0) ficam rente ao chão e em cor diferente.
        O β é mostrado como porcentagem no rótulo (ex.: 70%), o que é
        intuitivo nesta orientação (onde o β é uma fração da própria unidade).

    O que recebe:
        resultado (tabela do pandas):
            A saída de core.calcular_ddf, com as colunas "DMU", "beta" e
            "situacao".
        piores_n (número inteiro, opcional):
            Quantas unidades mostrar, contando das mais ineficientes. Se for
            None (padrão), mostra TODAS. Útil para bases grandes: por exemplo,
            piores_n=10 mostra só as 10 que mais precisam de atenção.
        titulo (texto, opcional):
            Título do gráfico. Se não for informado, um título padrão é usado.

    O que devolve:
        Uma figura do Plotly (objeto go.Figure). Para ver no notebook:
        fig.show(). No Streamlit: st.plotly_chart(fig).

    Exemplo:
        fig = plotar_betas(resultado)              # todas, ordenadas
        fig.show()

        fig = plotar_betas(resultado, piores_n=5)  # só as 5 piores
        fig.show()
    """

    # --- Passo 1: conferir se a tabela tem o que precisamos ----------------
    colunas_necessarias = {"DMU", "beta", "situacao"}
    if not colunas_necessarias.issubset(resultado.columns):
        raise ValueError(
            f"A tabela de resultados precisa ter as colunas {colunas_necessarias}.\n"
            f"Encontrei apenas: {list(resultado.columns)}.\n"
            f"Use a saída da função calcular_ddf."
        )

    # --- Passo 2: tirar unidades sem β (não resolvidas) e ordenar ----------
    # Removemos linhas onde beta ficou vazio (caso raro de não-resolução).
    tabela = resultado.dropna(subset=["beta"]).copy()

    # Ordenamos da MAIOR ineficiência para a menor.
    tabela = tabela.sort_values("beta", ascending=False)

    # --- Passo 3: se pedido, focar só nas "piores N" -----------------------
    if piores_n is not None:
        tabela = tabela.head(piores_n)

    # --- Passo 4: preparar cores e rótulos --------------------------------
    # Uma cor por barra, conforme a situação de cada uma.
    cores = [
        COR_EFICIENTE if sit == "eficiente" else COR_INEFICIENTE
        for sit in tabela["situacao"]
    ]

    # Rótulo em porcentagem (ex.: 0.70 -> "70%"). Mostrado em cima da barra.
    rotulos_percent = [f"{b * 100:.1f}%" for b in tabela["beta"]]

    # Texto que aparece ao passar o mouse: nome, β cru e situação.
    texto_hover = [
        f"{dmu}<br>β = {b:.4f}<br>{sit}"
        for dmu, b, sit in zip(tabela["DMU"], tabela["beta"], tabela["situacao"])
    ]

    # --- Passo 5: montar a figura -----------------------------------------
    if titulo is None:
        titulo = "Ranking de melhoria (β) — quanto cada unidade pode melhorar"

    fig = go.Figure(
        data=[
            go.Bar(
                x=tabela["DMU"].astype(str),
                y=tabela["beta"],
                marker_color=cores,
                text=rotulos_percent,
                textposition="outside",
                hovertext=texto_hover,
                hoverinfo="text",
            )
        ]
    )

    fig.update_layout(
        title=titulo,
        xaxis_title="Unidade (DMU)",
        yaxis_title="β  (0 = eficiente; maior = mais a melhorar)",
        yaxis_tickformat=".0%",     # eixo Y também em porcentagem
        showlegend=False,
        plot_bgcolor="white",
        bargap=0.3,
    )

    # Uma linha de base no zero ajuda a "ver" a fronteira (β=0).
    fig.update_yaxes(zeroline=True, zerolinecolor="#BBBBBB",
                     gridcolor="#EEEEEE")

    return fig
