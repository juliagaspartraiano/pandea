"""
utils.py — Apoio: validação e preparação dos dados do PANDEA
=================================================================

Este arquivo faz parte da BIBLIOTECA (o núcleo do sistema).
Lugar definitivo dele no projeto: src/pandea/utils.py

Responsabilidade desta camada: conferir e preparar os dados ANTES do
cálculo — fazer faxina nos nomes, validar papéis das colunas e avisar
sobre coisas que merecem atenção. Ela NÃO calcula eficiência.
"""

import pandas as pd     # "pandas": ferramenta que trabalha com tabelas (como um Excel dentro do Python)
from dataclasses import dataclass, field   # forma enxuta de criar um "molde de pacote" com gavetas fixas
from typing import List                     # só para documentar os tipos das gavetas


def limpar_nomes_colunas(tabela):
    """
    Remove espaços sobrando dos nomes das colunas de uma tabela.

    O que faz:
        Tira espaços do começo e do fim de cada nome de coluna, inclusive
        espaços "invisíveis" (como o caractere \\xa0, comum quando se copia
        texto do Excel ou da web). Isso evita um problema chato: você digita
        "Produção" mas a planilha guardou "Produção " (com um espaço escondido
        no fim), e o sistema diz que "não achou" a coluna, mesmo os dois
        parecendo idênticos na tela.

    O que recebe:
        tabela (DataFrame do pandas):
            A tabela lida do arquivo, com os nomes de coluna possivelmente
            "sujos".

    O que devolve:
        Uma NOVA tabela, idêntica à original, mas com os nomes de coluna
        limpos. A tabela original não é alterada.

    Exemplo:
        # Antes:  colunas = ["Produção\\xa0", "Vendas "]
        tabela = limpar_nomes_colunas(tabela)
        # Depois: colunas = ["Produção", "Vendas"]
    """

    # Trabalhamos numa cópia para não mexer na tabela original do usuário.
    tabela = tabela.copy()

    nomes_limpos = []
    for nome in tabela.columns:
        # str(nome) garante que funciona mesmo se o nome não for texto.
        texto = str(nome)

        # Trocamos o espaço "invisível" \xa0 por um espaço comum...
        texto = texto.replace("\xa0", " ")

        # ...e então .strip() remove espaços comuns do começo e do fim.
        texto = texto.strip()

        nomes_limpos.append(texto)

    # Aplicamos os nomes já limpos de volta à tabela.
    tabela.columns = nomes_limpos
    return tabela


# ===========================================================================
# O "pacote organizado" (molde) que guarda os dados já separados por papel.
# ===========================================================================
# Um "dataclass" é só um jeito enxuto de definir um pacote com gavetas de
# nome fixo. Depois de criado, você acessa as gavetas com ponto, por exemplo:
#     dados.inputs   ou   dados.nomes_dmus
@dataclass
class DadosDDF:
    """
    Pacote com os dados já organizados por papel, pronto para o cálculo.

    Gavetas:
        nomes_dmus (lista):
            Os nomes/códigos das unidades avaliadas (ex.: A, B, C...).
        inputs (tabela):
            Só as colunas de inputs (recursos a economizar).
        outputs_bons (tabela):
            Só as colunas de outputs desejáveis (produtos a aumentar).
        outputs_indesejaveis (tabela):
            Só as colunas de outputs indesejáveis (emissões a reduzir).
        variaveis_transladadas (dicionário):
            Registro das variáveis que tinham valores negativos e foram
            "transladadas" (deslocadas para o positivo). Para cada uma, guarda
            o quanto foi somado. Ex.: {"Lucro": 6.0}. Vazio {} se não houve
            translação. Essas variáveis NÃO recebem melhoria no cálculo (saem
            do vetor direcional), conforme a orientação da professora.
        avisos (lista de textos):
            Os mesmos avisos que a função imprime ao classificar, guardados
            também aqui. Lista vazia quando não houve nenhum.

            Por que guardar além de imprimir: quem chama a biblioteca de um
            notebook lê os avisos impressos, mas uma tela de navegador não vê
            o que foi impresso no terminal. Guardando na gaveta, qualquer
            interface consegue mostrá-los a quem está usando.
    """
    nomes_dmus: List
    inputs: pd.DataFrame
    outputs_bons: pd.DataFrame
    outputs_indesejaveis: pd.DataFrame
    variaveis_transladadas: dict
    avisos: List[str] = field(default_factory=list)


def classificar_variaveis(tabela, coluna_id, inputs,
                          outputs_bons, outputs_indesejaveis):
    """
    Confere e organiza as colunas da tabela por papel, devolvendo um pacote.

    O que faz:
        Recebe a tabela (já com nomes limpos) e a SUA indicação de quais
        colunas são o quê. Confere se está tudo em ordem, avisa sobre o que
        merece atenção, e devolve um pacote DadosDDF com os dados separados
        por papel, pronto para a etapa de cálculo.

    O que recebe:
        tabela (tabela do pandas):
            Os dados lidos do arquivo (de preferência já passados pela
            função limpar_nomes_colunas).
        coluna_id (texto):
            O nome da coluna que identifica cada unidade.
            Ex.: "Produtor (código)- DMUs"
        inputs (lista de textos):
            Nomes das colunas de inputs. Ex.: ["Fertilizantes (kg)", "Pesticidas (kg)"]
        outputs_bons (lista de textos):
            Nomes das colunas de produtos desejáveis. Ex.: ["Produção", "Vendas"]
        outputs_indesejaveis (lista de textos):
            Nomes das colunas de emissões/pressões. Ex.: ["Emissões"]

    O que devolve:
        Um pacote DadosDDF, com as gavetas: nomes_dmus, inputs,
        outputs_bons e outputs_indesejaveis.

    Avisos (NÃO interrompem; apenas alertam):
        - se alguma variável tiver valores NEGATIVOS, ela é TRANSLADADA
          (somada uma constante = |mínimo|+1 para virar positiva). O aviso
          informa qual variável, e lembra que ela sai do vetor direcional e
          que o cálculo passa a exigir VRS;
        - se houver poucas unidades para o número de variáveis
          (regra prática de DEA: nº de DMUs >= 3 x (inputs + outputs)).
        Zeros NÃO geram aviso (são aceitáveis nesta formulação).

    Erros (INTERROMPEM, com mensagem amigável):
        - se algum nome de coluna citado não existir na tabela;
        - se alguma coluna for usada em mais de um papel;
        - se alguma coluna numérica contiver texto em vez de números.

    Exemplo:
        dados = classificar_variaveis(
            tabela,
            coluna_id="Produtor (código)- DMUs",
            inputs=["Fertilizantes (kg)", "Pesticidas (kg)"],
            outputs_bons=["Produção", "Vendas"],
            outputs_indesejaveis=["Emissões"],
        )
        dados.inputs        # tabela só com os inputs
        dados.nomes_dmus     # ['A', 'B', 'C', ...]
    """

    # --- Passo 1: conferir se TODAS as colunas citadas existem --------------
    # Juntamos todos os nomes que o usuário citou (id + os três papéis)...
    todas_citadas = [coluna_id] + list(inputs) + list(outputs_bons) + list(outputs_indesejaveis)
    colunas_reais = list(tabela.columns)

    # ...e vemos se alguma não está na tabela.
    nao_encontradas = [nome for nome in todas_citadas if nome not in colunas_reais]
    if nao_encontradas:
        raise ValueError(
            f"Estas colunas que você indicou NÃO existem na tabela: {nao_encontradas}.\n"
            f"As colunas disponíveis são: {colunas_reais}.\n"
            f"Dica: confira acentos, espaços e maiúsculas/minúsculas. "
            f"Se necessário, rode antes a função limpar_nomes_colunas."
        )

    # --- Passo 2: conferir se nenhuma coluna foi usada em dois papéis -------
    # Se um nome aparece mais de uma vez na lista de citados, há papel duplo.
    vistos = set()
    repetidas = set()
    for nome in todas_citadas:
        if nome in vistos:
            repetidas.add(nome)
        vistos.add(nome)
    if repetidas:
        raise ValueError(
            f"Estas colunas foram usadas em mais de um papel ao mesmo tempo: "
            f"{sorted(repetidas)}.\n"
            f"Cada coluna deve ter um único papel (id, input, output bom "
            f"ou output indesejável)."
        )

    # --- Passo 3: conferir se as colunas numéricas têm mesmo números --------
    colunas_numericas = list(inputs) + list(outputs_bons) + list(outputs_indesejaveis)
    nao_numericas = []
    for nome in colunas_numericas:
        # pd.to_numeric com errors="coerce" troca por "vazio" o que não for
        # número; se sobrar algum vazio, é porque havia texto ali.
        convertida = pd.to_numeric(tabela[nome], errors="coerce")
        if convertida.isna().any():
            nao_numericas.append(nome)
    if nao_numericas:
        raise ValueError(
            f"Estas colunas deveriam conter apenas números, mas têm algum "
            f"texto ou célula vazia: {nao_numericas}.\n"
            f"Verifique a planilha (ex.: uma célula escrita 'n/d' ou em branco)."
        )

    # --- Passo 4: TRANSLAÇÃO de variáveis com valores negativos ------------
    # Orientação da professora: negativos não bloqueiam. Em vez disso, fazemos
    # uma "translação de eixos": somamos uma constante fixa a TODOS os valores
    # daquela variável, de modo que o menor valor vire +1 (constante = |mín|+1).
    # Como deslocamos todos igualmente, as comparações relativas se mantêm.
    # IMPORTANTE: a variável transladada NÃO recebe melhoria no cálculo (sai do
    # vetor direcional) e o cálculo passa a EXIGIR VRS — isso é tratado no core.
    nomes_unidades = list(tabela[coluna_id])
    tabela = tabela.copy()                 # não alteramos a tabela original
    variaveis_transladadas = {}            # registro: {nome_coluna: constante}
    avisos = []

    for nome in colunas_numericas:
        coluna = tabela[nome].to_numpy(dtype=float)
        minimo = coluna.min()
        if minimo < 0:
            # constante = |mínimo| + 1  ->  o menor valor passa a ser +1
            constante = abs(minimo) + 1
            tabela[nome] = coluna + constante
            variaveis_transladadas[nome] = float(constante)
            unidades_neg = [
                str(nomes_unidades[i]) for i in range(len(coluna)) if coluna[i] < 0
            ]
            avisos.append(
                f"  - A variável '{nome}' tinha valores negativos "
                f"(unidade(s): {', '.join(unidades_neg)}). Foi aplicada uma "
                f"TRANSLAÇÃO: somei {constante:g} a todos os valores dela para "
                f"torná-los positivos.\n"
                f"    Consequências (conforme a orientação do trabalho): o cálculo "
                f"usará VRS, e esta variável NÃO receberá melhoria (β) — ela entra "
                f"apenas como referência. A interpretação do β passa a se referir "
                f"às demais variáveis."
            )

    # (Zeros não geram aviso: conforme a professora, "não tem problema, pode deixar".)

    # --- Passo 5 (AVISO): poucas unidades para tantas variáveis -------------
    n_dmus = len(tabela)
    n_variaveis = len(inputs) + len(outputs_bons) + len(outputs_indesejaveis)
    minimo_recomendado = 3 * n_variaveis
    if n_dmus < minimo_recomendado:
        avisos.append(
            f"  - Você tem {n_dmus} unidades para {n_variaveis} variáveis. "
            f"A regra prática de DEA sugere pelo menos {minimo_recomendado} "
            f"unidades (3 x variáveis). Com poucas unidades, o modelo tende a "
            f"considerar quase todas eficientes, perdendo poder de comparação."
        )

    # Mostramos os avisos juntos, se houver. (Avisos NÃO interrompem.)
    # Além de imprimir, eles vão guardados no pacote, para que uma tela de
    # navegador também consiga mostrá-los: lá não se vê o que foi impresso
    # no terminal.
    if avisos:
        print("AVISOS (não impedem o cálculo, mas vale conferir):")
        for a in avisos:
            print(a)

    # --- Passo 6: montar e devolver o pacote organizado ---------------------
    pacote = DadosDDF(
        nomes_dmus=list(tabela[coluna_id]),
        inputs=tabela[list(inputs)].copy(),
        outputs_bons=tabela[list(outputs_bons)].copy(),
        outputs_indesejaveis=tabela[list(outputs_indesejaveis)].copy(),
        variaveis_transladadas=variaveis_transladadas,
        avisos=[a.strip() for a in avisos],
    )
    return pacote


# ===========================================================================
# A REGRA DO TIPO DE RETORNO
# ===========================================================================
# Morava em core.py até 16/09/2026. Veio para cá na quinzena 3, quando o
# cálculo da DDF saiu do core: a regra é comum aos três modelos, e deixá-la
# no core obrigaria o ddf.py a importar o core, que importa o ddf.


def tipo_de_retorno_efetivo(dados, tipo_retorno):
    """
    Diz qual tipo de retorno o cálculo vai realmente usar, e por quê.

    Existe para que a regra fique escrita num lugar só, e mora aqui porque é
    esta camada que faz a translação que a obriga. Vale para os três modelos:
    o core.py a chama no passo 3, e o ddf.py a chama quando o notebook entra
    pela porta dele. Quem
    calcula pelo notebook lê o aviso impresso no terminal; quem calcula pela
    tela precisa do mesmo aviso como texto, porque numa página de navegador o
    print não vai a lugar nenhum.

    Devolve (tipo_de_retorno, aviso). O aviso vale None quando nada mudou.
    """
    transladadas = getattr(dados, "variaveis_transladadas", {}) or {}

    if transladadas and tipo_retorno == "CRS":
        aviso = (
            f"Há variável(is) transladada(s) por conter valores negativos "
            f"({', '.join(transladadas)}). A translação exige VRS, então mudei "
            f"automaticamente de CRS para VRS."
        )
        return "VRS", aviso

    return tipo_retorno, None
