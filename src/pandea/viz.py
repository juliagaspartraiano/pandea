"""
viz.py — Visualização dos resultados do PANDEA
===================================================

Este arquivo faz parte da BIBLIOTECA (o núcleo do sistema).
Lugar definitivo dele no projeto: src/pandea/viz.py

Responsabilidade desta camada: transformar os RESULTADOS do cálculo em
gráficos intuitivos. Ela NÃO calcula nada — recebe a tabela de β pronta
(vinda de core.calcular_ddf) e devolve uma figura.

Regra importante do projeto: as funções daqui RETORNAM a figura (em vez de
só desenhar na tela). Assim o notebook exibe com fig.show() e o futuro app
Streamlit usa a MESMA figura com st.plotly_chart(fig), sem reescrever nada.
"""

import plotly.graph_objects as go    # "Plotly": ferramenta de gráficos interativos
import pandas as pd                  # "pandas": para juntar as variáveis na fronteira


# Cores que CARREGAM significado (não são decoração):
#   verde    = unidade eficiente (está na fronteira, sem folga)
#   amarelo  = fracamente eficiente (está na fronteira, com folga em alguma
#              variável)
#   vermelho = unidade ineficiente (tem espaço para melhorar)
# A fracamente eficiente tem cor própria desde 17/10/2026, para o gráfico
# concordar com a contagem da tela, que a separa desde 05/10/2026.
COR_EFICIENTE = "#2E7D32"     # verde
COR_FRACA = "#F9A825"         # amarelo
COR_INEFICIENTE = "#C62828"   # vermelho

# As situações de quem está na fronteira.
NA_FRONTEIRA = ("eficiente", "fracamente eficiente")

# A cor da PALAVRA escrita no gráfico ao lado do "0.0%", e não a da barra.
# O gráfico aparece no site com o tema claro ou escuro, e o fundo dele é
# transparente. O verde da barra (#2E7D32) tinha contraste de 3,3:1 no fundo
# escuro, e o amarelo (#F9A825), de 2,0:1 no branco: escritos pequenos e de pé,
# os dois sumiam. Estes dois tons passam de 3,5:1 nos dois fundos (17/12/2026).
# A barra, o losango e a legenda continuam com as cores de GRUPOS_DE_SITUACAO.
COR_DO_ROTULO = {
    "eficiente": "#3A9A40",
    "fracamente eficiente": "#A87418",
}

# A legenda das barras, na ordem em que aparece em cima do gráfico. Qualquer
# situação fora das duas primeiras (inclusive o recado do solver) cai na
# terceira, como antes.
GRUPOS_DE_SITUACAO = (
    ("eficiente", "Eficiente", COR_EFICIENTE),
    ("fracamente eficiente", "Fracamente eficiente", COR_FRACA),
    ("ineficiente", "Ineficiente", COR_INEFICIENTE),
)


def _ordem_da_situacao(situacoes):
    """
    O desempate entre unidades de mesmo valor: ineficiente, depois
    fracamente eficiente, depois eficiente. Assim, entre as que estão no 1, as
    amarelas ficam juntas antes das verdes, em vez de se misturarem.
    """
    rank = {"fracamente eficiente": 1, "eficiente": 2}
    return situacoes.map(lambda s: rank.get(s, 0))


def _barras_por_situacao(fig, unidades, valores, rotulos, hover, situacoes):
    """
    Põe na figura uma série de barras para cada situação, para que a legenda
    mostre as três cores.

    As três séries entram sempre, mesmo vazias, para a legenda não mudar de
    uma base para outra. A ordem das unidades no eixo é a da tabela recebida,
    e é fixada à parte, porque o Plotly ordenaria as categorias pela série.

    O eixo é declarado de categorias. Sem isso, quando o identificador é um
    número (as filiais do varejo são 1, 2, 4...), o Plotly monta uma régua
    numérica: cada barra vai para a posição do seu número, a ordem pelo índice
    se perde e cada série calcula uma largura de barra diferente.
    """
    conhecidas = {chave for chave, _, _ in GRUPOS_DE_SITUACAO[:2]}
    grupo = [s if s in conhecidas else "ineficiente" for s in situacoes]

    for chave, nome, cor in GRUPOS_DE_SITUACAO:
        posicoes = [i for i, g in enumerate(grupo) if g == chave]
        fig.add_trace(go.Bar(
            x=[unidades[i] for i in posicoes],
            y=[valores[i] for i in posicoes],
            name=nome,
            marker_color=cor,
            text=[rotulos[i] for i in posicoes],
            textposition="outside",
            hovertext=[hover[i] for i in posicoes],
            hoverinfo="text",
        ))

    fig.update_layout(
        barmode="overlay",
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02,
                    xanchor="left", x=0),
    )
    fig.update_xaxes(type="category", categoryorder="array",
                     categoryarray=list(unidades))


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

    # Ordenamos da MAIOR ineficiência para a menor; no empate, as fracamente
    # eficientes antes das eficientes.
    tabela["_ordem"] = _ordem_da_situacao(tabela["situacao"])
    tabela = tabela.sort_values(["beta", "_ordem"], ascending=[False, True])

    # --- Passo 3: se pedido, focar só nas "piores N" -----------------------
    if piores_n is not None:
        tabela = tabela.head(piores_n)

    # --- Passo 4: preparar rótulos ----------------------------------------
    # Rótulo em porcentagem (ex.: 0.70 -> "70%"). Mostrado em cima da barra.
    #
    # Quem está na fronteira tem β = 0, e uma barra de altura zero não
    # aparece: a legenda mostrava "Eficiente" em verde e o gráfico não tinha
    # verde nenhum. Desde 22/10/2026, a pedido de Julia, essas unidades
    # mantêm o "0.0%" e ganham ao lado dele a situação escrita na cor dela,
    # num rótulo de pé, e um losango da mesma cor na linha do zero (Passo 5).
    cor_da_situacao = {chave: cor for chave, _, cor in GRUPOS_DE_SITUACAO}
    na_fronteira = [
        sit in NA_FRONTEIRA and abs(b) < 1e-9
        for b, sit in zip(tabela["beta"], tabela["situacao"])
    ]
    # Os espaços duros no começo afastam o rótulo do losango.
    rotulos_percent = [
        ("   " if fronteira else "")
        + f"{b * 100:.1f}%"
        + (f"  <span style='color:{COR_DO_ROTULO[sit]}'>{sit}</span>"
           if fronteira else "")
        for b, sit, fronteira in zip(tabela["beta"], tabela["situacao"], na_fronteira)
    ]

    # Texto que aparece ao passar o mouse: nome, β cru e situação.
    texto_hover = [
        f"{dmu}<br>β = {b:.4f}<br>{sit}"
        for dmu, b, sit in zip(tabela["DMU"], tabela["beta"], tabela["situacao"])
    ]

    # --- Passo 5: montar a figura -----------------------------------------
    if titulo is None:
        titulo = "Ranking de melhoria (β) — quanto cada unidade pode melhorar"

    # Uma série por situação, cada uma com a sua cor e com a legenda em cima.
    fig = go.Figure()
    _barras_por_situacao(
        fig, list(tabela["DMU"].astype(str)), list(tabela["beta"]),
        rotulos_percent, texto_hover, list(tabela["situacao"]),
    )

    # O rótulo de quem está na fronteira fica de pé. Deitado, o Plotly o
    # encolhia para caber na largura da barra e ele ficava ilegível; sem
    # encolher, numa tela estreita um "eficiente" encostava no do vizinho. De
    # pé, cabe em qualquer largura. As barras vermelhas ficam como sempre.
    for chave, nome, _ in GRUPOS_DE_SITUACAO:
        if chave in NA_FRONTEIRA:
            fig.update_traces(
                textangle=-90, constraintext="none", cliponaxis=False,
                selector=dict(type="bar", name=nome),
            )

    # O losango no lugar da barra que não existe. Fica fora da legenda, que
    # já tem a cor, e repete o texto do mouse da barra.
    fronteira = tabela[na_fronteira]
    if not fronteira.empty:
        fig.add_trace(go.Scatter(
            x=list(fronteira["DMU"].astype(str)),
            y=[0] * len(fronteira),
            mode="markers",
            marker=dict(
                symbol="diamond", size=11,
                color=[cor_da_situacao[s] for s in fronteira["situacao"]],
                line=dict(color="white", width=1),
            ),
            hovertext=[t for t, f in zip(texto_hover, na_fronteira) if f],
            hoverinfo="text",
            showlegend=False,
            cliponaxis=False,
        ))

    fig.update_layout(
        title=titulo,
        xaxis_title="Unidade (DMU)",
        yaxis_title="Beta (β): 0 = eficiente; maior = mais a melhorar",
        yaxis_tickformat=".0%",     # eixo Y também em porcentagem
        plot_bgcolor="white",
        bargap=0.3,
    )

    # Uma linha de base no zero ajuda a "ver" a fronteira (β=0).
    fig.update_yaxes(zeroline=True, zerolinecolor="#BBBBBB",
                     gridcolor="#EEEEEE")

    return fig


def plotar_indices_radiais(resultado, titulo=None):
    """
    Cria um gráfico de barras do índice de eficiência radial de cada unidade.

    É a figura dos modelos radiais, o BCC e o CCR, e existe ao lado de
    `plotar_betas` em vez de dentro dela. A `plotar_betas` é da DDF, é chamada
    pelos notebooks e fala de beta pelo nome, e a quinzena 3 prometeu não
    mexer nela.

    O que faz:
        Desenha uma barra por unidade, da menos eficiente para a mais: as
        eficientes em verde, as fracamente eficientes em amarelo e as
        ineficientes em vermelho, com a legenda em cima. **O eixo não começa no zero**: índice radial se
        amontoa perto de 1, e uma barra desde o zero achataria justamente as
        diferenças que interessam. O piso do eixo fica um pouco abaixo do menor
        índice, e a linha no 1 marca a fronteira.

    O que recebe:
        resultado (tabela do pandas):
            Com as colunas "DMU", "indice" (entre 0 e 1) e "situacao".
        titulo (texto, opcional):
            Título do gráfico.

    O que devolve:
        Uma figura do Plotly (objeto go.Figure), como as outras daqui.
    """
    colunas_necessarias = {"DMU", "indice", "situacao"}
    if not colunas_necessarias.issubset(resultado.columns):
        raise ValueError(
            f"A tabela precisa ter as colunas {colunas_necessarias}.\n"
            f"Encontrei apenas: {list(resultado.columns)}."
        )

    tabela = resultado.dropna(subset=["indice"]).copy()
    tabela["_ordem"] = _ordem_da_situacao(tabela["situacao"])
    tabela = tabela.sort_values(["indice", "_ordem"])

    rotulos = [f"{v * 100:.1f}%" for v in tabela["indice"]]
    texto_hover = [
        f"{dmu}<br>índice = {v:.4f}<br>{sit}"
        for dmu, v, sit in zip(tabela["DMU"], tabela["indice"], tabela["situacao"])
    ]

    # O piso: 5 pontos abaixo do menor índice, arredondado para baixo em
    # múltiplos de 5, e nunca abaixo de zero. O teto deixa lugar ao rótulo.
    menor = float(tabela["indice"].min()) if len(tabela) else 0.0
    piso = max(0.0, int((menor - 0.05) * 20) / 20)

    fig = go.Figure()
    _barras_por_situacao(
        fig, list(tabela["DMU"].astype(str)), list(tabela["indice"]),
        rotulos, texto_hover, list(tabela["situacao"]),
    )

    fig.update_layout(
        title=titulo or "Índice de eficiência de cada unidade",
        xaxis_title="Unidade (DMU)",
        yaxis_title="índice (1 = eficiente)",
        yaxis_tickformat=".0%",
        yaxis_range=[piso, 1.06],
        plot_bgcolor="white",
        bargap=0.3,
    )
    fig.update_yaxes(gridcolor="#EEEEEE")
    fig.add_hline(y=1, line_color="#BBBBBB", line_dash="dot")

    return fig


def plotar_fronteira(dados, resultado, eixo_x="Emissões", eixo_y="Produção",
                     titulo=None):
    """
    Desenha o gráfico conceitual da fronteira em 2 dimensões (estilo slides).

    O que faz:
        Mostra cada unidade como um PONTO num plano de duas variáveis (uma no
        eixo X, outra no eixo Y), colorindo os pontos pela situação REAL de
        eficiência (verde = eficiente, vermelho = ineficiente, segundo o β do
        cálculo completo). Também traça a "fronteira visual" daquela fatia: a
        borda que oferece MAIS output desejável com MENOS emissão.

    ATENÇÃO — limitação importante (mostrada também no gráfico):
        Este gráfico mostra apenas 2 variáveis por vez. Como o cálculo real
        usa TODAS as variáveis, um ponto pode parecer "atrás" da fronteira
        desta fatia e mesmo assim ser eficiente no cálculo (por se destacar em
        outra variável que não está no gráfico). A "verdade" sobre quem é
        eficiente é sempre a tabela de β; este gráfico é conceitual/ilustrativo.

    O que recebe:
        dados (pacote DadosDDF):
            Os dados preparados, para pegar os valores das variáveis.
        resultado (tabela do pandas):
            A saída de calcular_ddf (para saber quem é eficiente).
        eixo_x (texto, padrão "Emissões"):
            Nome da variável no eixo horizontal. Sugestão: uma emissão/pressão.
        eixo_y (texto, padrão "Produção"):
            Nome da variável no eixo vertical. Sugestão: um output desejável.
        titulo (texto, opcional):
            Título do gráfico. Se None, um título padrão é usado.

    O que devolve:
        Uma figura do Plotly (go.Figure). Para ver: fig.show().

    Exemplo:
        fig = plotar_fronteira(dados, resultado,
                               eixo_x="Emissões", eixo_y="Produção")
        fig.show()
    """

    # --- Passo 1: localizar as duas variáveis pedidas ----------------------
    # Juntamos todas as variáveis num só lugar para procurar os eixos.
    todas = pd.concat(
        [dados.inputs, dados.outputs_bons, dados.outputs_indesejaveis],
        axis=1,
    )
    nomes_dmus = list(dados.nomes_dmus)

    for eixo, nome in [("X", eixo_x), ("Y", eixo_y)]:
        if nome not in todas.columns:
            raise ValueError(
                f"A variável do eixo {eixo} ('{nome}') não foi encontrada.\n"
                f"Variáveis disponíveis: {list(todas.columns)}."
            )

    x = todas[eixo_x].to_numpy(dtype=float)
    y = todas[eixo_y].to_numpy(dtype=float)

    # --- Passo 2: descobrir quem é eficiente (pelo cálculo real) -----------
    # Casamos cada DMU com sua situação na tabela de resultado.
    situacao_por_dmu = dict(zip(resultado["DMU"], resultado["situacao"]))
    situacoes = [situacao_por_dmu.get(d, "desconhecida") for d in nomes_dmus]

    # --- Passo 3: montar a "fronteira visual" da fatia ---------------------
    # A direção desejável é: MAIS y (output bom) com MENOS x (emissão).
    # A borda que domina essa fatia é o "envelope superior-esquerdo": para
    # cada nível de emissão, o maior output; mantendo só os pontos que não
    # são superados por outro com emissão menor-ou-igual E output maior-ou-igual.
    indices = list(range(len(x)))
    # Ordenamos por emissão crescente (x), e em empate por output decrescente.
    indices.sort(key=lambda i: (x[i], -y[i]))

    fronteira = []
    melhor_y = float("-inf")
    for i in indices:
        # Um ponto entra na fronteira da fatia se oferece output maior do que
        # todos os de emissão menor-ou-igual vistos até agora.
        if y[i] > melhor_y:
            fronteira.append(i)
            melhor_y = y[i]

    # Pontos da linha da fronteira (já em ordem de emissão crescente).
    fx = [x[i] for i in fronteira]
    fy = [y[i] for i in fronteira]

    # --- Passo 4: separar pontos por situação (para cores e legenda) -------
    def pontos_de(situacoes_alvo):
        xs = [x[i] for i in range(len(x)) if situacoes[i] in situacoes_alvo]
        ys = [y[i] for i in range(len(y)) if situacoes[i] in situacoes_alvo]
        rotulos = [nomes_dmus[i] for i in range(len(x)) if situacoes[i] in situacoes_alvo]
        return xs, ys, rotulos

    if titulo is None:
        titulo = f"Fronteira (fatia 2D): {eixo_y} × {eixo_x}"

    fig = go.Figure()

    # Linha da fronteira visual da fatia (desenhada primeiro, fica atrás).
    fig.add_trace(go.Scatter(
        x=fx, y=fy, mode="lines",
        line=dict(color="#1565C0", width=2, dash="dot"),
        name="Fronteira (desta fatia 2D)",
        hoverinfo="skip",
    ))

    # Pontos ineficientes (vermelho).
    xi, yi, ri = pontos_de(("ineficiente",))
    fig.add_trace(go.Scatter(
        x=xi, y=yi, mode="markers+text", text=ri, textposition="top center",
        marker=dict(color=COR_INEFICIENTE, size=11, line=dict(color="white", width=1)),
        name="Ineficiente (pelo β real)",
        hovertemplate="%{text}<br>" + eixo_x + ": %{x}<br>" + eixo_y + ": %{y}<extra></extra>",
    ))

    # Pontos eficientes (verde) — desenhados por último, ficam em destaque.
    xe, ye, re = pontos_de(NA_FRONTEIRA)
    fig.add_trace(go.Scatter(
        x=xe, y=ye, mode="markers+text", text=re, textposition="top center",
        marker=dict(color=COR_EFICIENTE, size=13, line=dict(color="white", width=1)),
        name="Eficiente (pelo β real)",
        hovertemplate="%{text}<br>" + eixo_x + ": %{x}<br>" + eixo_y + ": %{y}<extra></extra>",
    ))

    fig.update_layout(
        title=titulo,
        xaxis_title=f"{eixo_x}  (emissão/pressão — menos é melhor)",
        yaxis_title=f"{eixo_y}  (output desejável — mais é melhor)",
        plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(gridcolor="#EEEEEE", zeroline=False)
    fig.update_yaxes(gridcolor="#EEEEEE", zeroline=False)

    # Aviso visível sobre a limitação 2D, dentro do próprio gráfico.
    fig.add_annotation(
        text=("⚠️ Visão de apenas 2 variáveis. A eficiência (cores) vem do "
              "cálculo completo, com todas as variáveis."),
        xref="paper", yref="paper", x=0, y=-0.18, showarrow=False,
        font=dict(size=10, color="#666666"), align="left",
    )

    return fig
