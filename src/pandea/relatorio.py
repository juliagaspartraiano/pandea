"""
relatorio.py — o resultado como documento em PDF
================================================

Este arquivo faz parte da BIBLIOTECA (o núcleo de cálculo do sistema).
Lugar definitivo dele no projeto: src/pandea/relatorio.py

Responsabilidade: transformar um resultado num documento para ler, imprimir e
anexar. Ele NÃO calcula nada: recebe o `ResultadoDEA` pronto, mais o texto que
a pessoa escreveu, e devolve os bytes do PDF. É a T7 da quinzena 6.

Mora na biblioteca, e não na tela, pela mesma razão do Excel e do CSV em
`io.py`: um notebook pode gerar o mesmo relatório, sem abrir navegador.

As seções seguem a página 4 do mockup aprovado em 21/08/2026:

    Configuração          como o cálculo foi feito, com o tratamento do
                          indesejável e os problemas declarados dele
    Resumo                quantas unidades, quantas na fronteira
    Leitura dos resultados   o texto escrito por quem analisou
    Índices de eficiência a tabela completa e o gráfico
    Folgas, alvos e benchmarks
    Dados de entrada      a tabela como foi lida
    Validação             contra o que o modelo foi conferido

Três decisões, registradas aqui para quem mexer depois:

**A biblioteca de PDF é a fpdf2**, decidida por Julia em 22/10/2026 entre
quatro saídas (fpdf2, reportlab, HTML para o navegador imprimir, Word). É
Python puro e pequena, e o relatório tem cinco seções e algumas tabelas.

**O gráfico é desenhado aqui, com retângulos**, e não é o do Plotly que a tela
mostra. Transformar o gráfico do Plotly em imagem pede o kaleido, que pede o
Chrome, e o servidor do Streamlit Community Cloud não tem Chrome. Um gráfico
de barras é uma lista de retângulos, e as cores são as mesmas de `viz.py`.

**A fonte é a Liberation Sans, guardada em `fontes/`**, desde 09/11/2026.
Até então era a Helvetica que vem com a fpdf2, que não escreve letra grega, e
o β saía como "beta". A Profa. Lidia pediu o β ao lado do beta e a conta da
eficiência com ele, e Julia escolheu trazer uma fonte que o escreve. A
Liberation Sans tem as mesmas medidas da Helvetica, então nada muda de lugar
na página, e a licença dela (SIL Open Font License, em `fontes/LICENSE`)
permite levá-la junto com o programa. O que nem ela escreve (emoji no texto
da pessoa, por exemplo) vira "?" em `_texto`, em vez de o PDF falhar.
"""

from datetime import date
from functools import lru_cache
from pathlib import Path

import pandas as pd
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from pandea import explicacao
from pandea.contrato import INDICE_MENOR_E_MELHOR, NOME_DO_MODELO
from pandea.ddf import AVISO_DA_EFICIENCIA, CONVERSAO_DA_EFICIENCIA
from pandea.io import _tabela_da_configuracao, benchmarks_numa_linha
from pandea.viz import COR_EFICIENTE, COR_FRACA, COR_INEFICIENTE


# O que pode entrar no documento, com o padrão de cada um. É a lista `ITENS`
# da página de relatório; a tela passa as escolhas da pessoa por estas chaves.
ITENS_DO_RELATORIO = {
    "configuracao": True,
    "indices": True,
    "grafico": True,
    "detalhe": True,
    "dados": False,
    "validacao": True,
}

# Para quem é o relatório. Decidido por Julia em 22/10/2026: dois níveis, e a
# pergunta é sobre quem vai LER, e não sobre quanto sabe quem gera o PDF.
PUBLICOS = {
    "tecnico": "Quem conhece DEA",
    "leigo": "Quem não conhece DEA",
}

_COR_DA_SITUACAO = {
    "eficiente": COR_EFICIENTE,
    "fracamente eficiente": COR_FRACA,
    "ineficiente": COR_INEFICIENTE,
}
_COR_SEM_SOLUCAO = "#9E9E9E"
_COR_DO_TITULO = "#1F3A5F"

# A fonte do relatório e os quatro estilos dela. O nome "Pandea" é só como a
# fpdf2 a chama por dentro.
FONTE = "Pandea"
_PASTA_DAS_FONTES = Path(__file__).resolve().parent / "fontes"
_ARQUIVOS_DA_FONTE = {
    "": "LiberationSans-Regular.ttf",
    "B": "LiberationSans-Bold.ttf",
    "I": "LiberationSans-Italic.ttf",
    "BI": "LiberationSans-BoldItalic.ttf",
}


@lru_cache(maxsize=1)
def _letras_da_fonte():
    """Os caracteres que a fonte sabe desenhar, lidos do próprio arquivo."""
    from fontTools.ttLib import TTFont

    arquivo = _PASTA_DAS_FONTES / _ARQUIVOS_DA_FONTE[""]
    return frozenset(TTFont(arquivo).getBestCmap())


def _texto(valor):
    """
    O texto pronto para a fonte: o que ela não desenha vira '?'.

    O beta sai como "Beta (β)", igual à tela e ao Excel, que é como as frases
    da biblioteca já o escrevem. Julia preferiu assim em 09/11/2026, em vez de
    trocar a palavra pela letra só no relatório.
    """
    letras = _letras_da_fonte()
    return "".join(
        c if ord(c) in letras or c in "\n\t" else "?" for c in str(valor)
    )


def _numero(valor, casas=4):
    """Um número no jeito brasileiro: vírgula decimal e ponto de milhar."""
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return "-"
    if isinstance(valor, (bool,)):
        return "sim" if valor else "não"
    if not isinstance(valor, (int, float)):
        return _texto(valor)
    escrito = f"{valor:,.{casas}f}"
    return escrito.replace(",", "_").replace(".", ",").replace("_", ".")


def _rgb(cor):
    cor = cor.lstrip("#")
    return tuple(int(cor[i:i + 2], 16) for i in (0, 2, 4))


class _Documento(FPDF):
    """A página A4 com o rodapé do PANDEA e o número da página."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for estilo, arquivo in _ARQUIVOS_DA_FONTE.items():
            self.add_font(FONTE, style=estilo, fname=str(_PASTA_DAS_FONTES / arquivo))

    def footer(self):
        self.set_y(-12)
        self.set_font(FONTE, size=7)
        self.set_text_color(120, 120, 120)
        self.cell(
            0, 5,
            _texto(f"PANDEA · Plataforma Aberta de Análise por Envoltória de Dados · página {self.page_no()}"),
            align="C",
        )
        self.set_text_color(0, 0, 0)


# ===========================================================================
# As seções
# ===========================================================================

def _titulo_de_secao(pdf, titulo):
    pdf.ln(4)
    if pdf.get_y() > pdf.h - 40:
        pdf.add_page()
    pdf.set_font(FONTE, style="B", size=12)
    pdf.set_text_color(*_rgb(_COR_DO_TITULO))
    pdf.cell(0, 8, _texto(titulo), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_draw_color(*_rgb(_COR_DO_TITULO))
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.set_text_color(0, 0, 0)
    pdf.set_draw_color(0, 0, 0)
    pdf.ln(2)


def _paragrafo(pdf, texto, tamanho=10, estilo=""):
    pdf.set_font(FONTE, style=estilo, size=tamanho)
    pdf.multi_cell(0, 5, _texto(texto), new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def _tabela(pdf, cabecalho, linhas, larguras=None, tamanho=8, alinhar_numeros=True):
    """
    Uma tabela que quebra de página sozinha e repete o cabeçalho.

    `linhas` já vem com os valores escritos como texto.
    """
    pdf.set_font(FONTE, size=tamanho)
    # A tabela pinta o fundo com a cor de preenchimento corrente; sem isto,
    # herdaria a cor da última barra do gráfico.
    pdf.set_fill_color(255, 255, 255)
    with pdf.table(
        col_widths=larguras,
        line_height=tamanho * 0.55,
        first_row_as_headings=True,
        repeat_headings=1,
        borders_layout="HORIZONTAL_LINES",
        text_align="LEFT",
    ) as tabela:
        linha = tabela.row()
        for titulo in cabecalho:
            linha.cell(_texto(titulo))
        for valores in linhas:
            linha = tabela.row()
            for valor in valores:
                linha.cell(_texto(valor))
    pdf.ln(2)


def _quadro_do_modelo(pdf, resultado):
    """
    O modelo usado, em destaque, logo abaixo do título.

    Pedido da Profa. Lidia em 09/11/2026: o modelo aparecia só numa linha
    cinza depois de "Sobre os dados", e é ele que diz como ler todo o resto
    do documento. Agora vem antes dos dados, num quadro com fundo claro: o
    nome do modelo em corpo maior e, abaixo, retorno, orientação e tratamento.
    """
    config = resultado.configuracao
    nome = NOME_DO_MODELO[config.modelo]
    resto = config.descricao()[len(nome):].lstrip(", ")
    resto = resto[:1].upper() + resto[1:]

    x, y = pdf.l_margin, pdf.get_y()
    largura = pdf.w - pdf.l_margin - pdf.r_margin
    pdf.set_font(FONTE, size=9)
    linhas_do_resto = len(pdf.multi_cell(largura - 10, 4.5, _texto(resto),
                                         dry_run=True, output="LINES"))
    altura = 6 + 7 + linhas_do_resto * 4.5 + 4

    pdf.set_fill_color(*_rgb("#EAF0F6"))
    pdf.set_draw_color(*_rgb(_COR_DO_TITULO))
    pdf.rect(x, y, largura, altura, style="DF")
    pdf.set_fill_color(*_rgb(_COR_DO_TITULO))
    pdf.rect(x, y, 1.6, altura, style="F")

    pdf.set_xy(x + 5, y + 3)
    pdf.set_font(FONTE, style="B", size=7.5)
    pdf.set_text_color(*_rgb(_COR_DO_TITULO))
    pdf.cell(0, 4, _texto("MODELO USADO"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(x + 5)
    pdf.set_font(FONTE, style="B", size=14)
    pdf.cell(0, 8, _texto(nome), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)
    pdf.set_x(x + 5)
    pdf.set_font(FONTE, size=9)
    pdf.multi_cell(largura - 10, 4.5, _texto(resto),
                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_draw_color(0, 0, 0)
    pdf.set_fill_color(255, 255, 255)
    pdf.set_y(y + altura)


def _secao_configuracao(pdf, resultado, problemas_do_tratamento):
    _titulo_de_secao(pdf, "Configuração")
    tabela = _tabela_da_configuracao(resultado)
    linhas = [(item, _numero(valor, 0) if isinstance(valor, int) else valor)
              for item, valor in zip(tabela["item"], tabela["valor"])]
    _tabela(pdf, ["Item", "Valor"], linhas, larguras=(45, 135), tamanho=8)

    if resultado.configuracao.tratamento_indesejavel and problemas_do_tratamento:
        _paragrafo(
            pdf,
            "Problemas declarados do tratamento escolhido, conforme a regra de "
            "21/08/2026 (a DDF é a formulação adequada para output indesejável):",
            tamanho=9, estilo="B",
        )
        for problema in problemas_do_tratamento:
            _paragrafo(pdf, f"- {problema}", tamanho=9)


def _secao_resumo(pdf, resultado):
    _titulo_de_secao(pdf, "Resumo")
    resumo = resultado.resumo()
    partes = [
        f"{resumo['dmus']} unidades avaliadas",
        f"{resumo['fortemente_eficientes']} eficientes",
    ]
    if resumo["fracamente_eficientes"]:
        quais = ", ".join(str(q) for q in resumo["quais_fracamente_eficientes"])
        partes.append(f"{resumo['fracamente_eficientes']} fracamente eficientes ({quais})")
    partes.append(f"{resumo['ineficientes']} ineficientes")
    _paragrafo(pdf, "; ".join(partes) + ".")
    _paragrafo(pdf, resumo["leitura_do_indice"], tamanho=9)
    for aviso in resultado.avisos:
        texto = " ".join(l.strip() for l in aviso.splitlines() if l.strip())
        _paragrafo(pdf, f"Aviso: {texto}", tamanho=9)


def _secao_leitura(pdf, leitura):
    _titulo_de_secao(pdf, "Leitura dos resultados")
    if leitura and leitura.strip():
        _paragrafo(pdf, leitura.strip())
    else:
        _paragrafo(
            pdf,
            "Nenhuma leitura foi escrita. A ferramenta descreve os números; a "
            "interpretação é de quem analisa.",
            tamanho=9, estilo="I",
        )


def _secao_indices(pdf, resultado):
    _titulo_de_secao(pdf, "Índices de eficiência")
    coluna = resultado.configuracao.coluna_id
    ordenados = resultado.indices_ordenados()

    # Na DDF, o beta e a eficiência entre 0 e 1 lado a lado, como na tela
    # desde 23/10/2026. Até a T5 da quinzena 7 o PDF só trazia o beta.
    if "eficiencia" in ordenados.columns:
        linhas = [
            (linha[coluna], _numero(linha["indice_eficiencia"]),
             _numero(linha["eficiencia"]), linha["situacao"])
            for _, linha in ordenados.iterrows()
        ]
        _tabela(pdf, [coluna, "Beta (β)", resultado.nome_da_eficiencia().capitalize(), "Situação"], linhas,
                larguras=(55, 40, 40, 45))
        _paragrafo(pdf, CONVERSAO_DA_EFICIENCIA, tamanho=8, estilo="I")
        _paragrafo(pdf, AVISO_DA_EFICIENCIA, tamanho=8, estilo="I")
        return

    linhas = [
        (linha[coluna], _numero(linha["indice_eficiencia"]), linha["situacao"])
        for _, linha in ordenados.iterrows()
    ]
    _tabela(pdf, [coluna, "Índice de eficiência", "Situação"], linhas,
            larguras=(70, 50, 60))


def _secao_grafico(pdf, resultado, legenda=None, em_porcentagem=False):
    """
    As barras, uma por unidade, na ordem da tabela de índices.

    Nos radiais a barra vai de 0 a 1, e a eficiente chega ao fim. Na DDF a
    barra é o beta, e a eficiente não tem barra: quanto maior, mais longe da
    fronteira. A frase de baixo diz qual dos dois é, pelo `como_ler_o_indice`.
    """
    _titulo_de_secao(pdf, "Distância até a fronteira")
    coluna = resultado.configuracao.coluna_id
    ordenados = resultado.indices_ordenados()
    valores = ordenados["indice_eficiencia"]
    maximo = valores.max() if pd.notna(valores.max()) and valores.max() > 0 else 1

    # A legenda.
    pdf.set_font(FONTE, size=8)
    for rotulo, cor in (("Eficiente", COR_EFICIENTE),
                        ("Fracamente eficiente", COR_FRACA),
                        ("Ineficiente", COR_INEFICIENTE)):
        pdf.set_fill_color(*_rgb(cor))
        pdf.rect(pdf.get_x(), pdf.get_y() + 1.2, 3, 3, style="F")
        pdf.set_x(pdf.get_x() + 4)
        pdf.cell(pdf.get_string_width(_texto(rotulo)) + 6, 5, _texto(rotulo))
    pdf.ln(7)

    altura = 4 if len(ordenados) <= 40 else 3
    largura_rotulo = 35
    largura_total = pdf.w - pdf.l_margin - pdf.r_margin - largura_rotulo - 18
    pdf.set_font(FONTE, size=6 if altura == 3 else 7)

    for _, linha in ordenados.iterrows():
        if pdf.get_y() + altura > pdf.h - 18:
            pdf.add_page()
        y = pdf.get_y()
        pdf.set_xy(pdf.l_margin, y)
        pdf.cell(largura_rotulo - 2, altura, _texto(linha[coluna])[:24], align="R")
        valor = linha["indice_eficiencia"]
        zero = pdf.l_margin + largura_rotulo
        # A linha do zero, em cinza, para o losango de quem não tem barra ter
        # onde se apoiar.
        pdf.set_draw_color(170, 170, 170)
        pdf.line(zero, y, zero, y + altura)
        pdf.set_draw_color(0, 0, 0)
        if pd.notna(valor):
            cor = _COR_DA_SITUACAO.get(linha["situacao"], _COR_SEM_SOLUCAO)
            pdf.set_fill_color(*_rgb(cor))
            comprimento = max(float(valor) / maximo * largura_total, 0)
            # Na versão para quem não conhece DEA, o número sai em
            # porcentagem, que é como o texto da explicação o descreve.
            rotulo = explicacao._pct(valor) if em_porcentagem else _numero(valor)
            if comprimento > 0:
                pdf.rect(zero, y + 0.5, comprimento, altura - 1, style="F")
            elif linha["situacao"] in _COR_DA_SITUACAO and linha["situacao"] != "ineficiente":
                # Na DDF, quem está na fronteira tem beta 0 e não tem barra.
                # Um losango na cor dela, centrado na linha do zero, marca o
                # lugar, como no gráfico da tela. Centrado, e não começando no
                # zero: um quadrado começando no zero tem largura, e parecia
                # uma barra maior que a de uma unidade com 0,6% (Julia,
                # 22/10/2026). A situação vai escrita ao lado do número.
                meio = (altura - 1) / 2
                centro_y = y + altura / 2
                pdf.polygon(
                    [(zero, centro_y - meio), (zero + meio, centro_y),
                     (zero, centro_y + meio), (zero - meio, centro_y)],
                    style="F",
                )
                comprimento = meio
                rotulo = f"{rotulo}  {linha['situacao']}"
            pdf.set_xy(zero + comprimento + 1, y)
            pdf.cell(40, altura, _texto(rotulo))
        pdf.set_xy(pdf.l_margin, y + altura)

    pdf.set_fill_color(255, 255, 255)
    pdf.ln(2)
    _paragrafo(pdf, legenda or resultado.como_ler_o_indice(), tamanho=8, estilo="I")


# As cores das barras de folga: uma por variável, a pedido de Julia em
# 09/11/2026, para a mesma variável ter a mesma cor em todas as unidades e na
# parte "Onde estão as folgas". Ficam de fora o verde, o amarelo e o vermelho
# do gráfico de distância, porque aqui a barra é tamanho de melhoria, não
# juízo sobre a unidade. Com mais variáveis que cores, a lista recomeça.
_CORES_DAS_FOLGAS = (
    "#1F6FA8",  # azul
    "#C05F1E",  # laranja
    "#6A4C93",  # roxo
    "#138D90",  # verde-azulado
    "#B5487A",  # rosa
    "#8A5E14",  # latão
    "#4E6076",  # cinza-azulado
)
_COR_DO_TRILHO = "#E4EAF0"
# A faixa atrás do nome de cada unidade e o fio que fecha o bloco dela, para
# separar uma unidade da outra (pedido de Julia em 09/11/2026).
_COR_DA_FAIXA = "#EEF2F6"
_COR_DO_FIO = "#C9D3DD"


def melhorias_pelas_folgas(resultado, dados):
    """
    Cada folga diferente de zero, como melhoria em porcentagem do observado.

    Devolve uma lista de dicionários (unidade, variavel, verbo, folga,
    observado, pct), na ordem da tabela de índices. Input e output indesejável
    se REDUZEM; output desejável se AUMENTA. Folga sem observado (ou com
    observado zero) fica de fora, porque não há porcentagem a dar.

    É pública porque a tela de Resultados mostra a mesma leitura (pedido de
    Julia em 09/11/2026), e as duas precisam dar os mesmos números.
    """
    config = resultado.configuracao
    coluna = config.coluna_id
    if resultado.folgas is None or dados is None or coluna not in dados.columns:
        return []
    verbo = {n: "reduzir" for n in config.inputs}
    verbo.update({n: "reduzir" for n in config.outputs_indesejaveis})
    verbo.update({n: "aumentar" for n in config.outputs_bons})

    observados = dados.set_index(coluna)
    folgas = resultado.folgas.set_index(coluna)
    melhorias = []
    for unidade in resultado.indices_ordenados()[coluna]:
        if unidade not in folgas.index:
            continue
        for variavel in [c for c in folgas.columns if c in verbo]:
            folga = folgas.loc[unidade, variavel]
            try:
                observado = float(observados.loc[unidade, variavel])
            except (KeyError, TypeError, ValueError):
                continue
            if pd.isna(folga) or not observado or abs(folga / observado) < 0.0005:
                continue
            melhorias.append({
                "unidade": unidade, "variavel": variavel,
                "verbo": verbo[variavel], "folga": abs(float(folga)),
                "observado": observado,
                "pct": abs(float(folga)) / abs(observado),
            })
    return melhorias


def _barra(pdf, x, y, largura, altura, fracao, cor=_CORES_DAS_FOLGAS[0]):
    """Um trilho cinza de 0 a 100% com a parte preenchida na cor dada."""
    pdf.set_fill_color(*_rgb(_COR_DO_TRILHO))
    pdf.rect(x, y, largura, altura, style="F")
    pdf.set_fill_color(*_rgb(cor))
    pdf.rect(x, y, max(min(fracao, 1), 0) * largura, altura, style="F")
    pdf.set_fill_color(255, 255, 255)


def _secao_melhoria_pelas_folgas(pdf, resultado, dados):
    """
    Quanto cada unidade ainda pode melhorar pelas folgas, em barras.

    Pedido de Julia em 09/11/2026, a partir da sugestão da Profa. Lidia: a
    porcentagem entre parênteses na tabela de folgas ficava difícil de ler.
    Aqui a tabela fica só com os números, e a leitura vem em duas partes:

    1. por variável: em quantas unidades ela tem folga e quanto, em média, dá
       para melhorar. É o que diz onde está a sobra do conjunto;
    2. por unidade: uma barra de 0 a 100% para cada folga, com a frase
       "pode reduzir 84%: 5,55 dos 6,62 observados".

    As barras vão de 0 a 100% sempre, e não até a maior folga, para que a
    mesma largura queira dizer a mesma coisa em todas as linhas.
    """
    melhorias = melhorias_pelas_folgas(resultado, dados)
    if not melhorias:
        return

    _titulo_de_secao(pdf, "Quanto ainda dá para melhorar pelas folgas")
    _paragrafo(
        pdf,
        "A folga é o que sobra depois do ajuste do índice de eficiência: mesmo "
        "chegando à fronteira, a unidade ainda poderia reduzir mais um input "
        "(ou aumentar mais um output), porque as unidades de referência fazem "
        "o mesmo com isso. Cada barra mostra essa sobra em porcentagem do "
        "valor que a unidade tem hoje. A barra cheia seria 100%.",
        tamanho=9,
    )
    pdf.ln(2)

    largura_util = pdf.w - pdf.l_margin - pdf.r_margin
    largura_rotulo = 56
    largura_barra = 50

    # --- 1. Por variável ----------------------------------------------------
    total = len(resultado.indices)
    pdf.set_font(FONTE, style="B", size=9)
    pdf.cell(0, 5, _texto("Onde estão as folgas"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)
    por_variavel = {}
    for m in melhorias:
        por_variavel.setdefault(m["variavel"], []).append(m)
    ordem = sorted(por_variavel, key=lambda v: -len(por_variavel[v]))
    cor_de = {
        v: _CORES_DAS_FOLGAS[i % len(_CORES_DAS_FOLGAS)]
        for i, v in enumerate(ordem)
    }
    pdf.set_font(FONTE, size=8)
    for variavel in ordem:
        grupo = por_variavel[variavel]
        media = sum(m["pct"] for m in grupo) / len(grupo)
        y = pdf.get_y()
        pdf.set_xy(pdf.l_margin, y)
        pdf.cell(largura_rotulo - 2, 5, _texto(variavel)[:40])
        _barra(pdf, pdf.l_margin + largura_rotulo, y + 1, largura_barra, 3, media,
               cor_de[variavel])
        pdf.set_xy(pdf.l_margin + largura_rotulo + largura_barra + 3, y)
        n = len(grupo)
        pdf.cell(0, 5, _texto(
            f"{grupo[0]['verbo']} {explicacao._pct(media)} em média, "
            f"em {n} de {total} {'unidade' if n == 1 else 'unidades'}"
        ), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_y(y + 6)

    maior = max(melhorias, key=lambda m: m["pct"])
    pdf.ln(1)
    _paragrafo(
        pdf,
        f"A variável com folga em mais unidades é {ordem[0]}. A maior folga "
        f"relativa é a de {maior['unidade']} em {maior['variavel']}: dá para "
        f"{maior['verbo']} {explicacao._pct(maior['pct'])} do valor atual "
        f"além do que o índice já pede.",
        tamanho=8, estilo="I",
    )

    # --- 2. Por unidade -----------------------------------------------------
    pdf.ln(3)
    # O título não fica sozinho no pé da página: só começa aqui se couber
    # junto com o bloco da primeira unidade.
    primeira = melhorias[0]["unidade"]
    n_primeira = sum(1 for m in melhorias if m["unidade"] == primeira)
    if pdf.get_y() + 6 + 12 + 5 * n_primeira > pdf.h - 18:
        pdf.add_page()
    pdf.set_font(FONTE, style="B", size=9)
    pdf.cell(0, 5, _texto("Folga por unidade"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)
    unidades = []
    for m in melhorias:
        if m["unidade"] not in unidades:
            unidades.append(m["unidade"])
    for unidade in unidades:
        linhas = [m for m in melhorias if m["unidade"] == unidade]
        if pdf.get_y() + 12 + 5 * len(linhas) > pdf.h - 18:
            pdf.add_page()
        # O nome da unidade numa faixa clara, de margem a margem.
        pdf.set_fill_color(*_rgb(_COR_DA_FAIXA))
        pdf.set_font(FONTE, style="B", size=8.5)
        pdf.cell(0, 6, _texto(f" {unidade}"), fill=True,
                 new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_fill_color(255, 255, 255)
        pdf.ln(1)
        pdf.set_font(FONTE, size=8)
        for m in linhas:
            y = pdf.get_y()
            pdf.set_xy(pdf.l_margin + 4, y)
            pdf.cell(largura_rotulo - 6, 5, _texto(m["variavel"])[:38])
            _barra(pdf, pdf.l_margin + largura_rotulo, y + 1, largura_barra, 3, m["pct"],
                   cor_de[m["variavel"]])
            pdf.set_xy(pdf.l_margin + largura_rotulo + largura_barra + 3, y)
            pdf.cell(
                largura_util - largura_rotulo - largura_barra - 3, 5,
                _texto(f"pode {m['verbo']} {explicacao._pct(m['pct'])}: "
                       f"{_numero(m['folga'], 2)} dos {_numero(m['observado'], 2)}"),
            )
            pdf.set_y(y + 5)
        # O fio que fecha o bloco da unidade.
        pdf.ln(1.5)
        pdf.set_draw_color(*_rgb(_COR_DO_FIO))
        pdf.set_line_width(0.2)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(3)


def _secao_detalhe(pdf, resultado, dados=None):
    coluna = resultado.configuracao.coluna_id

    # Os alvos antes das folgas, pedido da Profa. Lidia em 09/11/2026: primeiro
    # aonde a unidade chega, depois o que ainda sobra.
    for titulo, gaveta in (("Alvos", resultado.alvos), ("Folgas", resultado.folgas)):
        if gaveta is None:
            continue
        _titulo_de_secao(pdf, titulo)
        variaveis = [c for c in gaveta.columns if c != coluna]
        linhas = [
            [linha[coluna]] + [_numero(linha[v]) for v in variaveis]
            for _, linha in gaveta.iterrows()
        ]
        tamanho = 7 if len(variaveis) <= 5 else 6
        _tabela(pdf, [coluna] + variaveis, linhas, tamanho=tamanho)
        if titulo == "Folgas":
            _secao_melhoria_pelas_folgas(pdf, resultado, dados)

    if resultado.benchmarks is not None:
        _titulo_de_secao(pdf, "Benchmarks")
        # Uma linha por unidade, com as referências do maior lambda para o
        # menor, como na aba benchmarks do Excel (pedido de Julia em
        # 09/11/2026). A mesma função monta as duas, para saírem iguais.
        _paragrafo(
            pdf,
            "Cada linha é uma unidade avaliada. Ao lado, as unidades de "
            "referência dela, com o peso (lambda) de cada uma na projeção, do "
            "maior para o menor.",
            tamanho=8,
        )
        tabela = benchmarks_numa_linha(resultado.benchmarks)
        colunas = list(tabela.columns)
        linhas = [
            [
                "" if pd.isna(linha[c]) else
                (_numero(linha[c]) if c.startswith("λ") else str(linha[c]))
                for c in colunas
            ]
            for _, linha in tabela.iterrows()
        ]
        cabecalho = [coluna] + colunas[1:]
        n_pares = (len(colunas) - 1) // 2
        _tabela(pdf, cabecalho, linhas, tamanho=8 if n_pares <= 4 else 7)


def _secao_dados(pdf, resultado, dados):
    _titulo_de_secao(pdf, "Dados de entrada")
    usadas = [c for c in resultado.configuracao.colunas_usadas() if c in dados.columns]
    linhas = [
        [_numero(linha[c]) if c != resultado.configuracao.coluna_id else linha[c]
         for c in usadas]
        for _, linha in dados.iterrows()
    ]
    tamanho = 7 if len(usadas) <= 6 else 6
    _tabela(pdf, usadas, linhas, tamanho=tamanho)


def _secao_validacao(pdf, resultado, validacao):
    _titulo_de_secao(pdf, "Validação")
    nome = NOME_DO_MODELO[resultado.configuracao.modelo]
    if not validacao:
        _paragrafo(pdf, f"Sem caso de referência registrado para o {nome}.", tamanho=9)
        return
    _paragrafo(
        pdf,
        f"O {nome} foi conferido contra {validacao['caso']}, com tolerância de "
        f"{validacao['tolerancia']} e diferença máxima de {validacao['diferenca']} "
        f"na escala do índice. A conferência roda automaticamente a cada "
        f"alteração no programa.",
        tamanho=9,
    )


# ===========================================================================
# A versão para quem não conhece DEA
# ===========================================================================
# As frases vêm de `explicacao.py`. Aqui só se decide a ordem e o desenho.
# As tabelas técnicas não somem: vão para um anexo no fim, para quem quiser
# conferir os números.

def _situacao_simples(situacao, indice, modelo):
    if situacao == "eficiente":
        return "na fronteira"
    if situacao == "fracamente eficiente":
        return "na fronteira, com um ponto a ajustar"
    if situacao != "ineficiente" or pd.isna(indice):
        return "sem resultado"
    if INDICE_MENOR_E_MELHOR[modelo]:
        return f"pode melhorar cerca de {explicacao._pct(indice)}"
    return f"pode melhorar (índice de {explicacao._pct(indice)})"


def _secao_unidades(pdf, resultado, dados):
    _titulo_de_secao(pdf, "Unidade por unidade")
    _paragrafo(
        pdf,
        "Da que está mais perto da fronteira para a que está mais longe. Os "
        "números de \"para chegar à fronteira\" são os valores que a unidade "
        "teria se estivesse na fronteira, com as unidades de exemplo como "
        "referência.",
        tamanho=8,
    )
    pdf.ln(1)
    coluna = resultado.configuracao.coluna_id
    for _, linha in resultado.indices_ordenados().iterrows():
        unidade = linha[coluna]
        if pdf.get_y() > pdf.h - 40:
            pdf.add_page()
        cor = _COR_DA_SITUACAO.get(linha["situacao"], _COR_SEM_SOLUCAO)
        pdf.set_fill_color(*_rgb(cor))
        pdf.rect(pdf.l_margin, pdf.get_y() + 1.3, 2.5, 2.5, style="F")
        pdf.set_fill_color(255, 255, 255)
        pdf.set_x(pdf.l_margin + 4)
        pdf.set_font(FONTE, style="B", size=9)
        pdf.cell(
            0, 5,
            _texto(f"{unidade}: {_situacao_simples(linha['situacao'], linha['indice_eficiencia'], resultado.configuracao.modelo)}"),
            new_x=XPos.LMARGIN, new_y=YPos.NEXT,
        )
        pdf.set_x(pdf.l_margin + 4)
        pdf.set_font(FONTE, size=9)
        pdf.multi_cell(0, 4.5, _texto(explicacao.frase_da_unidade(resultado, unidade, dados)),
                       new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        exemplos = explicacao.referencias(resultado, unidade)
        if exemplos:
            pdf.set_x(pdf.l_margin + 4)
            pdf.set_font(FONTE, style="I", size=8)
            pdf.multi_cell(
                0, 4.5,
                _texto(f"Unidades que servem de exemplo (referência): {explicacao._lista(exemplos)}."),
                new_x=XPos.LMARGIN, new_y=YPos.NEXT,
            )
        pdf.ln(1.5)


def _corpo_para_quem_nao_conhece(pdf, resultado, leitura, escolhas, dados,
                                 validacao, problemas_do_tratamento):
    _titulo_de_secao(pdf, "O que esta análise faz")
    for paragrafo in explicacao.o_que_a_analise_faz(resultado):
        _paragrafo(pdf, paragrafo, tamanho=10)
        pdf.ln(1)

    _titulo_de_secao(pdf, "Resumo")
    _paragrafo(pdf, explicacao.resumo_simples(resultado))

    _secao_leitura(pdf, leitura)

    if escolhas["indices"]:
        _secao_unidades(pdf, resultado, dados)
    if escolhas["grafico"]:
        _secao_grafico(pdf, resultado, legenda=explicacao.o_que_a_analise_faz(resultado)[1],
                       em_porcentagem=True)

    _titulo_de_secao(pdf, "Como ler com cuidado")
    for cuidado in explicacao.cuidados(resultado):
        _paragrafo(pdf, f"- {cuidado}", tamanho=9)
        pdf.ln(0.5)

    if escolhas["validacao"] and validacao:
        _titulo_de_secao(pdf, "Os cálculos foram conferidos")
        _paragrafo(
            pdf,
            f"Antes de entrar na ferramenta, este modelo foi conferido contra "
            f"um resultado já publicado ({validacao['caso']}): os números "
            f"batem. A conferência roda de novo a cada alteração no programa.",
            tamanho=9,
        )

    tecnicos = [chave for chave in ("configuracao", "indices", "detalhe", "dados")
                if escolhas[chave]]
    if not tecnicos:
        return
    pdf.add_page()
    _titulo_de_secao(pdf, "Anexo técnico")
    _paragrafo(
        pdf,
        "Para quem quiser conferir os números ou refazer o cálculo: a "
        "configuração usada e as tabelas que o cálculo produziu.",
        tamanho=9,
    )
    if escolhas["configuracao"]:
        _secao_configuracao(pdf, resultado, problemas_do_tratamento)
    if escolhas["indices"]:
        _secao_indices(pdf, resultado)
    if escolhas["detalhe"]:
        _secao_detalhe(pdf, resultado, dados)
    if escolhas["dados"] and dados is not None:
        _secao_dados(pdf, resultado, dados)


# ===========================================================================
# A porta de entrada
# ===========================================================================

def relatorio_em_pdf(resultado, leitura="", incluir=None, dados=None,
                     validacao=None, problemas_do_tratamento=None,
                     nome_da_planilha=None, data_do_relatorio=None,
                     publico="tecnico", titulo=None, descricao_dos_dados=None):
    """
    O relatório de um resultado, como PDF, em bytes.

    O que recebe:
        resultado (ResultadoDEA): o que o cálculo devolveu.
        publico (texto): para quem é o relatório, uma das chaves de
            `PUBLICOS`. "tecnico" é o relatório com os termos de DEA;
            "leigo" explica cada unidade em frases e põe as tabelas técnicas
            num anexo.
        titulo (texto): o título do documento; "Relatório de eficiência" se
            vier vazio.
        descricao_dos_dados (texto): o que os dados são, escrito por quem gera
            o relatório. Entra no cabeçalho, antes do que a ferramenta sabe
            sozinha.
        leitura (texto): o que a pessoa escreveu sobre os resultados. Pode
            ficar vazio, e a seção diz que não foi escrita.
        incluir (dicionário): quais itens entram, pelas chaves de
            `ITENS_DO_RELATORIO`. O que faltar fica com o padrão de lá.
        dados (tabela): a planilha como foi lida. Só é usada se o item
            "dados" estiver marcado.
        validacao (dicionário): o caso de referência do modelo, com "caso",
            "tolerancia" e "diferenca". Vem da tabela da página inicial, para
            as duas nunca divergirem.
        problemas_do_tratamento (lista de textos): os problemas declarados do
            tratamento escolhido, os mesmos que a tela mostra ao escolher.
        nome_da_planilha (texto): entra no cabeçalho.
        data_do_relatorio (date): entra no cabeçalho; hoje, se não vier.

    O que devolve:
        Os bytes do PDF, prontos para o botão de baixar ou para gravar em disco.

    Exemplo:
        conteudo = relatorio_em_pdf(resultado, leitura="As eficientes são...")
        with open("outputs/relatorio.pdf", "wb") as arquivo:
            arquivo.write(conteudo)
    """
    escolhas = dict(ITENS_DO_RELATORIO)
    escolhas.update(incluir or {})
    hoje = data_do_relatorio or date.today()
    if publico not in PUBLICOS:
        raise ValueError(
            f"Não conheço o público '{publico}'. Os valores aceitos são: "
            f"{', '.join(PUBLICOS)}."
        )

    pdf = _Documento(format="A4")
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(True, margin=18)
    pdf.set_title(_texto(titulo or "Relatório PANDEA"))
    pdf.set_creator("PANDEA")
    pdf.add_page()

    # --- Cabeçalho ----------------------------------------------------------
    # O título e o "Sobre os dados" vêm de quem gera o relatório, porque a
    # ferramenta não sabe o que os dados são (empresa, período, origem). O que
    # ela sabe (quantas unidades, de qual planilha, o papel de cada coluna)
    # vem logo abaixo, escrito sozinho. Pedido de Julia em 22/10/2026.
    pdf.set_font(FONTE, style="B", size=16)
    pdf.set_text_color(*_rgb(_COR_DO_TITULO))
    pdf.multi_cell(0, 8, _texto(titulo.strip() if titulo and titulo.strip()
                                else "Relatório de eficiência"),
                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)
    _quadro_do_modelo(pdf, resultado)
    pdf.ln(3)
    pdf.set_font(FONTE, style="B", size=9)
    pdf.cell(0, 5, _texto("Sobre os dados"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if descricao_dos_dados and descricao_dos_dados.strip():
        _paragrafo(pdf, descricao_dos_dados.strip(), tamanho=9)
    _paragrafo(pdf, explicacao.sobre_os_dados(resultado, nome_da_planilha), tamanho=9)
    pdf.set_text_color(90, 90, 90)
    _paragrafo(
        pdf,
        f"Gerado pelo PANDEA em {hoje:%d/%m/%Y}.",
        tamanho=8,
    )
    pdf.set_text_color(0, 0, 0)

    if publico == "leigo":
        _corpo_para_quem_nao_conhece(
            pdf, resultado, leitura, escolhas, dados, validacao,
            problemas_do_tratamento,
        )
        return bytes(pdf.output())

    # --- As seções ------------------------------------------------------------
    if escolhas["configuracao"]:
        _secao_configuracao(pdf, resultado, problemas_do_tratamento)
    _secao_resumo(pdf, resultado)
    _secao_leitura(pdf, leitura)
    if escolhas["indices"]:
        _secao_indices(pdf, resultado)
    if escolhas["grafico"]:
        _secao_grafico(pdf, resultado)
    if escolhas["detalhe"]:
        _secao_detalhe(pdf, resultado, dados)
    if escolhas["dados"] and dados is not None:
        _secao_dados(pdf, resultado, dados)
    if escolhas["validacao"]:
        _secao_validacao(pdf, resultado, validacao)

    return bytes(pdf.output())


def nome_do_relatorio(nome_de_arquivo_do_resultado):
    """O nome do PDF, a partir do nome que o Excel teria: troca a extensão."""
    return nome_de_arquivo_do_resultado.rsplit(".", 1)[0] + "_relatorio.pdf"
