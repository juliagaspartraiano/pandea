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
