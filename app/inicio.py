"""
inicio.py — a página de entrada
================================

Segue a página 1 do mockup aprovado em 21/08/2026: abertura com o nome por
extenso, o quadro institucional, o convite para o exemplo pronto, os três
passos, a tabela de validação e o manual.

**Cinco textos do mockup foram corrigidos aqui**, porque descreviam coisas
que ainda não são verdade. O mockup era desenho, e desenho pode prometer; a
tela não pode. Cada correção está marcada com um comentário no lugar, e a
lista completa está no fim deste arquivo.

A tabela de validação não estava na estrutura original de abas. Ela entrou
porque a validação é o compromisso central da proposta e o argumento mais
forte contra software fechado, e por isso precisa de um lugar visível na
tela, não só no relatório.
"""

import streamlit as st

from app import estilo, navegacao, sobre
from app.carregar import ARQUIVO_DE_EXEMPLO, guardar_exemplo


# O estado de cada modelo, que alimenta a tabela de validação.
# Mexer aqui quando um modelo mudar de situação é o que mantém a promessa da
# proposta visível e honesta: nenhum modelo entra sem reproduzir um resultado
# de referência dentro da tolerância declarada.
VALIDACAO = [
    {
        "modelo": "DDF",
        "caso": "TCC de referência · 23 DMUs · produção offshore",
        "tolerancia": "0,010",
        "diferenca": "0,005",
        "etiqueta": ("Conferido", "conferido"),
    },
    {
        "modelo": "BCC",
        # Conferido em 25/09/2026 contra quatro Projetos Finais calculados no
        # SIAD. A maior diferença é a dos navios, que publicam duas casas na
        # escala de 0 a 1; nos outros três, publicados em porcentagem, ela
        # fica abaixo de 0,0001. Vale para a orientação a outputs: a inputs
        # não tem número publicado. Ver gabaritos/README.md.
        "caso": "4 TCCs de referência · 171 DMUs · orientação a outputs",
        "tolerancia": "0,010",
        "diferenca": "0,005",
        "etiqueta": ("Conferido", "conferido"),
    },
    {
        "modelo": "CCR",
        # Conferido em 09/10/2026 contra um Projeto Final calculado no SIAD,
        # Freitas Alves (2016). Em CRS o índice não muda com a orientação, então
        # o mesmo número publicado confere as duas. A maior diferença, 0,00005
        # na escala de 0 a 1, é a da ANHANGUERA-Campinas, que fica no meio da
        # última casa publicada. Ver gabaritos/README.md.
        "caso": "TCC de referência · 69 DMUs · as duas orientações",
        "tolerancia": "0,010",
        "diferenca": "0,00005",
        "etiqueta": ("Conferido", "conferido"),
    },
]


PASSOS = [
    (
        "PASSO 1",
        "Carregue a planilha",
        "Um arquivo CSV ou Excel, uma linha por DMU. O sistema lê e mostra a "
        "tabela na tela para você conferir antes de qualquer conta.",
    ),
    (
        "PASSO 2",
        "Diga o que é cada coluna",
        "Marque cada coluna como input, output desejável, output indesejável, "
        "identificador da DMU ou ignorada. Só isso define o problema.",
    ),
    (
        "PASSO 3",
        "Escolha o modelo e rode",
        "DDF, BCC ou CCR, com tipo de retorno e orientação em lista suspensa. "
        "O resultado traz índice de eficiência, folgas, benchmarks e alvos.",
    ),
]


# ===========================================================================
# Os pedaços da página
# ===========================================================================

def _aviso():
    """
    A tarja de situação, acima de tudo o mais.

    Diz o que já funciona antes de dizer o que falta. Um aviso que só nega,
    do tipo "em desenvolvimento", faz quem chega duvidar também da parte
    pronta, e a parte pronta aqui é o compromisso central da proposta: a DDF
    reproduz o gabarito. O detalhe fica na página "Saiba mais", a um clique,
    para a tela inicial não virar relatório de andamento.
    """
    # A chave dá ao CSS um jeito de achar só esta tarja (estilo.py,
    # .st-key-aviso_situacao): mais para cima e com letra menor.
    with st.container(key="aviso_situacao"):
        st.warning(sobre.RESUMO_DA_SITUACAO, icon="🚧")
    navegacao.link_para_sobre()
    st.write("")


def _abertura():
    """
    O nome, a expansão da sigla e a frase de abertura, centralizados.

    Até 09/11/2026 o quadro das instituições ficava à direita. A Profa. Lidia
    sugeriu levá-lo para o fim da página e dar o centro ao PANDEA, maior.
    """
    st.markdown(
        '<div class="pandea-abertura centro">'
        '<div class="pandea-olho">Iniciação Científica · Engenharia de Produção · UFF</div>'
        f"{estilo.simbolo()}"
        '<div class="nome">PANDEA</div>'
        '<div class="extenso">Plataforma Aberta de Análise por Envoltória '
        "de Dados</div>"
        '<div class="fio"></div>'
        '<p class="lede">Calcula eficiência por DEA a partir de uma planilha '
        "comum, no navegador, sem instalar nada e sem escrever uma linha de "
        "código. A formulação matemática é a mesma da literatura: o que se "
        "remove aqui é a barreira operacional, não o rigor.</p>"
        "</div>",
        unsafe_allow_html=True,
    )


def _instituicoes():
    """
    O quadro da UFF e do CNPq, no fim da página.

    09/11/2026: ganhou título de seção, como os outros blocos da página, e
    passou à largura cheia, com as duas instituições lado a lado e orientação
    e aluna numa faixa embaixo, cada uma com seu rótulo.
    """
    st.subheader("Realização e apoio")

    # A assinatura da UFF ja traz o nome da universidade por extenso, entao
    # o texto ao lado dela nomeia so a unidade. Repetir "Universidade
    # Federal Fluminense" em letra ao lado da marca que diz isso mesmo
    # seria dizer duas vezes a mesma coisa, uma delas em corpo menor.
    marca_uff = estilo.marca(
        "uff-vertical.svg", "UFF", "Universidade Federal Fluminense"
    )
    # O CNPq ainda nao tem arquivo oficial em app/marcas/, e por isso sai
    # tracejado. Ver app/marcas/LEIA-ME.md.
    marca_cnpq = estilo.marca("cnpq.png", "CNPq", "CNPq")

    st.markdown(
        '<div class="pandea-brasao">'
        '<div class="grade">'
        '<div class="linha">'
        f"{marca_uff}"
        '<div class="txt"><span class="rotulo">Realização</span>'
        "<b>Escola de Engenharia</b>"
        "Departamento de Engenharia de Produção</div>"
        "</div>"
        '<div class="linha">'
        f"{marca_cnpq}"
        '<div class="txt"><span class="rotulo">Apoio</span>'
        "<b>CNPq</b>"
        "Programa de Iniciação Científica</div>"
        "</div>"
        "</div>"
        '<div class="grade pe">'
        '<div><span class="rotulo">Orientação</span>'
        "Profa. Lidia Ângulo Meza, D.Sc.</div>"
        '<div><span class="rotulo">Aluna</span>'
        "Julia Gaspar Traiano</div>"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _convite():
    """
    A faixa do exemplo pronto.

    É a decisão de interface mais importante desta página. Quem trava no
    primeiro uso trava por não saber que forma a planilha deve ter, e um
    exemplo que abre num clique responde isso sem manual.
    """
    with st.container(key="faixa_convite"):
        st.markdown("### Nunca usou? Comece pelo exemplo.")
        # No mockup: "Dá para rodar e ver um resultado completo". Ainda não dá:
        # o cálculo pela tela é a quinzena 2. A frase foi ajustada para o que
        # o exemplo realmente faz hoje.
        st.markdown(
            "Abre a base de 23 embarcações, já pronta para classificar. Serve "
            "para ver a forma que a planilha precisa ter antes de mexer nos "
            "seus dados."
        )

        um, dois, _ = st.columns([1, 1, 1.4])
        if um.button(
            "Abrir exemplo pronto",
            type="primary",
            disabled=not ARQUIVO_DE_EXEMPLO.exists(),
            width="stretch",
        ):
            guardar_exemplo()
            navegacao.ir_para_dados()
        if dois.button("Carregar minha planilha", width="stretch"):
            navegacao.ir_para_dados()


def _passos():
    st.subheader("Como se usa, em três passos")
    st.caption("Manual completo no fim desta página.")

    colunas = st.columns(3, gap="small")
    for coluna, (numero, titulo, texto) in zip(colunas, PASSOS):
        coluna.markdown(
            f'<div class="pandea-passo">'
            f'<div class="n">{numero}</div>'
            f"<h4>{titulo}</h4>"
            f"<p>{texto}</p>"
            f"</div>",
            unsafe_allow_html=True,
        )

    # O roteiro clique a clique, da quinzena 8. Os três passos acima dizem o
    # que fazer; a página "Como usar" diz onde clicar.
    navegacao.link_para_como_usar()


def _validacao():
    st.subheader("Contra o que cada modelo foi conferido")
    st.caption(
        "Nenhum modelo entra na plataforma sem reproduzir um resultado de "
        "referência conhecido dentro da tolerância declarada. Esta tabela fica "
        "pública junto com o código."
    )

    linhas = []
    for item in VALIDACAO:
        texto, classe = item["etiqueta"]
        diferenca = item["diferenca"] or "&mdash;"
        linhas.append(
            f"<tr><td><b>{item['modelo']}</b></td>"
            f"<td>{item['caso']}</td>"
            f"<td class='num'>{item['tolerancia']}</td>"
            f"<td class='num'>{diferenca}</td>"
            f"<td>{estilo.etiqueta(texto, classe)}</td></tr>"
        )

    st.markdown(
        '<div class="pandea-moldura"><table class="pandea-tabela">'
        "<thead><tr><th>Modelo</th><th>Caso de referência</th>"
        "<th class='num'>Tolerância</th><th class='num'>Diferença máxima</th>"
        "<th>Situação</th></tr></thead>"
        f"<tbody>{''.join(linhas)}</tbody></table></div>",
        unsafe_allow_html=True,
    )
    st.caption(
        "Os casos de referência passam a rodar sozinhos a cada alteração no "
        "programa a partir da terceira quinzena. Um ajuste no CCR que estrague "
        "o cálculo da DDF aparece no mesmo dia."
    )


def _manual():
    with st.expander("Manual de uso"):
        st.markdown("##### Como a planilha precisa estar")
        # No mockup: "o sistema reconhece o formato brasileiro sozinho". Passou
        # a reconhecer na T3 da quinzena 6 (22/10/2026), e só então a frase
        # entrou aqui: prometer antes faria a pessoa culpar os próprios dados
        # quando a leitura falhasse.
        st.markdown(
            "Uma linha por DMU e uma coluna por variável. A primeira linha é o "
            "cabeçalho com o nome de cada coluna. Colunas que não entram na "
            "análise podem ficar na planilha: basta marcá-las como ignoradas.\n\n"
            "O sistema reconhece sozinho o formato brasileiro: o CSV que o "
            "Excel em português grava, com ponto e vírgula e vírgula decimal, "
            "e o código com zero à esquerda, como 001. Linha ou coluna "
            "inteiramente vazia é descartada. O que ele ajustar aparece logo "
            "abaixo da planilha lida."
        )

        st.markdown("##### O que cada tipo de coluna significa")
        st.markdown(
            "**Input** é o que se consome e se quer reduzir. "
            "**Output desejável** é o que se produz e se quer aumentar. "
            "**Output indesejável** é subproduto que acompanha a produção e se "
            "quer reduzir. **Identificador da DMU** é a coluna que dá nome a "
            "cada unidade, com um valor diferente por linha. **Ignorada** é "
            "coluna que fica na planilha mas não entra na conta."
        )

        st.markdown("##### Como ler o resultado")
        # No mockup: "O índice de eficiência vai de 0 a 1, e 1 significa estar
        # na fronteira". Isso vale para os modelos radiais, mas não para a DDF,
        # que e o unico modelo implementado. As duas escalas correm em sentidos
        # opostos.
        st.markdown(
            "O **índice de eficiência** diz o quanto a unidade está longe da "
            "fronteira, mas a escala depende do modelo: na DDF o valor é o β, "
            "e **zero** "
            "significa eficiente; no BCC e no CCR o valor vai até 1, e é **1** "
            "que significa eficiente. Por isso o resultado traz sempre, ao "
            "lado, uma indicação de eficiente ou não, que vale igual para os "
            "três.\n\n"
            "As **folgas** são o que ainda sobra para cortar depois do ajuste "
            "proporcional. Os **benchmarks** são as unidades eficientes que "
            "servem de referência para aquela DMU. Os **alvos** são os valores "
            "que cada variável precisaria ter para a unidade chegar à fronteira."
        )

        st.markdown("##### Se der erro")
        # No mockup: o ajuste corrige "separador, decimal e planilha". Hoje
        # corrige linhas a pular e aba.
        st.markdown(
            "A mensagem diz qual linha ou coluna causou o problema e o que "
            "fazer. Se a leitura sair errada mesmo assim, o botão **Ajustar "
            "leitura**, na página de dados, permite pular linhas de título no "
            "topo e escolher outra aba do arquivo."
        )


# ===========================================================================
# A página
# ===========================================================================

def pagina_inicio():
    """Monta a página inicial."""
    _aviso()
    _abertura()
    st.divider()
    _convite()
    st.write("")
    _passos()
    st.divider()
    _validacao()
    st.divider()
    _manual()
    st.divider()
    _instituicoes()


# ===========================================================================
# O que foi corrigido em relação ao mockup, e por quê
# ===========================================================================
#
# O mockup foi aprovado como desenho, e desenho pode descrever o destino. Uma
# tela publicada, não: o que ela afirma, o usuário cobra. Cinco frases mudaram.
#
# 1. "Dá para rodar e ver um resultado completo"  ->  o exemplo abre a base
#    pronta para classificar. O cálculo pela tela é a quinzena 2.
# 2. "O sistema reconhece o formato brasileiro sozinho"  ->  por enquanto os
#    números precisam usar ponto decimal. Se prometêssemos, a pessoa culparia
#    os próprios dados quando a leitura falhasse.
# 3. "O índice vai de 0 a 1, e 1 significa estar na fronteira"  ->  vale para
#    os modelos radiais, mas não para a DDF, onde zero é que é eficiente. As
#    escalas correm em sentidos opostos, e o manual precisa dizer isso.
# 4. "Corrigir separador, decimal e planilha do arquivo"  ->  hoje o ajuste
#    pula linhas do topo e escolhe a aba.
# 5. BCC "Em implementação"  ->  "Não iniciado". Começava na quinzena 4, e
#    passou a "Conferido" em 25/09/2026. O CCR passou de "Não iniciado" a
#    "Conferido" em 09/10/2026.
#
# Também entrou o papel "ignorada" na descrição das colunas, que não existia
# no mockup e passou a existir na ferramenta.
