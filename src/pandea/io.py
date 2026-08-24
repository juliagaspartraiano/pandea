"""
io.py — Entrada e saída de dados do PANDEA
================================================

Este arquivo faz parte da BIBLIOTECA (o núcleo de cálculo do sistema).
Lugar definitivo dele no projeto: src/pandea/io.py

Responsabilidade desta camada: LER e GRAVAR dados.
Ela NÃO calcula eficiência e NÃO sabe qual coluna é insumo, produto ou
emissão — isso é tarefa de outras funções, em outras etapas.

Duas funções: ler_dados() e salvar_resultados().

A leitura aceita duas origens diferentes, porque o sistema tem duas portas de
entrada. Nos notebooks o arquivo está no disco e se passa o caminho até ele.
Na tela de navegador o usuário sobe a planilha, e aí não existe caminho: o
arquivo chega em memória, trazendo dentro de si o próprio nome. As duas
origens entram pela mesma função, de propósito, para que exista um único lugar
onde se decide como uma planilha vira tabela.
"""

import os               # para verificar se o arquivo existe e ler a extensão
import pandas as pd     # "pandas": ferramenta que trabalha com tabelas (como um Excel dentro do Python)


# ===========================================================================
# Função de apoio: descobrir com que tipo de origem estamos lidando.
# ===========================================================================
# Ela não lê nada. Só olha o que chegou e devolve as três informações de que
# a leitura precisa: um nome para usar nas mensagens de erro, a extensão do
# arquivo (que decide se é CSV ou Excel) e o objeto pronto para entregar ao
# pandas.

def _preparar_origem(origem):
    """
    Confere a origem dos dados e devolve (nome, extensao, objeto).

    Uso interno. O underline no começo do nome é a convenção do Python para
    dizer "isto é peça de dentro, não faz parte do que a biblioteca oferece".
    """

    # --- Caso 1: veio um caminho de arquivo (texto) -------------------------
    # É o caso dos notebooks: ler_dados("data/planilha.xlsx").
    # os.PathLike cobre também os caminhos criados com pathlib.Path.
    if isinstance(origem, (str, os.PathLike)):
        caminho = os.fspath(origem)

        # O arquivo existe mesmo? Se não, avisamos de forma clara em vez de
        # deixar o Python soltar um erro técnico difícil de entender.
        if not os.path.exists(caminho):
            raise FileNotFoundError(
                f"Não encontrei nenhum arquivo em: '{caminho}'.\n"
                f"Verifique se o caminho está correto e se o nome do arquivo "
                f"foi digitado certo (incluindo a extensão .csv ou .xlsx)."
            )

        # A extensão sai do próprio caminho, em minúsculas, para não importar
        # se está escrito .CSV ou .csv.
        extensao = os.path.splitext(caminho)[1].lower()
        return caminho, extensao, caminho

    # --- Caso 2: veio um arquivo em memória ---------------------------------
    # É o caso da tela: o usuário subiu a planilha pelo navegador e ela nunca
    # tocou o disco. Reconhecemos esse caso por duas marcas: o objeto sabe se
    # ler (tem .read) e sabe o próprio nome (tem .name).
    nome = getattr(origem, "name", None)

    if hasattr(origem, "read") and isinstance(nome, str):
        # Voltamos a leitura para o começo do arquivo. Isto importa: um arquivo
        # em memória guarda um "cursor" de onde parou, e a tela pode chamar
        # esta função várias vezes com o mesmo arquivo (a cada clique do
        # usuário). Sem o rebobinar, da segunda vez em diante viria vazio.
        if hasattr(origem, "seek"):
            origem.seek(0)

        extensao = os.path.splitext(nome)[1].lower()
        return nome, extensao, origem

    # --- Caso 3: veio outra coisa -------------------------------------------
    raise TypeError(
        "Não sei de onde ler os dados.\n"
        "Esperava o caminho de um arquivo (ex.: 'data/planilha.xlsx') ou um "
        "arquivo já aberto que informe o próprio nome, como o que a tela "
        f"entrega quando o usuário sobe uma planilha. Recebi: {type(origem).__name__}."
    )


def listar_abas(origem):
    """
    Diz quais abas existem num arquivo Excel.

    O que faz:
        Abre o arquivo só para olhar os nomes das abas, sem ler os dados de
        nenhuma delas. Serve para a tela poder perguntar "qual aba você quer?"
        em vez de adivinhar e ler a primeira.

    O que recebe:
        origem (texto ou arquivo já aberto):
            O mesmo que ler_dados aceita: um caminho no disco ou um arquivo em
            memória vindo da tela.

    O que devolve:
        Uma lista com os nomes das abas, na ordem em que aparecem no arquivo.
        Para um CSV, devolve lista vazia: CSV não tem abas.

    Exemplo:
        listar_abas("data/DMUs_Inputs_Outputs.xlsx")
        # ['dados']
    """

    nome, extensao, fonte = _preparar_origem(origem)

    # CSV não tem abas. Devolvemos lista vazia em vez de erro, porque "não tem
    # aba" é uma resposta legítima à pergunta, e não um problema.
    if extensao == ".csv":
        return []

    if extensao not in (".xlsx", ".xls"):
        tipo = f"'{extensao}'" if extensao else "sem extensão no nome"
        raise ValueError(
            f"Não sei olhar as abas do arquivo '{nome}': {tipo}.\n"
            f"Por enquanto, o sistema aceita apenas CSV (.csv) e Excel (.xlsx)."
        )

    abas = pd.ExcelFile(fonte).sheet_names

    # Deixamos o arquivo rebobinado para quem for lê-lo em seguida. Sem isto,
    # a leitura logo depois desta função encontraria o arquivo já consumido.
    if hasattr(fonte, "seek"):
        fonte.seek(0)

    return list(abas)


def ler_dados(origem, linhas_a_pular=0, aba=0):
    """
    Lê um arquivo de dados (CSV ou Excel) e devolve uma tabela pronta para uso.

    O que faz:
        Abre o arquivo indicado, descobre sozinha se é CSV ou Excel pela
        extensão, opcionalmente ignora algumas linhas no topo (útil quando a
        planilha começa com título, logotipo ou observações antes da tabela),
        e devolve os dados já organizados em uma tabela.

    O que recebe:
        origem (texto ou arquivo já aberto):
            De onde ler. Aceita duas coisas:
              - o caminho até um arquivo no disco, que é como os notebooks
                chamam. Ex.: "data/Dados_DDF_primeiro_teste.xlsx"
              - um arquivo já aberto que informe o próprio nome, que é como a
                tela de navegador chama depois que o usuário sobe a planilha.
                Nesse caso o arquivo está em memória e não existe caminho.
            A extensão do nome é o que decide se será lido como CSV ou Excel,
            nos dois casos.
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

        # Arquivo que veio da tela (o usuário subiu pelo navegador)
        dados = ler_dados(arquivo_enviado)
    """

    # --- Passo 1: descobrir o que chegou ------------------------------------
    # Caminho no disco ou arquivo em memória? A função de apoio confere a
    # origem e devolve as três coisas de que precisamos: um nome para as
    # mensagens de erro, a extensão e o objeto que o pandas vai ler.
    nome, extensao, fonte = _preparar_origem(origem)

    # --- Passo 2: ler conforme o tipo ---------------------------------------
    if extensao == ".csv":
        # Arquivo CSV: o parâmetro "aba" não se aplica (CSV não tem abas).
        tabela = pd.read_csv(fonte, skiprows=linhas_a_pular)

    elif extensao in (".xlsx", ".xls"):
        # Arquivo Excel. Tentamos ler a aba pedida.
        try:
            tabela = pd.read_excel(fonte, sheet_name=aba, skiprows=linhas_a_pular)
        except ValueError:
            # Caímos aqui quando a aba pedida não existe.
            # Para ajudar, listamos as abas que DE FATO existem no arquivo.
            # Antes de reler, rebobinamos: a tentativa acima já consumiu o
            # arquivo, e sem isto a segunda leitura viria vazia.
            if hasattr(fonte, "seek"):
                fonte.seek(0)
            abas_existentes = pd.ExcelFile(fonte).sheet_names
            raise ValueError(
                f"A aba '{aba}' não foi encontrada no arquivo '{nome}'.\n"
                f"As abas disponíveis são: {abas_existentes}.\n"
                f"Verifique o nome (atenção a espaços e maiúsculas/minúsculas) "
                f"e tente novamente."
            )

    else:
        # Extensão que não sabemos tratar. Quando o arquivo veio sem extensão
        # nenhuma, a mensagem diz isso em vez de falar de um tipo vazio.
        tipo = f"'{extensao}'" if extensao else "sem extensão no nome"
        raise ValueError(
            f"Não sei ler o arquivo '{nome}': {tipo}.\n"
            f"Por enquanto, o sistema aceita apenas CSV (.csv) e Excel (.xlsx)."
        )

    # --- Passo 3: devolver a tabela -----------------------------------------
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
