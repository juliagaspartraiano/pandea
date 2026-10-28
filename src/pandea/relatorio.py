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

**A fonte é a Helvetica que vem com a fpdf2**, e não um arquivo de fonte no
repositório. Ela escreve todos os acentos do português. O que ela não escreve
(aspas curvas, travessão, letras gregas, emoji no texto da pessoa) é trocado
por um equivalente simples em `_texto`, em vez de o PDF falhar.
"""

from datetime import date

import pandas as pd
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from pandea import explicacao
from pandea.contrato import INDICE_MENOR_E_MELHOR, NOME_DO_MODELO
from pandea.ddf import CONVERSAO_DA_EFICIENCIA
from pandea.io import _tabela_da_configuracao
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

# Trocas para o que a Helvetica não escreve. A fonte usa a codificação
# Latin-1, que tem todos os acentos do português e não tem estes.
_TROCAS = {
    "“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-",
    "…": "...", "β": "beta", "λ": "lambda", "θ": "theta", "φ": "phi", "−": "-",
    "≥": ">=", "≤": "<=", "≠": "!=", "•": "-", " ": " ",
}


# ===========================================================================
# Pequenas peças
# ===========================================================================

def _texto(valor):
    """O texto pronto para a Helvetica: trocas feitas, o resto vira '?'."""
    texto = str(valor)
    for de, para in _TROCAS.items():
        texto = texto.replace(de, para)
    return texto.encode("latin-1", errors="replace").decode("latin-1")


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

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", size=7)
        self.set_text_color(120, 120, 120)
        self.cell(
            0, 5,
            _texto(f"PANDEA · Plataforma de Análise por Envoltória de Dados · página {self.page_no()}"),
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
    pdf.set_font("Helvetica", style="B", size=12)
    pdf.set_text_color(*_rgb(_COR_DO_TITULO))
    pdf.cell(0, 8, _texto(titulo), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_draw_color(*_rgb(_COR_DO_TITULO))
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.set_text_color(0, 0, 0)
    pdf.set_draw_color(0, 0, 0)
    pdf.ln(2)


def _paragrafo(pdf, texto, tamanho=10, estilo=""):
    pdf.set_font("Helvetica", style=estilo, size=tamanho)
    pdf.multi_cell(0, 5, _texto(texto), new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def _tabela(pdf, cabecalho, linhas, larguras=None, tamanho=8, alinhar_numeros=True):
    """
    Uma tabela que quebra de página sozinha e repete o cabeçalho.

    `linhas` já vem com os valores escritos como texto.
    """
    pdf.set_font("Helvetica", size=tamanho)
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
        _tabela(pdf, [coluna, "Beta", "Eficiência", "Situação"], linhas,
                larguras=(55, 40, 40, 45))
        _paragrafo(pdf, CONVERSAO_DA_EFICIENCIA, tamanho=8, estilo="I")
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
    pdf.set_font("Helvetica", size=8)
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
    pdf.set_font("Helvetica", size=6 if altura == 3 else 7)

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


def _secao_detalhe(pdf, resultado):
    coluna = resultado.configuracao.coluna_id
    for titulo, gaveta in (("Folgas", resultado.folgas), ("Alvos", resultado.alvos)):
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

    if resultado.benchmarks is not None:
        _titulo_de_secao(pdf, "Benchmarks")
        _paragrafo(
            pdf,
            "Cada linha é uma unidade de referência, com o peso (lambda) que ela "
            "tem na projeção da unidade avaliada.",
            tamanho=8,
        )
        linhas = [
            (linha[coluna], linha["referencia"], _numero(linha["lambda"]))
            for _, linha in resultado.benchmarks.iterrows()
        ]
        _tabela(pdf, ["Unidade avaliada", "Referência", "Lambda"], linhas,
                larguras=(70, 70, 40))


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
        pdf.set_font("Helvetica", style="B", size=9)
        pdf.cell(
            0, 5,
            _texto(f"{unidade}: {_situacao_simples(linha['situacao'], linha['indice_eficiencia'], resultado.configuracao.modelo)}"),
            new_x=XPos.LMARGIN, new_y=YPos.NEXT,
        )
        pdf.set_x(pdf.l_margin + 4)
        pdf.set_font("Helvetica", size=9)
        pdf.multi_cell(0, 4.5, _texto(explicacao.frase_da_unidade(resultado, unidade, dados)),
                       new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        exemplos = explicacao.referencias(resultado, unidade)
        if exemplos:
            pdf.set_x(pdf.l_margin + 4)
            pdf.set_font("Helvetica", style="I", size=8)
            pdf.multi_cell(
                0, 4.5,
                _texto(f"Unidades que servem de exemplo: {explicacao._lista(exemplos)}."),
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
        _secao_detalhe(pdf, resultado)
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
    pdf.set_font("Helvetica", style="B", size=16)
    pdf.set_text_color(*_rgb(_COR_DO_TITULO))
    pdf.multi_cell(0, 8, _texto(titulo.strip() if titulo and titulo.strip()
                                else "Relatório de eficiência"),
                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(1)
    pdf.set_font("Helvetica", style="B", size=9)
    pdf.cell(0, 5, _texto("Sobre os dados"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if descricao_dos_dados and descricao_dos_dados.strip():
        _paragrafo(pdf, descricao_dos_dados.strip(), tamanho=9)
    _paragrafo(pdf, explicacao.sobre_os_dados(resultado, nome_da_planilha), tamanho=9)
    pdf.set_text_color(90, 90, 90)
    _paragrafo(
        pdf,
        f"Calculado com {resultado.configuracao.descricao()}. Gerado pelo "
        f"PANDEA em {hoje:%d/%m/%Y}.",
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
        _secao_detalhe(pdf, resultado)
    if escolhas["dados"] and dados is not None:
        _secao_dados(pdf, resultado, dados)
    if escolhas["validacao"]:
        _secao_validacao(pdf, resultado, validacao)

    return bytes(pdf.output())


def nome_do_relatorio(nome_de_arquivo_do_resultado):
    """O nome do PDF, a partir do nome que o Excel teria: troca a extensão."""
    return nome_de_arquivo_do_resultado.rsplit(".", 1)[0] + "_relatorio.pdf"
