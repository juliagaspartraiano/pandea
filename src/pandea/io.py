"""
io.py — Entrada e saída de dados do PANDEA
================================================

Este arquivo faz parte da BIBLIOTECA (o núcleo de cálculo do sistema).
Lugar definitivo dele no projeto: src/pandea/io.py

Responsabilidade desta camada: LER e GRAVAR dados.
Ela NÃO calcula eficiência e NÃO sabe qual coluna é input, produto ou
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
import re               # para reconhecer um número escrito como texto
from io import BytesIO  # um "arquivo" que existe só na memória, sem tocar o disco
from io import StringIO # o mesmo, para texto já decodificado

import pandas as pd     # "pandas": ferramenta que trabalha com tabelas (como um Excel dentro do Python)

from pandea.contrato import (
    NOME_DO_INDICE,
    NOME_DO_MODELO,
    NOME_DO_TIPO_RETORNO,
    NOME_DO_TRATAMENTO,
    REGRAS_DO_MODELO,
)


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

    _recusar_xls(nome, extensao)

    if extensao != ".xlsx":
        tipo = f"'{extensao}'" if extensao else "sem extensão no nome"
        raise ValueError(
            f"Não sei olhar as abas do arquivo '{nome}': {tipo}.\n"
            f"Por enquanto, o sistema aceita apenas CSV (.csv) e Excel (.xlsx)."
        )

    try:
        abas = pd.ExcelFile(fonte).sheet_names
    except Exception as erro:
        raise ValueError(_frase_de_arquivo_ilegivel(nome, "Excel", erro))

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

    _recusar_xls(nome, extensao)

    # O que foi ajustado no caminho, para quem chamou poder dizer ao usuário.
    relato = []

    # --- Passo 2: ler conforme o tipo ---------------------------------------
    if extensao == ".csv":
        # Arquivo CSV: o parâmetro "aba" não se aplica (CSV não tem abas).
        tabela, decimal_virgula = _ler_csv(nome, fonte, linhas_a_pular, relato)

    elif extensao == ".xlsx":
        # Arquivo Excel. Tentamos ler a aba pedida.
        #
        # O dtype=object faz o pandas entregar cada célula como ela está, sem
        # converter. Sem ele, a célula de texto "001" chega como o número 1, e
        # o código da unidade perde o zero à esquerda. A conversão para número
        # é feita depois, por nós, em `_converter_colunas`.
        decimal_virgula = False
        try:
            tabela = pd.read_excel(
                fonte, sheet_name=aba, skiprows=linhas_a_pular, dtype=object
            )
        except ValueError as erro_original:
            # Caímos aqui quando a aba pedida não existe.
            # Para ajudar, listamos as abas que DE FATO existem no arquivo.
            # Antes de reler, rebobinamos: a tentativa acima já consumiu o
            # arquivo, e sem isto a segunda leitura viria vazia.
            #
            # Se nem a lista de abas sai, o problema não era a aba: o arquivo
            # é que não abre como Excel.
            if hasattr(fonte, "seek"):
                fonte.seek(0)
            try:
                abas_existentes = pd.ExcelFile(fonte).sheet_names
            except Exception:
                raise ValueError(
                    _frase_de_arquivo_ilegivel(nome, "Excel", erro_original)
                )
            raise ValueError(
                f"A aba '{aba}' não foi encontrada no arquivo '{nome}'.\n"
                f"As abas disponíveis são: {abas_existentes}.\n"
                f"Verifique o nome (atenção a espaços e maiúsculas/minúsculas) "
                f"e tente novamente."
            )
        except Exception as erro:
            raise ValueError(_frase_de_arquivo_ilegivel(nome, "Excel", erro))

    else:
        # Extensão que não sabemos tratar. Quando o arquivo veio sem extensão
        # nenhuma, a mensagem diz isso em vez de falar de um tipo vazio.
        tipo = f"'{extensao}'" if extensao else "sem extensão no nome"
        raise ValueError(
            f"Não sei ler o arquivo '{nome}': {tipo}.\n"
            f"Por enquanto, o sistema aceita apenas CSV (.csv) e Excel (.xlsx)."
        )

    # --- Passo 3: arrumar o que a planilha traz além dos dados --------------
    tabela = _descartar_vazias(tabela, linhas_a_pular, relato)
    tabela = _converter_colunas(tabela, decimal_virgula, relato)

    # --- Passo 4: devolver a tabela -----------------------------------------
    # Repare: a função NÃO calcula nada e NÃO decide papéis de colunas.
    # Ela só entrega os dados lidos. O resto é tarefa de outras funções.
    #
    # O relato vai junto, em `tabela.attrs`, que é o lugar que o pandas
    # reserva para anotações sobre a tabela. Assim a função continua
    # devolvendo só a tabela, como sempre, e quem quiser saber o que foi
    # ajustado lê `tabela.attrs["leitura"]`.
    tabela.attrs["leitura"] = relato
    return tabela


# ===========================================================================
# A leitura tolerante (quinzena 6, T3)
# ===========================================================================
# Planilha de terceiro raramente vem como a nossa. Os casos abaixo apareceram
# no teste com planilha real de 24/08/2026 e nas bases de setembro, e estão na
# seção 5.1 do plano da quinzena 1. Em todos, a regra é a mesma: ajustar
# sozinho o que tem uma leitura só, e dizer o que foi ajustado.

# Um número escrito como texto. Duas formas, porque o separador decimal muda:
# com ponto (3.5), que é o do Python e do Excel em inglês, e com vírgula
# (3,5), que é o do Excel em português. Na forma brasileira, o ponto que vem
# antes de três dígitos é separador de milhar (1.234,5).
_NUMERO_COM_PONTO = re.compile(r"^[+-]?\d+(\.\d+)?([eE][+-]?\d+)?$")
_NUMERO_SO_COM_VIRGULA = re.compile(r"^[+-]?\d+,\d+$")
_NUMERO_BRASILEIRO = re.compile(r"^[+-]?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?$")

# Um inteiro com zero à esquerda, como o código de filial "001". Quem escreve
# assim está escrevendo um nome, e não uma quantidade.
_ZERO_A_ESQUERDA = re.compile(r"^[+-]?0\d+$")


def _recusar_xls(nome, extensao):
    """
    O Excel antigo (.xls) não é lido, e a frase diz o que fazer.

    Ler .xls pede uma biblioteca a mais (o xlrd), só para um formato que o
    Excel deixou de gravar por padrão em 2007. Sem esta frase, o usuário
    receberia um erro do pandas, em inglês, pedindo para instalar o xlrd.
    """
    if extensao == ".xls":
        raise ValueError(
            f"O arquivo '{nome}' está no formato antigo do Excel (.xls), que o "
            f"sistema não lê.\n"
            f"Abra o arquivo no Excel, use Arquivo, Salvar como, e escolha "
            f"\"Pasta de Trabalho do Excel (.xlsx)\". Depois suba o arquivo novo."
        )


def _frase_de_arquivo_ilegivel(nome, formato, erro):
    """
    A frase de quando o arquivo não abre, em português e com o que fazer.

    O detalhe técnico vai no fim, separado, porque ele vem do pandas e em
    inglês: não serve a quem usa a tela, mas serve a quem for investigar.
    """
    return (
        f"Não consegui ler '{nome}' como {formato}. O arquivo pode estar "
        f"corrompido, protegido por senha, ou ser de outro tipo com a extensão "
        f"trocada.\n"
        f"Abra o arquivo no Excel e salve de novo como .xlsx ou como CSV. Se "
        f"ele abrir no Excel e mesmo assim não subir aqui, avise quem mantém o "
        f"sistema.\n"
        f"(Detalhe técnico: {type(erro).__name__}: {erro})"
    )


def _ler_csv(nome, fonte, linhas_a_pular, relato):
    """
    Lê um CSV descobrindo sozinha a codificação e o separador.

    Devolve (tabela, decimal_virgula). O segundo diz se os números devem ser
    lidos na forma brasileira, e quem converte é `_converter_colunas`.

    Por que não deixar com o pandas. O pandas supõe UTF-8 e vírgula como
    separador. O Excel em português no Windows grava o contrário: separador
    ponto e vírgula, vírgula decimal e, conforme a versão, codificação
    Windows-1252 em vez de UTF-8. Com as suposições do pandas, um arquivo
    assim chega como uma coluna só, ou com um erro em inglês sobre bytes.

    Todas as células são lidas como texto (dtype=str), pelo mesmo motivo do
    Excel: a conversão para número é nossa, para não perder o zero à esquerda.
    """
    # --- Os bytes do arquivo ------------------------------------------------
    if isinstance(fonte, str):
        with open(fonte, "rb") as arquivo:
            conteudo = arquivo.read()
    else:
        conteudo = fonte.read()

    # --- A codificação ------------------------------------------------------
    # UTF-8 primeiro, porque é o que quase tudo grava hoje; o "-sig" aceita a
    # marca que o Excel põe no começo. Se não for UTF-8, é Windows-1252, que é
    # o que o Excel em português grava no "CSV (separado por vírgulas)".
    try:
        texto = conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = conteudo.decode("cp1252", errors="replace")
        relato.append(
            "O arquivo não estava em UTF-8; li com a codificação do Excel no "
            "Windows. Confira se os acentos saíram certos."
        )

    # --- O separador --------------------------------------------------------
    # Olhamos a linha do cabeçalho e contamos os candidatos. A linha de dados
    # não serve, porque nela a vírgula pode ser decimal.
    linhas = texto.splitlines()
    cabecalho = linhas[linhas_a_pular] if len(linhas) > linhas_a_pular else ""
    contagem = {sep: cabecalho.count(sep) for sep in (",", ";", "\t")}
    separador = max(contagem, key=contagem.get)
    if contagem[separador] == 0:
        separador = ","

    decimal_virgula = separador == ";"
    if decimal_virgula:
        relato.append(
            "Li o arquivo com ponto e vírgula separando as colunas e vírgula "
            "nas casas decimais, que é como o Excel em português grava CSV."
        )
    elif separador == "\t":
        relato.append("Li o arquivo com tabulação separando as colunas.")

    try:
        tabela = pd.read_csv(
            StringIO(texto),
            sep=separador,
            skiprows=linhas_a_pular,
            dtype=str,
            skipinitialspace=True,
        )
    except pd.errors.EmptyDataError:
        raise ValueError(
            f"O arquivo '{nome}' está vazio, ou só tem as linhas que foram "
            f"puladas no topo.\n"
            f"Confira se é o arquivo certo e, em Ajustar leitura, se o número "
            f"de linhas a pular não está grande demais."
        )
    except Exception as erro:
        raise ValueError(_frase_de_arquivo_ilegivel(nome, "CSV", erro))

    return tabela, decimal_virgula


def _descartar_vazias(tabela, linhas_a_pular, relato):
    """
    Tira as linhas e as colunas que não têm nada, e diz quais foram.

    A linha vazia aparece quando o cabeçalho ocupa duas linhas com células
    mescladas: o pandas usa a primeira como cabeçalho e lê a segunda como uma
    linha de dados inteiramente em branco. Essa linha fantasma põe um buraco
    em toda coluna, e todas as colunas de números passam a parecer
    incompletas. Foi o achado do teste de 24/08/2026.

    A coluna vazia aparece quando a planilha tem formatação além dos dados: o
    pandas lê a coluna formatada e a chama de "Unnamed: 7".

    O número da linha no relato é o da planilha, contando o cabeçalho e as
    linhas puladas, para a pessoa achar a linha no Excel.
    """
    linhas_vazias = tabela.index[tabela.isna().all(axis=1)]
    if len(linhas_vazias):
        # +2: uma porque o índice começa em 0, outra pelo cabeçalho.
        numeros = [int(i) + 2 + linhas_a_pular for i in linhas_vazias]
        mostrar = ", ".join(str(n) for n in numeros[:5])
        if len(numeros) > 5:
            mostrar += f" e mais {len(numeros) - 5}"
        s = "s" if len(numeros) != 1 else ""
        relato.append(
            f"Descartei {len(numeros)} linha{s} inteiramente vazia{s} "
            f"(linha{s} {mostrar} da planilha)."
        )
        tabela = tabela.drop(index=linhas_vazias).reset_index(drop=True)

    colunas_vazias = [c for c in tabela.columns if tabela[c].isna().all()]
    if colunas_vazias:
        nomes = ", ".join(f"'{c}'" for c in colunas_vazias)
        s = "s" if len(colunas_vazias) != 1 else ""
        relato.append(
            f"Descartei {len(colunas_vazias)} coluna{s} sem nenhum valor: {nomes}."
        )
        tabela = tabela.drop(columns=colunas_vazias)

    return tabela


def _converter_colunas(tabela, decimal_virgula, relato):
    """
    Transforma em número as colunas que são números, e só elas.

    Uma coluna vira número quando TODAS as células preenchidas são números,
    escritos como número ou como texto. Basta uma palavra para a coluna ficar
    como texto, e aí é a tela que diz à pessoa qual célula impede.

    A exceção é o zero à esquerda: uma coluna com "001" fica texto, porque é
    código de unidade, e convertê-la apagaria o zero. Era o defeito anotado em
    24/09/2026, com as filiais do varejo.
    """
    for coluna in tabela.columns:
        preenchidas = tabela[coluna].dropna()
        if preenchidas.empty:
            continue

        textos = [str(v).strip() for v in preenchidas if isinstance(v, str)]
        com_zero = [t for t in textos if _ZERO_A_ESQUERDA.match(t)]
        if com_zero:
            tabela[coluna] = tabela[coluna].map(
                lambda v: v if pd.isna(v) else str(v).strip()
            )
            relato.append(
                f"Mantive '{coluna}' como texto, e não como número, porque tem "
                f"zero à esquerda (ex.: {com_zero[0]})."
            )
            continue

        normalizados = tabela[coluna].map(
            lambda v: v if pd.isna(v) else _numero_como_texto(v, decimal_virgula)
        )
        if normalizados.dropna().size == preenchidas.size:
            tabela[coluna] = pd.to_numeric(normalizados)
        else:
            tabela[coluna] = tabela[coluna].infer_objects()

    return tabela


def _numero_como_texto(valor, decimal_virgula):
    """
    O número que a célula traz, escrito com ponto decimal, ou None.

    Devolve texto, e não número, para o `pd.to_numeric` decidir depois se a
    coluna é de inteiros ou de decimais, como o pandas faria sozinho.

    Com `decimal_virgula` (o CSV com ponto e vírgula), o texto segue a forma
    brasileira: vírgula decimal e ponto de milhar. Sem, aceita "3.5" e também
    "3,5", sem milhar: é a célula de texto no Excel, onde quem digitou em
    português escreveu a vírgula.
    """
    if isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        return str(valor)

    texto = str(valor).strip()
    if decimal_virgula:
        if _NUMERO_BRASILEIRO.match(texto):
            return texto.replace(".", "").replace(",", ".")
        return None
    if _NUMERO_COM_PONTO.match(texto):
        return texto
    if _NUMERO_SO_COM_VIRGULA.match(texto):
        return texto.replace(",", ".")
    return None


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
            Se informado, os dados originais (inputs, outputs, emissões) são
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
            [dados.inputs, dados.outputs_bons, dados.outputs_indesejaveis],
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


# ===========================================================================
# O resultado no formato do contrato, pronto para virar arquivo
# ===========================================================================
# A `salvar_resultados` acima grava a tabela solta que a `calcular_ddf`
# devolve, e continua servindo aos notebooks. As funções abaixo são para o
# ResultadoDEA, que é o que a porta única devolve, e elas devolvem BYTES em
# vez de gravar.
#
# O motivo é o mesmo que fez a `ler_dados` passar a aceitar arquivo sem
# caminho: a tela não tem disco. Quando alguém clica em baixar, o arquivo
# precisa existir na memória e ser entregue ao navegador. Gravar num
# temporário e depois ler de volta funcionaria hoje e viraria lixo acumulando
# no servidor quando a ferramenta for publicada.
#
# Para gravar em disco a partir daqui, de um notebook:
#
#     with open("outputs/resultado.xlsx", "wb") as arquivo:
#         arquivo.write(resultado_em_excel(resultado))


def _tabela_da_configuracao(resultado):
    """
    A configuração e os avisos como tabela, para virar uma aba do Excel.

    Existe por causa da decisão de 21/08/2026: o que produziu o número viaja
    com o número, e aparece na tela, na exportação e no relatório. Um arquivo
    de índices de eficiência que não diz qual modelo os gerou é um arquivo que,
    daqui a três meses, ninguém consegue interpretar.
    """
    config = resultado.configuracao

    linhas = [
        ("Modelo", NOME_DO_MODELO[config.modelo]),
        ("Tipo de retorno", NOME_DO_TIPO_RETORNO[config.tipo_retorno]),
        ("Orientação", config.descricao_da_orientacao()),
        ("Identificador da DMU", config.coluna_id),
        ("Inputs", ", ".join(config.inputs)),
        ("Outputs desejáveis", ", ".join(config.outputs_bons)),
        (
            "Outputs indesejáveis",
            ", ".join(config.outputs_indesejaveis) or "nenhum",
        ),
        (
            "Tratamento do indesejável",
            NOME_DO_TRATAMENTO[config.tratamento_indesejavel]
            if config.tratamento_indesejavel
            else "não se aplica",
        ),
        ("Unidades avaliadas", len(resultado.indices)),
        ("Unidades na fronteira", resultado.quantas_eficientes()),
        ("Como ler o índice de eficiência", resultado.como_ler_o_indice()),
    ]

    for numero, aviso in enumerate(resultado.avisos, start=1):
        texto = " ".join(linha.strip() for linha in aviso.splitlines() if linha.strip())
        linhas.append((f"Aviso {numero}", texto))

    return pd.DataFrame(linhas, columns=["item", "valor"])


def resultado_em_excel(resultado):
    """
    O resultado inteiro como um arquivo Excel, em bytes.

    Uma aba por gaveta do contrato, mais a aba da configuração:

        configuracao   o que produziu estes números
        indices        uma linha por DMU, da mais eficiente para a menos
        folgas         uma linha por DMU, uma coluna por variável
        alvos          uma linha por DMU, uma coluna por variável
        benchmarks     uma linha por DMU, com as referências e os lambdas
                       lado a lado, do maior lambda para o menor

    A configuração vem primeiro de propósito: é a primeira aba que abre, e é a
    que responde "de onde saiu isto".
    """
    memoria = BytesIO()

    # A tabela da configuração guarda as colunas como "item" e "valor", porque
    # o relatório em PDF lê por esses nomes. Só no Excel elas ganham maiúscula.
    configuracao = _tabela_da_configuracao(resultado).rename(
        columns={"item": "Item", "valor": "Valor"}
    )

    with pd.ExcelWriter(memoria, engine="openpyxl") as escritor:
        configuracao.to_excel(
            escritor, sheet_name="configuracao", index=False
        )
        # Na aba dos índices, as duas colunas de número ganham o nome que a
        # tela mostra, com o β e a conta da eficiência. Pedido da Profa. Lidia
        # em 09/11/2026. O CSV fica com os códigos, porque é para programa ler.
        resultado.indices_ordenados().rename(columns={
            "indice_eficiencia": NOME_DO_INDICE[resultado.configuracao.modelo],
            "eficiencia": resultado.nome_da_eficiencia(),
        }).to_excel(
            escritor, sheet_name="indices", index=False
        )
        for nome, tabela in (
            ("folgas", resultado.folgas),
            ("alvos", resultado.alvos),
            ("benchmarks", benchmarks_numa_linha(resultado.benchmarks)),
        ):
            if tabela is not None:
                tabela.to_excel(escritor, sheet_name=nome, index=False)

        for aba in escritor.book.worksheets:
            _formatar_aba(aba)

    return memoria.getvalue()


def benchmarks_numa_linha(benchmarks):
    """
    Os benchmarks com uma linha por DMU: a DMU, depois a referência 1 e o
    lambda 1, a referência 2 e o lambda 2, e assim por diante, do maior
    lambda para o menor. Pedido da Profa. Lidia em 09/11/2026.

    A DMU com menos referências fica com as últimas células vazias. O CSV e a
    tela continuam com uma linha por par (DMU, referência).

    É pública porque o PDF organiza os benchmarks do mesmo jeito (pedido de
    Julia em 09/11/2026), e os dois precisam sair iguais.
    """
    if benchmarks is None or len(benchmarks) == 0:
        return benchmarks

    coluna_id = benchmarks.columns[0]
    linhas = []
    # sort=False mantém as DMUs na ordem dos dados, como nas outras abas.
    for dmu, pares in benchmarks.groupby(coluna_id, sort=False):
        linha = {coluna_id: dmu}
        pares = pares.sort_values("lambda", ascending=False, kind="stable")
        for n, (referencia, lam) in enumerate(
            zip(pares["referencia"], pares["lambda"]), start=1
        ):
            linha[f"Referência {n}"] = referencia
            linha[f"λ {n}"] = lam
        linhas.append(linha)

    # A linha com mais referências decide as colunas; as outras ficam com vazio.
    mais_longa = max(linhas, key=len)
    return pd.DataFrame(linhas, columns=list(mais_longa))


# As cores são as do Excel para "Plano de Fundo 2": mais escura 25% no
# cabeçalho e mais escura 10% na primeira coluna. Escritas em RGB, e não como
# cor do tema, para saírem iguais em qualquer versão do Excel.
CINZA_DO_CABECALHO = "AEAAAA"
CINZA_DA_PRIMEIRA_COLUNA = "D0CECE"
LARGURA_MAXIMA_DA_COLUNA = 100


def _formatar_aba(aba):
    """
    Dá a uma aba do Excel a formatação que Julia definiu em 09/11/2026, a
    partir de uma planilha que ela formatou à mão:

        cabeçalho         negrito, cinza mais escuro
        primeira coluna   cinza mais claro (a DMU, ou o item da configuração)
        todas as células  centralizadas, com borda fina
        colunas           largas o bastante para o texto mais longo

    Só a aparência muda. Os valores continuam os mesmos, e quem relê o
    arquivo pelo pandas recebe as mesmas tabelas.
    """
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    fio = Side(style="thin")
    borda = Border(left=fio, right=fio, top=fio, bottom=fio)
    centro = Alignment(horizontal="center")
    cabecalho = PatternFill("solid", fgColor=CINZA_DO_CABECALHO)
    primeira_coluna = PatternFill("solid", fgColor=CINZA_DA_PRIMEIRA_COLUNA)

    for linha in aba.iter_rows():
        for celula in linha:
            celula.border = borda
            celula.alignment = centro
            if celula.row == 1:
                celula.font = Font(bold=True)
                celula.fill = cabecalho
            elif celula.column == 1:
                celula.fill = primeira_coluna

    def tamanho(valor):
        # O Excel mostra um número com até uns 11 caracteres, mesmo que ele
        # tenha mais casas guardadas; contar todas deixaria a coluna larga demais.
        if isinstance(valor, (int, float)) and not isinstance(valor, bool):
            return min(len(str(valor)), 11)
        return len(str(valor))

    for coluna in aba.columns:
        maior = max(tamanho(c.value) for c in coluna if c.value is not None)
        letra = coluna[0].column_letter
        aba.column_dimensions[letra].width = min(maior + 3, LARGURA_MAXIMA_DA_COLUNA)


def resultado_em_csv(resultado):
    """
    Os índices de eficiência, em CSV, em bytes, com a configuração em cada
    linha.

    CSV não tem abas, então aqui vai apenas a tabela principal. Espalhar as
    quatro gavetas em quatro arquivos seria pior de usar do que um Excel só, e
    quem quer as quatro tem o Excel ao lado.

    **A configuração vai em quatro colunas no começo**, repetidas em toda
    linha: modelo, tipo de retorno, orientação e tratamento do indesejável.
    Até a T6 da quinzena 6 (22/10/2026), o CSV levava só os índices, e a regra
    de 21/08/2026 pede que o tratamento viaje com o resultado também na
    exportação. Colunas repetidas foram escolhidas, e não linhas de comentário
    no topo, porque o Excel e o pandas leem o comentário como dado; é também o
    formato dos gabaritos em `gabaritos/`. Os valores são os códigos do
    contrato ("bcc", "VRS", "outputs", "input"), para o arquivo poder ser lido
    por um programa. Na DDF a orientação é a lista das variáveis orientadas,
    separadas por ponto e vírgula.

    O utf-8-sig é o que faz o Excel abrir os acentos corretamente.
    """
    config = resultado.configuracao
    tabela = resultado.indices_ordenados().copy()

    if REGRAS_DO_MODELO[config.modelo]["orienta_variaveis"]:
        orientacao = ";".join(config.orientadas_efetivas())
    else:
        orientacao = config.orientacao

    tabela.insert(0, "modelo", config.modelo)
    tabela.insert(1, "tipo_retorno", config.tipo_retorno)
    tabela.insert(2, "orientacao", orientacao)
    tabela.insert(3, "tratamento_indesejavel", config.tratamento_indesejavel or "nenhum")

    return tabela.to_csv(index=False).encode("utf-8-sig")


def nome_de_arquivo(resultado, extensao):
    """
    Um nome de arquivo que diz o que o arquivo é.

    Ex.: "pandea_ddf_VRS.xlsx" ou "pandea_bcc_VRS_outputs_inverso.xlsx". O
    modelo e o tipo de retorno entram no nome pela mesma razão que entram na
    aba de configuração: dois arquivos baixados na mesma tarde, um em CRS e
    outro em VRS, precisam ser distinguíveis na pasta de downloads sem abrir os
    dois.

    Nos modelos radiais entram também a orientação e, quando há, o tratamento
    do indesejável (T6 da quinzena 6). Sem eles, o BCC com "input" e o BCC com
    "inverso" saíam com o mesmo nome.

    Na DDF a orientação é uma lista de variáveis, e os nomes delas deixariam o
    nome do arquivo longo demais. Na direção padrão (todos os outputs) nada
    entra, e o nome continua o de sempre. Fora dela, entram os papéis que a
    direção move: "pandea_ddf_VRS_direcao_indesejaveis.xlsx" é a direção só
    no gás. Até a T5 da quinzena 7 nada entrava, e a DDF de direção padrão e a
    de direção só no gás saíam com o mesmo nome, uma sobrescrevendo a outra na
    pasta de downloads. Duas direções diferentes com os mesmos papéis ainda
    saem iguais; a aba de configuração diz qual é qual.
    """
    config = resultado.configuracao
    partes = ["pandea", config.modelo, config.tipo_retorno]
    if not REGRAS_DO_MODELO[config.modelo]["orienta_variaveis"]:
        partes.append(config.orientacao)
    else:
        direcao = set(config.orientadas_efetivas())
        padrao = set(config.outputs_bons) | set(config.outputs_indesejaveis)
        if direcao != padrao:
            papeis = [
                rotulo
                for rotulo, colunas in (
                    ("inputs", config.inputs),
                    ("desejaveis", config.outputs_bons),
                    ("indesejaveis", config.outputs_indesejaveis),
                )
                if direcao & set(colunas)
            ]
            partes.append("direcao_" + "_".join(papeis))
    if config.tratamento_indesejavel:
        partes.append(config.tratamento_indesejavel)
    return "_".join(partes) + f".{extensao}"
