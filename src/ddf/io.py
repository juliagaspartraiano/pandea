"""
io.py — Entrada e saída de dados do Sistema DDF
================================================

Este arquivo faz parte da BIBLIOTECA (o núcleo de cálculo do sistema).
Lugar definitivo dele no projeto: src/ddf/io.py

Responsabilidade desta camada: LER e GRAVAR dados.
Ela NÃO calcula eficiência e NÃO sabe qual coluna é insumo, produto ou
emissão — isso é tarefa de outras funções, em outras etapas.

Por enquanto, contém uma única função: ler_dados().
"""

import os               # para verificar se o arquivo existe e ler a extensão
import pandas as pd     # "pandas": ferramenta que trabalha com tabelas (como um Excel dentro do Python)


def ler_dados(caminho, linhas_a_pular=0, aba=0):
    """
    Lê um arquivo de dados (CSV ou Excel) e devolve uma tabela pronta para uso.

    O que faz:
        Abre o arquivo indicado, descobre sozinha se é CSV ou Excel pela
        extensão, opcionalmente ignora algumas linhas no topo (útil quando a
        planilha começa com título, logotipo ou observações antes da tabela),
        e devolve os dados já organizados em uma tabela.

    O que recebe:
        caminho (texto):
            Onde está o arquivo. Ex.: "data/Dados_DDF_primeiro_teste.xlsx"
        linhas_a_pular (número inteiro, padrão 0):
            Quantas linhas ignorar no topo do arquivo ANTES do cabeçalho.
            Com 0 (padrão), nada é ignorado e a primeira linha já é o
            cabeçalho. Use, por exemplo, 3 se houver 3 linhas de título/lixo
            antes da tabela de verdade.
        aba (texto ou número, padrão 0):
            Só vale para arquivos Excel. Diz qual aba (planilha interna) ler.
            Pode ser o número (0 = primeira aba) ou o nome (ex.: "Planilha1").
            Para arquivos CSV este parâmetro é ignorado.

    O que devolve:
        Uma tabela (DataFrame do pandas) com as colunas nomeadas pela linha
        de cabeçalho do arquivo.

    Exemplos:
        # Caso simples: planilha cuja tabela já começa na primeira linha
        dados = ler_dados("data/Dados_DDF_primeiro_teste.xlsx")

        # Planilha que tem 3 linhas de título antes da tabela
        dados = ler_dados("data/relatorio.xlsx", linhas_a_pular=3)

        # Escolhendo uma aba específica pelo nome
        dados = ler_dados("data/varias_abas.xlsx", aba="Produtores2024")
    """

    # --- Passo 1: o arquivo existe? -----------------------------------------
    # Antes de qualquer coisa, conferimos se há mesmo um arquivo naquele
    # caminho. Se não houver, avisamos de forma clara em vez de deixar o
    # Python soltar um erro técnico difícil de entender.
    if not os.path.exists(caminho):
        raise FileNotFoundError(
            f"Não encontrei nenhum arquivo em: '{caminho}'.\n"
            f"Verifique se o caminho está correto e se o nome do arquivo "
            f"foi digitado certo (incluindo a extensão .csv ou .xlsx)."
        )

    # --- Passo 2: descobrir o tipo do arquivo pela extensão -----------------
    # Pegamos o final do nome do arquivo (".csv", ".xlsx", ...) e deixamos
    # tudo em minúsculas, para não importar se está escrito .CSV ou .csv.
    extensao = os.path.splitext(caminho)[1].lower()

    # --- Passo 3: ler conforme o tipo ---------------------------------------
    if extensao == ".csv":
        # Arquivo CSV: o parâmetro "aba" não se aplica (CSV não tem abas).
        tabela = pd.read_csv(caminho, skiprows=linhas_a_pular)

    elif extensao in (".xlsx", ".xls"):
        # Arquivo Excel. Tentamos ler a aba pedida.
        try:
            tabela = pd.read_excel(caminho, sheet_name=aba, skiprows=linhas_a_pular)
        except ValueError:
            # Caímos aqui quando a aba pedida não existe.
            # Para ajudar, listamos as abas que DE FATO existem no arquivo.
            abas_existentes = pd.ExcelFile(caminho).sheet_names
            raise ValueError(
                f"A aba '{aba}' não foi encontrada no arquivo '{caminho}'.\n"
                f"As abas disponíveis são: {abas_existentes}.\n"
                f"Verifique o nome (atenção a espaços e maiúsculas/minúsculas) "
                f"e tente novamente."
            )

    else:
        # Extensão que não sabemos tratar.
        raise ValueError(
            f"Não sei ler arquivos do tipo '{extensao}'.\n"
            f"Por enquanto, o sistema aceita apenas CSV (.csv) e Excel (.xlsx)."
        )

    # --- Passo 4: devolver a tabela -----------------------------------------
    # Repare: a função NÃO calcula nada e NÃO decide papéis de colunas.
    # Ela só entrega os dados lidos. O resto é tarefa de outras funções.
    return tabela


def salvar_resultados(resultado, caminho, dados=None):
    """
    Salva a tabela de resultados (β de cada unidade) em Excel ou CSV.

    O que faz:
        Grava os resultados num arquivo, criando a pasta de destino se ela
        ainda não existir. Detecta sozinha, pela extensão, se deve salvar em
        Excel (.xlsx) ou CSV (.csv). Acrescenta uma coluna com o β em
        porcentagem (mais fácil de ler) e, se você passar os dados originais,
        junta tudo num relatório só (dados + resultado lado a lado).

    O que recebe:
        resultado (tabela do pandas):
            A saída de core.calcular_ddf, com as colunas "DMU", "beta" e
            "situacao".
        caminho (texto):
            Onde salvar. A extensão decide o formato.
            Ex.: "outputs/resultados_ddf.xlsx" ou "outputs/resultados.csv"
        dados (pacote DadosDDF, opcional):
            Se informado, os dados originais (insumos, outputs, emissões) são
            juntados ao resultado, formando um relatório completo. Se for None,
            salva apenas a tabela de β.

    O que devolve:
        O caminho do arquivo salvo (texto), e imprime uma confirmação.

    Exemplo:
        # Relatório completo (dados + resultado) em Excel:
        salvar_resultados(resultado, "outputs/resultados_ddf.xlsx", dados=dados)

        # Só a tabela de β, em CSV:
        salvar_resultados(resultado, "outputs/betas.csv")
    """

    # --- Passo 1: montar a tabela a salvar ---------------------------------
    # Trabalhamos numa cópia para não alterar a tabela original.
    saida = resultado.copy()

    # Acrescentamos o β em porcentagem (ex.: 0.70 -> "70.0%"), quando houver β.
    saida["beta_percentual"] = saida["beta"].apply(
        lambda b: f"{b * 100:.1f}%" if pd.notna(b) else ""
    )

    # Se os dados originais foram passados, juntamos tudo num relatório só.
    if dados is not None:
        # Montamos uma tabela com o nome da DMU + todas as variáveis originais.
        originais = pd.concat(
            [dados.insumos, dados.outputs_bons, dados.outputs_indesejaveis],
            axis=1,
        ).copy()
        originais.insert(0, "DMU", list(dados.nomes_dmus))

        # Juntamos pelos nomes das DMUs (cada unidade com seus dados e seu β).
        saida = originais.merge(saida, on="DMU", how="left")

    # --- Passo 2: garantir que a pasta de destino exista -------------------
    # Se o caminho inclui uma pasta (ex.: "outputs/"), criamos se preciso.
    pasta = os.path.dirname(caminho)
    if pasta and not os.path.exists(pasta):
        os.makedirs(pasta)

    # --- Passo 3: gravar conforme o formato (pela extensão) ----------------
    extensao = os.path.splitext(caminho)[1].lower()

    if extensao == ".csv":
        # utf-8-sig ajuda o Excel a abrir acentos corretamente.
        saida.to_csv(caminho, index=False, encoding="utf-8-sig")

    elif extensao in (".xlsx", ".xls"):
        saida.to_excel(caminho, index=False)

    else:
        raise ValueError(
            f"Não sei salvar em arquivos do tipo '{extensao}'.\n"
            f"Use uma extensão .xlsx (Excel) ou .csv. "
            f"Exemplo: 'outputs/resultados_ddf.xlsx'."
        )

    # --- Passo 4: confirmar onde salvou ------------------------------------
    caminho_absoluto = os.path.abspath(caminho)
    print(f"Resultados salvos em: {caminho_absoluto}")
    return caminho
