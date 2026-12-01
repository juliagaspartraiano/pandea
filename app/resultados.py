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
    Tabela    os índices de eficiência, da melhor para a pior
    Detalhe   uma DMU por vez: folgas, alvos e benchmarks
    Baixar    o resultado inteiro, para levar embora

Duas regras atravessam a página inteira, e as duas vêm de decisões tomadas, e
não de gosto:

**Número nenhum aparece sem dizer de onde veio.** O índice de eficiência
não significa a mesma coisa nos três modelos (na DDF zero é eficiente, nos
radiais é 1), então o modelo fica visível ao lado e a frase que explica a
escala vem junto. É a decisão de 24/08/2026.

**Enquanto não houver cálculo, a página fica vazia.** Sem número de exemplo,
sem valor ilustrativo. O mockup podia mostrar valores inventados, porque
avisava na própria página que nada era calculado. Uma ferramenta que roda de
verdade não pode: alguém acabaria lendo o número inventado como resultado, e o
erro sairia daqui em um print, numa apresentação, num relatório.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pandea.contrato import NOME_DO_INDICE, REGRAS_DO_MODELO
from pandea.ddf import AVISO_DA_EFICIENCIA, CONVERSAO_DA_EFICIENCIA
from pandea.io import nome_de_arquivo, resultado_em_csv, resultado_em_excel
from pandea.relatorio import melhorias_pelas_folgas
from pandea.viz import COR_INEFICIENTE, plotar_betas, plotar_indices_radiais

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
    for nome in config.inputs:
        papeis[nome] = "input"
    for nome in config.outputs_bons:
        papeis[nome] = "output desejável"
    for nome in config.outputs_indesejaveis:
        papeis[nome] = "output indesejável"
    return papeis


def _bloco_resumo(resultado):
    """Os números de cabeçalho, e como ler o índice deste modelo."""
    resumo = resultado.resumo()

    st.subheader("Resumo")
    st.caption(resumo["configuracao"])

    indices = resultado.indices
    fora = indices.loc[~indices["eficiente"], "indice_eficiencia"].dropna()

    # O rótulo do terceiro número traz o nome do índice do modelo que rodou:
    # o β na DDF, a eficiência nos radiais. O nome mora em
    # contrato.NOME_DO_INDICE, e não aqui. Combinado com a orientadora em
    # 04/09/2026.
    nome_do_indice = NOME_DO_INDICE[resultado.configuracao.modelo]
    # As fracamente eficientes ficam separadas na contagem: índice no máximo,
    # mas com folga em alguma variável. Decidido em 05/10/2026; a quarta coluna
    # só aparece quando existe alguma.
    fracas = resumo["fracamente_eficientes"]
    colunas = st.columns(4 if fracas else 3)
    primeira, segunda, terceira = colunas[0], colunas[1], colunas[-1]
    primeira.metric("Unidades avaliadas", resumo["dmus"])
    segunda.metric("Eficientes", resumo["fortemente_eficientes"])
    if fracas:
        colunas[2].metric(
            "Fracamente eficientes", fracas,
            help=(
                "Índice no máximo, mas com folga em alguma variável: "
                + ", ".join(str(u) for u in resumo["quais_fracamente_eficientes"])
                + ". A folga de cada uma está na tabela de folgas."
            ),
        )
    terceira.metric(
        f"{nome_do_indice[0].upper()}{nome_do_indice[1:]}, média das demais",
        f"{fora.mean():.3f}" if len(fora) else "não se aplica",
    )

    st.info(resumo["leitura_do_indice"], icon="ℹ️")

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

    São duas figuras, e a tela escolhe pelo modelo. Na DDF, o beta em barra
    desde o zero, que é a leitura certa para ele. Nos radiais, o índice com o
    eixo cortado, porque ele se amontoa perto de 1 e a barra desde o zero
    achataria as diferenças. As duas moram na biblioteca, e a regra de tela e
    notebook desenharem a mesma figura continua valendo.
    """
    st.subheader("Distância até a fronteira")

    config = resultado.configuracao
    unidades = resultado.indices[config.coluna_id]
    indices = resultado.indices["indice_eficiencia"]
    situacao = resultado.indices["situacao"]

    if config.modelo == "ddf":
        figura = plotar_betas(
            pd.DataFrame({"DMU": unidades, "beta": indices, "situacao": situacao}),
            titulo="Quanto cada unidade ainda pode melhorar",
        )
    else:
        figura = plotar_indices_radiais(
            pd.DataFrame({"DMU": unidades, "indice": indices, "situacao": situacao}),
            titulo="Índice de eficiência de cada unidade",
        )
        st.caption(
            "O eixo não começa no zero: o índice se amontoa perto de 1, e o "
            "corte é o que deixa as diferenças visíveis."
        )
    figura.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(figura, width="stretch")


def _bloco_tabela(resultado):
    """Os índices de eficiência, da unidade mais eficiente para a menos."""
    st.subheader("Índices de eficiência")
    st.caption(
        "Da mais eficiente para a menos. Quem ordena é a biblioteca, porque a "
        "ponta boa da escala muda com o modelo."
    )
    # Pedido da Profa. Lidia em 09/11/2026: quem não sabe que dá para
    # reordenar não tenta.
    st.info(
        "Para ordenar as DMUs de outro jeito, clique no título da coluna. Um "
        "clique ordena do menor para o maior, outro inverte.",
        icon="↕️",
    )

    # A coluna "eficiente" não aparece aqui, e a "situacao" sim, embora as duas
    # digam quase a mesma coisa. A diferença está no caso que quase nunca
    # acontece: quando o solver não fecha uma unidade, "eficiente" diz não, do
    # mesmo jeito que diria para uma unidade ineficiente de verdade, e as duas
    # situações são bem diferentes. A "situacao" distingue as três.
    #
    # A coluna "eficiente" continua no resultado e no arquivo baixado, onde ela
    # serve: em planilha, um sim ou não é mais fácil de filtrar do que texto.
    tabela = resultado.indices_ordenados().drop(columns=["eficiente"])

    # Na DDF a tabela tem duas colunas de número: o beta, que é o índice do
    # modelo, e a eficiência entre 0 e 1 convertida dele. Pedido da Profa.
    # Lidia em 23/10/2026.
    if resultado.configuracao.modelo == "ddf":
        rotulo_do_indice = "Beta (β)"
    else:
        rotulo_do_indice = "índice de eficiência"

    st.dataframe(
        tabela,
        width="stretch",
        hide_index=True,
        column_config={
            "indice_eficiencia": st.column_config.NumberColumn(
                rotulo_do_indice, format="%.4f"
            ),
            "eficiencia": st.column_config.NumberColumn(
                resultado.nome_da_eficiencia(), format="%.4f"
            ),
            "situacao": st.column_config.TextColumn("situação"),
        },
    )

    if resultado.configuracao.modelo == "ddf":
        st.caption(CONVERSAO_DA_EFICIENCIA)
        st.caption(AVISO_DA_EFICIENCIA)


def _ponto_do_indice(alvo, folga, papel):
    """
    Onde o índice de eficiência sozinho levaria a variável, sem a folga.

    O alvo é a mistura das referências, e ele já vem com a folga embutida:
    é o ponto do índice mais (ou menos) o que sobrou. Desfazer essa soma é o
    que permite mostrar as duas coisas separadas sem recalcular nada.

    O sinal muda com o papel, e vem direto de como a restrição foi escrita:
    no output desejável a mistura fica ACIMA do ponto do índice de eficiência,
    então o ponto é alvo menos folga. No output indesejável e no input a
    mistura fica ABAIXO, então é alvo mais folga. Vale igual para a DDF e para
    os radiais, porque nos três o alvo é o ponto do índice mais a folga.

    Numa variável que o índice não move, isso devolve o próprio valor
    observado, que é o certo: tudo o que aparece ali é folga. Não quer dizer
    que a variável esteja fora do modelo. Ela está na restrição, limitando
    quem pode servir de referência. O que ela não é, nesta orientação, é meta
    de melhoria.
    """
    if papel == "output desejável":
        return alvo - folga
    return alvo + folga


def _variaveis_que_o_indice_move(config):
    """
    As variáveis que o índice de eficiência move, conforme o modelo.

    Na DDF, as da direção escolhida; sem escolha, todos os outputs, que é a
    orientação C de sempre. Nos radiais, um lado inteiro: os inputs quando a
    orientação é a inputs, os outputs quando é a outputs.
    """
    outputs = list(config.outputs_bons) + list(config.outputs_indesejaveis)
    if REGRAS_DO_MODELO[config.modelo]["orienta_variaveis"]:
        return list(config.variaveis_orientadas or outputs)
    if config.orientacao == "inputs":
        return list(config.inputs)
    return outputs


def _tabela_dos_alvos(linhas, papeis, observados, projetado):
    """O movimento que vem do índice, nas variáveis que ele move."""
    st.markdown("**Alvos**")

    dados = {
        "variável": linhas,
        "papel": [papeis[n] for n in linhas],
        "com o índice de eficiência": [projetado[n] for n in linhas],
    }
    if observados is not None:
        dados["observado"] = [observados[n] for n in linhas]
        dados = {
            "variável": dados["variável"],
            "papel": dados["papel"],
            "observado": dados["observado"],
            "com o índice de eficiência": dados["com o índice de eficiência"],
        }

    st.dataframe(pd.DataFrame(dados), width="stretch", hide_index=True)


def _tabela_das_folgas(variaveis, papeis, observados, alvo, folga):
    """O que sobra depois do movimento do índice, variável por variável."""
    st.markdown("**Folgas**")

    com_folga = [n for n in variaveis if abs(folga[n]) > 0]

    if not com_folga:
        st.caption(
            "Nenhuma folga: nesta unidade o índice conta a história inteira, "
            "e não há sobra em variável nenhuma."
        )
        return

    dados = {
        "variável": com_folga,
        "papel": [papeis[n] for n in com_folga],
        "sobra": [folga[n] for n in com_folga],
        "referências usam": [alvo[n] for n in com_folga],
    }
    porcentagens = None
    if observados is not None:
        # Quanto a sobra é do observado. Pedido da Profa. Lidia em 09/11/2026:
        # com variáveis em escalas tão diferentes (dias, dólares, barris), o
        # número da sobra sozinho não diz se a melhoria é grande ou pequena.
        porcentagens = [
            abs(folga[n]) / abs(observados[n]) * 100 if observados[n] else None
            for n in com_folga
        ]
        dados = {
            "variável": dados["variável"],
            "papel": dados["papel"],
            "observado": [observados[n] for n in com_folga],
            "referências usam": dados["referências usam"],
            "sobra": dados["sobra"],
            "pode melhorar": porcentagens,
        }

    st.dataframe(
        pd.DataFrame(dados),
        width="stretch",
        hide_index=True,
        column_config={
            "pode melhorar": st.column_config.NumberColumn(
                "pode melhorar", format="%.1f%%",
                help="A sobra como porcentagem do valor observado.",
            ),
        },
    )

    if porcentagens and any(p is not None for p in porcentagens):
        _grafico_das_folgas(com_folga, observados, alvo, porcentagens)


def _grafico_das_folgas(variaveis, observados, alvo, porcentagens):
    """
    A diferença entre o observado e o que as referências usam, em barras.

    Pedido da Profa. Lidia em 09/11/2026. As barras são em porcentagem do
    observado, e não no valor de cada variável, porque dias e dólares no mesmo
    eixo achatariam a variável de escala menor até sumir.
    """
    pares = [(v, p) for v, p in zip(variaveis, porcentagens) if p is not None]
    nomes = [v for v, _ in pares]
    valores = [p for _, p in pares]

    figura = go.Figure(go.Bar(
        x=valores,
        y=nomes,
        orientation="h",
        marker_color=COR_INEFICIENTE,
        text=[f"{p:.1f}%".replace(".", ",") for p in valores],
        textposition="outside",
        customdata=[[observados[v], alvo[v]] for v in nomes],
        hovertemplate=(
            "%{y}<br>observado: %{customdata[0]:,.4f}"
            "<br>referências usam: %{customdata[1]:,.4f}"
            "<br>pode melhorar: %{x:.1f}%<extra></extra>"
        ),
    ))
    figura.update_layout(
        height=90 + 45 * len(nomes),
        margin=dict(l=10, r=40, t=10, b=30),
        xaxis=dict(title="quanto pode melhorar (% do observado)",
                   ticksuffix="%", range=[0, max(valores) * 1.25 or 1]),
        yaxis=dict(autorange="reversed"),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    st.plotly_chart(figura, width="stretch", config={"displayModeBar": False})


def _bloco_folgas_do_conjunto(resultado, tabela_de_dados):
    """
    Quanto ainda dá para melhorar pelas folgas, no conjunto inteiro.

    É a seção de mesmo nome do PDF, trazida para a tela a pedido de Julia em
    09/11/2026, com a mesma conta (`relatorio.melhorias_pelas_folgas`) e as
    mesmas duas partes: por variável, onde estão as folgas; por unidade, cada
    folga em barra. As barras vão de 0 a 100%, como no PDF, para que a mesma
    largura queira dizer a mesma coisa em todas as linhas.

    A parte por unidade fica fechada num expansor: com 23 unidades ela é
    longa, e o detalhe de uma unidade só já está logo abaixo, em "Uma DMU de
    cada vez".
    """
    melhorias = melhorias_pelas_folgas(resultado, tabela_de_dados)
    if not melhorias:
        return

    # A linha de separação vem daqui, e não de pagina_resultados, para não
    # sobrar uma linha dupla quando o bloco não aparece.
    st.divider()
    st.subheader("Quanto ainda dá para melhorar pelas folgas")
    st.markdown(
        "A folga é o que sobra depois do ajuste do índice de eficiência: mesmo "
        "chegando à fronteira, a unidade ainda poderia reduzir mais um input "
        "(ou aumentar mais um output), porque as unidades de referência fazem "
        "o mesmo com isso. Cada barra mostra essa sobra em porcentagem do "
        "valor que a unidade tem hoje. A barra cheia seria 100%."
    )

    barra = st.column_config.ProgressColumn(
        "quanto", format="percent", min_value=0, max_value=1,
    )

    # --- Por variável -------------------------------------------------------
    total = len(resultado.indices)
    por_variavel = {}
    for m in melhorias:
        por_variavel.setdefault(m["variavel"], []).append(m)
    ordem = sorted(por_variavel, key=lambda v: -len(por_variavel[v]))

    st.markdown("**Onde estão as folgas**")
    st.dataframe(
        pd.DataFrame({
            "variável": ordem,
            "pode": [por_variavel[v][0]["verbo"] for v in ordem],
            "quanto": [
                sum(m["pct"] for m in por_variavel[v]) / len(por_variavel[v])
                for v in ordem
            ],
            "unidades com folga": [
                f"{len(por_variavel[v])} de {total}" for v in ordem
            ],
        }),
        width="stretch",
        hide_index=True,
        column_config={
            "quanto": st.column_config.ProgressColumn(
                "quanto, em média", format="percent", min_value=0, max_value=1,
                help="A média, entre as unidades com folga nessa variável, da "
                     "sobra como porcentagem do valor observado.",
            ),
        },
    )

    maior = max(melhorias, key=lambda m: m["pct"])
    porcentagem = f"{maior['pct'] * 100:.1f}%".replace(".", ",")
    st.caption(
        f"A variável com folga em mais unidades é {ordem[0]}. A maior folga "
        f"relativa é a de {maior['unidade']} em {maior['variavel']}: dá para "
        f"{maior['verbo']} {porcentagem} do valor atual além do que o índice "
        f"já pede."
    )

    # --- Por unidade --------------------------------------------------------
    with st.expander("Folga por unidade"):
        st.dataframe(
            pd.DataFrame({
                "unidade": [str(m["unidade"]) for m in melhorias],
                "variável": [m["variavel"] for m in melhorias],
                "pode": [m["verbo"] for m in melhorias],
                "quanto": [m["pct"] for m in melhorias],
                "sobra": [m["folga"] for m in melhorias],
                "observado": [m["observado"] for m in melhorias],
            }),
            width="stretch",
            hide_index=True,
            column_config={"quanto": barra},
        )


def _bloco_detalhe(resultado, tabela_de_dados):
    """Uma DMU por vez: quanto falta em cada variável e contra quem ela é comparada."""
    st.subheader("Uma DMU de cada vez")

    config = resultado.configuracao
    coluna_id = config.coluna_id
    unidades = list(resultado.indices_ordenados()[coluna_id])

    escolhida = st.selectbox(
        "Unidade", options=unidades, key="dmu_em_detalhe"
    )

    linha = resultado.indices.loc[resultado.indices[coluna_id] == escolhida].iloc[0]

    esquerda, direita = st.columns([2, 1], gap="medium")

    with esquerda:
        papeis = _papel_de_cada_variavel(config)
        variaveis = list(papeis)

        observados = None
        if tabela_de_dados is not None:
            fonte = tabela_de_dados.set_index(coluna_id)
            observados = {
                nome: float(fonte.loc[escolhida, nome]) for nome in variaveis
            }

        alvos = resultado.alvos.loc[resultado.alvos[coluna_id] == escolhida]
        folgas = resultado.folgas.loc[resultado.folgas[coluna_id] == escolhida]

        valor_alvo = {n: float(alvos[n].iloc[0]) for n in variaveis}
        valor_folga = {n: float(folgas[n].iloc[0]) for n in variaveis}
        projetado = {
            n: _ponto_do_indice(valor_alvo[n], valor_folga[n], papeis[n])
            for n in variaveis
        }

        # As duas tabelas abaixo mostram a mesma unidade, mas respondem a
        # perguntas diferentes, e por isso não podem ficar na mesma tabela.
        #
        # A primeira é o que o ÍNDICE diz: ele move ao mesmo tempo as
        # variáveis da orientação, e só elas. A segunda é o que a FOLGA diz:
        # o que ainda sobra depois desse movimento, e que não está no índice.
        #
        # Juntas numa tabela só, as duas viram uma frase condicional que o
        # modelo não afirma. Quem lê "parada: 6,62 -> 1,07" na mesma linha do
        # alvo de barris entende que precisa cortar a parada para crescer, e
        # não precisa: são dois achados que se somam, não um que depende do
        # outro. Conferido na base de navios: mexer numa variável que tem
        # folga não muda o beta nem o alvo dos outputs.
        movidas = [n for n in variaveis if n in _variaveis_que_o_indice_move(config)]
        _tabela_dos_alvos(movidas, papeis, observados, projetado)
        _tabela_das_folgas(variaveis, papeis, observados, valor_alvo, valor_folga)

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
                pares[["referencia", "lambda"]],
                width="stretch",
                hide_index=True,
                column_config={
                    "lambda": st.column_config.NumberColumn(
                        "Lambda (λ)", format="%.4f"
                    ),
                },
            )

        valor = linha["indice_eficiencia"]
        st.metric(
            "Índice de eficiência",
            "não resolvido" if pd.isna(valor) else f"{valor:.4f}",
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
    st.subheader("Exportar")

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
        "Cinco abas: a configuração que gerou os números, os índices de "
        "eficiência, as folgas, os alvos e os benchmarks."
    )

    direita.download_button(
        "Baixar CSV",
        data=resultado_em_csv(resultado),
        file_name=nome_de_arquivo(resultado, "csv"),
        mime="text/csv",
        width="stretch",
    )
    direita.caption(
        "Só os índices de eficiência, com o modelo, o tipo de retorno, a "
        "orientação e o tratamento em cada linha. CSV não tem abas, e quatro "
        "arquivos soltos seriam piores de usar do que um Excel só. Sai no "
        "formato que programas leem, com vírgula entre as colunas e ponto "
        "decimal: para abrir no Excel, use o botão ao lado."
    )

    st.caption(
        "O nome do arquivo traz o modelo, o tipo de retorno e, nos modelos "
        "radiais, a orientação e o tratamento; na DDF, a direção, quando não "
        "é a padrão. Assim dois downloads da mesma tarde não ficam "
        "indistinguíveis na pasta."
    )

    # O PDF não sai daqui, e sim da página de relatório, porque ele leva a
    # leitura escrita por quem analisou. O botão é o caminho para lá, a
    # pedido de Julia em 22/10/2026: sem ele, quem chegava ao fim dos
    # resultados não sabia que o relatório existia.
    st.write("")
    st.markdown("**Relatório em PDF**")
    st.caption(
        "Com a sua leitura dos resultados, em duas versões: para quem conhece "
        "DEA e para quem não conhece."
    )
    navegacao.botao_ir_para_relatorio(
        "Montar o relatório", tipo="secondary", chave="ir_relatorio_resultados"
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

    _bloco_folgas_do_conjunto(resultado, calculo.tabela_calculada())

    st.divider()
    _bloco_detalhe(resultado, calculo.tabela_calculada())

    st.divider()
    _bloco_baixar(resultado)

    # Aqui ficava, até 22/10/2026, o cartão "Comparar os três modelos lado a
    # lado", anunciando uma função que ainda não existe. Saiu a pedido de
    # Julia, porque o texto dizia "fora do escopo deste semestre" e "etapa 6"
    # ao mesmo tempo, e a etapa 6 é deste semestre. Se a comparação entrar,
    # o lugar dela é aqui; `estilo.cartao_adiante` continua disponível.
