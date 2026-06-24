"""
utils.py — Apoio: validação e preparação dos dados do Sistema DDF
=================================================================

Este arquivo faz parte da BIBLIOTECA (o núcleo do sistema).
Lugar definitivo dele no projeto: src/ddf/utils.py

Responsabilidade desta camada: conferir e preparar os dados ANTES do
cálculo — fazer faxina nos nomes, validar papéis das colunas e avisar
sobre coisas que merecem atenção. Ela NÃO calcula eficiência.
"""

import pandas as pd     # "pandas": ferramenta que trabalha com tabelas (como um Excel dentro do Python)
from dataclasses import dataclass   # forma enxuta de criar um "molde de pacote" com gavetas fixas
from typing import List             # só para documentar os tipos das gavetas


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
#     dados.insumos   ou   dados.nomes_dmus
@dataclass
class DadosDDF:
    """
    Pacote com os dados já organizados por papel, pronto para o cálculo.

    Gavetas:
        nomes_dmus (lista):
            Os nomes/códigos das unidades avaliadas (ex.: A, B, C...).
        insumos (tabela):
            Só as colunas de insumos (recursos a economizar).
        outputs_bons (tabela):
            Só as colunas de outputs desejáveis (produtos a aumentar).
        outputs_indesejaveis (tabela):
            Só as colunas de outputs indesejáveis (emissões a reduzir).
    """
    nomes_dmus: List
    insumos: pd.DataFrame
    outputs_bons: pd.DataFrame
    outputs_indesejaveis: pd.DataFrame


def classificar_variaveis(tabela, coluna_id, insumos,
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
        insumos (lista de textos):
            Nomes das colunas de insumos. Ex.: ["Fertilizantes (kg)", "Pesticidas (kg)"]
        outputs_bons (lista de textos):
            Nomes das colunas de produtos desejáveis. Ex.: ["Produção", "Vendas"]
        outputs_indesejaveis (lista de textos):
            Nomes das colunas de emissões/pressões. Ex.: ["Emissões"]

    O que devolve:
        Um pacote DadosDDF, com as gavetas: nomes_dmus, insumos,
        outputs_bons e outputs_indesejaveis.

    Avisos (NÃO interrompem; apenas alertam):
        - se houver valores ZERO (a direção de melhoria proporcional "some"
          naquela variável, e o β da unidade pode ficar distorcido);
        - se houver poucas unidades para o número de variáveis
          (regra prática de DEA: nº de DMUs >= 3 x (insumos + outputs)).

    Erros (INTERROMPEM, com mensagem amigável):
        - se algum nome de coluna citado não existir na tabela;
        - se alguma coluna for usada em mais de um papel;
        - se alguma coluna numérica contiver texto em vez de números;
        - se houver valores NEGATIVOS (inválidos para esta formulação da DDF).

    Exemplo:
        dados = classificar_variaveis(
            tabela,
            coluna_id="Produtor (código)- DMUs",
            insumos=["Fertilizantes (kg)", "Pesticidas (kg)"],
            outputs_bons=["Produção", "Vendas"],
            outputs_indesejaveis=["Emissões"],
        )
        dados.insumos        # tabela só com os insumos
        dados.nomes_dmus     # ['A', 'B', 'C', ...]
    """

    # --- Passo 1: conferir se TODAS as colunas citadas existem --------------
    # Juntamos todos os nomes que o usuário citou (id + os três papéis)...
    todas_citadas = [coluna_id] + list(insumos) + list(outputs_bons) + list(outputs_indesejaveis)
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
            f"Cada coluna deve ter um único papel (id, insumo, output bom "
            f"ou output indesejável)."
        )

    # --- Passo 3: conferir se as colunas numéricas têm mesmo números --------
    colunas_numericas = list(insumos) + list(outputs_bons) + list(outputs_indesejaveis)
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

    # --- Passo 4 (ERRO): valores negativos --------------------------------
    # Negativos não são válidos nesta formulação da DDF (orientação C, com
    # vetor direcional proporcional aos próprios valores). Bloqueamos com uma
    # mensagem que aponta a coluna e as unidades afetadas.
    nomes_unidades = list(tabela[coluna_id])
    problemas_negativos = []
    for nome in colunas_numericas:
        coluna = tabela[nome].to_numpy()
        # Quais unidades têm valor negativo nesta coluna?
        unidades_neg = [
            str(nomes_unidades[i]) for i in range(len(coluna)) if coluna[i] < 0
        ]
        if unidades_neg:
            problemas_negativos.append(
                f"  - Coluna '{nome}': unidade(s) {', '.join(unidades_neg)}"
            )
    if problemas_negativos:
        detalhe = "\n".join(problemas_negativos)
        raise ValueError(
            "Encontrei valores NEGATIVOS, que não são válidos para esta "
            "formulação da DDF (orientação C, com vetor direcional proporcional "
            "aos próprios valores):\n"
            f"{detalhe}\n"
            "Revise esses dados. Se um valor negativo for legítimo no seu caso, "
            "será preciso adotar uma formulação diferente da DDF (preparada para "
            "negativos) — converse com a orientação do trabalho antes de prosseguir."
        )

    # --- Passo 5 (AVISO): valores zero ------------------------------------
    # Zeros não bloqueiam, mas merecem alerta: onde o valor é zero, a direção
    # de melhoria proporcional "some", e o β daquela unidade pode distorcer.
    avisos = []
    for nome in colunas_numericas:
        coluna = tabela[nome].to_numpy()
        unidades_zero = [
            str(nomes_unidades[i]) for i in range(len(coluna)) if coluna[i] == 0
        ]
        if unidades_zero:
            avisos.append(
                f"  - Valores ZERO encontrados em '{nome}': "
                f"unidade(s) {', '.join(unidades_zero)}.\n"
                f"    Nesta formulação, a direção de melhoria é proporcional ao "
                f"valor da unidade; onde o valor é zero, o modelo não \"empurra\" "
                f"aquela variável, e o β daquela unidade pode ficar distorcido. "
                f"Confirme se o zero é real."
            )

    # --- Passo 6 (AVISO): poucas unidades para tantas variáveis -------------
    n_dmus = len(tabela)
    n_variaveis = len(insumos) + len(outputs_bons) + len(outputs_indesejaveis)
    minimo_recomendado = 3 * n_variaveis
    if n_dmus < minimo_recomendado:
        avisos.append(
            f"  - Você tem {n_dmus} unidades para {n_variaveis} variáveis. "
            f"A regra prática de DEA sugere pelo menos {minimo_recomendado} "
            f"unidades (3 x variáveis). Com poucas unidades, o modelo tende a "
            f"considerar quase todas eficientes, perdendo poder de comparação."
        )

    # Mostramos os avisos juntos, se houver. (Avisos NÃO interrompem.)
    if avisos:
        print("AVISOS (não impedem o cálculo, mas vale conferir):")
        for a in avisos:
            print(a)

    # --- Passo 7: montar e devolver o pacote organizado ---------------------
    pacote = DadosDDF(
        nomes_dmus=list(tabela[coluna_id]),
        insumos=tabela[list(insumos)].copy(),
        outputs_bons=tabela[list(outputs_bons)].copy(),
        outputs_indesejaveis=tabela[list(outputs_indesejaveis)].copy(),
    )
    return pacote
