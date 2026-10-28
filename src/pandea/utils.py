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

from pandea.contrato import (
    MODELOS_IMPLEMENTADOS,
    NOME_DA_ORIENTACAO,
    NOME_DO_MODELO,
    NOME_DO_TRATAMENTO,
    REGRAS_DO_MODELO,
    TRATAMENTOS_IMPLEMENTADOS,
)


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


def colunas_com_negativos(tabela, colunas):
    """
    Quais das colunas citadas têm pelo menos um valor negativo.

    Uma linha de conta, mas mora aqui por ser a definição de "variável que vai
    ser transladada", e três lugares precisam dela: a classificação, que faz a
    translação; a tela, que precisa saber ANTES de calcular quais variáveis
    não podem ser orientadas e qual modelo não pode ser oferecido; e as
    conferências logo abaixo. Escrita em três lugares, uma hora as três
    versões discordariam.

    Colunas que não forem numéricas são ignoradas em silêncio: quem reclama
    delas é a conferência de tipo da `classificar_variaveis`, e não esta.

    Devolve a lista dos nomes, na ordem em que foram citados.
    """
    negativas = []
    for nome in colunas:
        if nome not in tabela.columns:
            continue
        numeros = pd.to_numeric(tabela[nome], errors="coerce")
        if numeros.notna().any() and numeros.min() < 0:
            negativas.append(nome)
    return negativas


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

    for nome in colunas_com_negativos(tabela, colunas_numericas):
        coluna = tabela[nome].to_numpy(dtype=float)
        minimo = coluna.min()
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


# ===========================================================================
# AS DUAS REGRAS DA TRANSLAÇÃO, DECIDIDAS EM 21/09/2026
# ===========================================================================
# A translação de eixos existe desde 27/06/2026: variável com valor negativo
# recebe uma constante somada a ela inteira, e passa a ser positiva. O que a
# reunião de 21/09 acrescentou foram os dois limites dela, que as funções
# abaixo aplicam.
#
# Elas moram aqui, e não na tela, porque valem também para quem chama a
# biblioteca de um notebook. E moram aqui, e não no contrato, porque dependem
# de olhar os dados: só depois de classificar as variáveis se sabe quais
# foram transladadas.


def motivo_do_bloqueio_por_negativos(modelo, variaveis_negativas):
    """
    Por que este modelo não pode rodar com estas variáveis negativas.

    Devolve o texto pronto, ou None quando não há bloqueio nenhum.

    Existe separado da conferência logo abaixo porque os dois lados precisam
    da MESMA frase em momentos diferentes. O motor a usa para recusar, depois
    de classificar as variáveis. A tela a usa antes disso, para desligar o
    cartão do modelo e dizer ali mesmo por que ele está desligado, sem esperar
    a pessoa apertar calcular para descobrir. Escrita duas vezes, a tela e o
    motor acabariam explicando a mesma recusa de dois jeitos.

    A regra é lida de REGRAS_DO_MODELO, e não escrita com o nome "ccr": o que
    a torna verdadeira é o modelo não admitir VRS, e não a sigla dele.
    """
    if not variaveis_negativas:
        return None
    if "VRS" in REGRAS_DO_MODELO[modelo]["tipos_retorno"]:
        return None

    nome_modelo = NOME_DO_MODELO[modelo]
    lista = ", ".join(f"'{c}'" for c in variaveis_negativas)

    alternativos = [
        NOME_DO_MODELO[m]
        for m, regras in REGRAS_DO_MODELO.items()
        if "VRS" in regras["tipos_retorno"] and m in MODELOS_IMPLEMENTADOS
    ]
    if not alternativos:
        alternativos = [
            NOME_DO_MODELO[m]
            for m, regras in REGRAS_DO_MODELO.items()
            if "VRS" in regras["tipos_retorno"]
        ]

    return (
        f"O modelo {nome_modelo} não pode ser usado com esta tabela.\n"
        f"Por que: {lista} tem valor negativo. O tratamento de valor negativo "
        f"é a translação de eixos, que soma uma constante à variável inteira, "
        f"e a translação só é válida com retornos variáveis de escala (VRS), "
        f"porque se apoia na restrição de convexidade. O {nome_modelo} existe "
        f"apenas com retornos constantes de escala (CRS), então as duas coisas "
        f"não cabem juntas.\n"
        f"O que fazer: escolher um modelo que calcule em VRS "
        f"({', '.join(alternativos)}); ou tirar a variável negativa do modelo, "
        f"marcando a coluna como ignorada."
    )


def motivo_sem_tratamento_do_indesejavel(modelo, colunas_indesejaveis, tratamento=None):
    """
    Por que este modelo não calcula com estas colunas indesejáveis, por ora.

    Devolve o texto pronto, ou None quando não há impedimento: o modelo trata o
    indesejável sozinho, como a DDF, não há coluna indesejável, ou o
    tratamento escolhido já calcula (`TRATAMENTOS_IMPLEMENTADOS`).

    Os dois textos possíveis:
      - sem tratamento escolhido, é a pendência que a tela mostra enquanto o
        campo "Output indesejável" estiver sem escolha (desde a T6 da quinzena
        5, 09/10/2026), e diz as duas alternativas e a DDF;
      - com um tratamento que ainda não calcula, é o que o motor diz a quem o
        pedir. Desde a T5 os dois calculam, e este texto só volta a aparecer
        se entrar um terceiro tratamento no contrato antes de ele calcular.

    É a T6 da quinzena 4. Os modelos radiais não tratam output indesejável, e as
    duas alternativas decididas com a Profa. Lidia em 21/08/2026 (a coluna vai
    para o lado dos inputs, ou vira 1/b e entra como output desejável) chegam
    na quinzena 5. Até lá, o que existe são duas saídas, e a frase diz as duas.

    Separada pelo mesmo motivo de `motivo_do_bloqueio_por_negativos`: a tela
    precisa dela antes de calcular, para avisar e desligar o botão, e o motor
    precisa dela para recusar quando é chamado de um notebook. Escrita duas
    vezes, as duas explicações divergiriam.

    A regra é lida de REGRAS_DO_MODELO, e não escrita com o nome "bcc": vale
    igual para o CCR quando ele entrar.
    """
    if not colunas_indesejaveis:
        return None
    if REGRAS_DO_MODELO[modelo]["trata_indesejavel"]:
        return None
    if tratamento in TRATAMENTOS_IMPLEMENTADOS:
        return None

    nome_modelo = NOME_DO_MODELO[modelo]
    lista = ", ".join(f"'{c}'" for c in colunas_indesejaveis)

    if tratamento is not None:
        prontos = ", ".join(f"'{t}'" for t in TRATAMENTOS_IMPLEMENTADOS)
        return (
            f"O tratamento '{tratamento}' ({NOME_DO_TRATAMENTO[tratamento]}) "
            f"ainda não calcula no {nome_modelo}, e {lista} está marcada como "
            f"indesejável.\n"
            f"Ele chega na quinzena 5 do cronograma. Hoje calcula o tratamento "
            f"{prontos}, ou a DDF, que trata o indesejável na própria formulação."
        )
    que_tratam = ", ".join(
        NOME_DO_MODELO[m]
        for m, regras in REGRAS_DO_MODELO.items()
        if regras["trata_indesejavel"] and m in MODELOS_IMPLEMENTADOS
    )

    return (
        f"Falta escolher o tratamento do output indesejável: o {nome_modelo} "
        f"não trata output indesejável, e {lista} está marcada como "
        f"indesejável.\n"
        f"A {que_tratam} é a formulação adequada para esse dado, porque o trata "
        f"na própria conta. Para seguir com o {nome_modelo}, escolha um dos "
        f"dois tratamentos ('input', a coluna vai para o lado dos inputs; ou "
        f"'inverso', a coluna vira 1/b e entra como output desejável). Na tela, "
        f"a escolha fica no campo Output indesejável. Nenhum é escolhido por "
        f"padrão, porque os dois têm problema documentado."
    )


def conferir_modelo_diante_da_translacao(dados, config):
    """
    Regra 1: modelo que só existe em CRS não roda com variável transladada.

    Instrução da Profa. Lidia em 21/09/2026, e é a resposta à pergunta que
    estava aberta desde 16/09. A translação exige retornos variáveis de escala
    (VRS), porque se apoia na restrição de convexidade. O CCR existe apenas
    com retornos constantes (CRS). Uma tabela com valor negativo e um pedido
    de CCR são, portanto, duas coisas que não cabem juntas, e a saída é
    recusar na entrada, dizendo por que e para qual modelo ir.

    Sem esta conferência, o que aconteceria é pior que um erro: o passo 3 do
    `calcular` trocaria CRS por VRS sozinho, montaria um CCR em VRS, que o
    próprio contrato recusa, e o cálculo pararia no meio com uma mensagem
    sobre tipo de retorno, que não é o assunto.

    A regra é lida de REGRAS_DO_MODELO, e não escrita com o nome "ccr": o que
    a torna verdadeira é o modelo não admitir VRS, e não a sigla dele.

    Não devolve nada. Levanta ValueError quando a combinação é impossível.
    """
    transladadas = getattr(dados, "variaveis_transladadas", {}) or {}
    motivo = motivo_do_bloqueio_por_negativos(config.modelo, list(transladadas))
    if motivo is not None:
        raise ValueError(motivo)


# ===========================================================================
# A TERCEIRA REGRA DA TRANSLAÇÃO, DECIDIDA EM 27/10/2026
# ===========================================================================
# No modelo radial, a orientação não pode ser o lado da variável transladada.
# Profa. Lidia, pelo WhatsApp: "translação no BCC não pode orientar a essa
# variável". É a invariância à translação do BCC (Tschaffon e Angulo-Meza,
# 2014, p. 1032): o orientado a inputs não muda quando os outputs são
# transladados, e o orientado a outputs não muda quando os inputs são. No lado
# da orientação, o índice multiplica a variável, e multiplicar um valor
# deslocado dá um número que depende da constante escolhida.
#
# É a mesma ideia da regra 2 da DDF, em que a variável transladada não recebe
# melhoria. Na DDF a direção é escolhida por variável, e a transladada sai
# dela; no radial a direção é um lado inteiro, e o lado inteiro fica proibido.


def lados_transladados(variaveis_negativas, inputs, outputs_bons,
                       outputs_indesejaveis, tratamento=None):
    """
    Em que lado da PL cada variável transladada entra.

    Devolve {"inputs": [...], "outputs": [...]}.

    O lado do output indesejável depende do tratamento. Com "input", a coluna
    vai para o lado dos inputs, e é ali que ela pesa. Com "inverso", uma coluna
    negativa já é recusada antes (`conferir_inverso_possivel`), e sem
    tratamento escolhido o que falta é a escolha, que a tela cobra como
    pendência; nos dois casos ela não entra aqui. Na DDF o indesejável não
    tem tratamento, e quem usa esta função é só o radial.

    Recebe nomes de coluna, e não o pacote classificado, porque a tela precisa
    da resposta antes de calcular, a partir da planilha e da classificação.
    """
    lados = {"inputs": [], "outputs": []}
    for nome in variaveis_negativas:
        if nome in inputs:
            lados["inputs"].append(nome)
        elif nome in outputs_bons:
            lados["outputs"].append(nome)
        elif nome in outputs_indesejaveis and tratamento == "input":
            lados["inputs"].append(nome)
    return lados


def motivo_da_orientacao_diante_da_translacao(modelo, orientacao, lados):
    """
    Por que esta orientação não pode ser usada com estas variáveis transladadas.

    Devolve o texto pronto, ou None quando não há impedimento. Separada da
    conferência pelo mesmo motivo de `motivo_do_bloqueio_por_negativos`: a
    tela mostra a mesma frase como pendência, antes de calcular.

    A regra vale para o modelo que se orienta por um lado inteiro, que é o
    radial. A DDF tem a regra 2, em `direcao_efetiva`.
    """
    if REGRAS_DO_MODELO[modelo]["orienta_variaveis"]:
        return None
    no_lado = lados.get(orientacao) or []
    if not no_lado:
        return None

    nome_modelo = NOME_DO_MODELO[modelo]
    lista = ", ".join(f"'{c}'" for c in no_lado)
    lado = "inputs" if orientacao == "inputs" else "outputs"
    outro = "outputs" if orientacao == "inputs" else "inputs"
    porque = (
        f"O {nome_modelo} não pode ser orientado a {lado} com esta tabela.\n"
        f"Por que: {lista} tem valor negativo, foi transladada e entra do lado "
        f"dos {lado}. Na translação soma-se uma constante à variável inteira, "
        f"e no lado da orientação o índice multiplica a variável: o resultado "
        f"passaria a depender da constante escolhida. Com a translação, o "
        f"{nome_modelo} não se orienta ao lado da variável transladada.\n"
    )

    if lados.get(outro):
        outras = ", ".join(f"'{c}'" for c in lados[outro])
        return porque + (
            f"O que fazer: a orientação a {outro} também não serve, porque "
            f"{outras} foi transladada do outro lado. Use a DDF, escolhendo "
            f"na direção as variáveis que não foram transladadas; ou marque "
            f"como ignorada uma das colunas negativas."
        )
    return porque + (
        f"O que fazer: escolha a {NOME_DA_ORIENTACAO[outro]}."
    )


def conferir_orientacao_diante_da_translacao(dados, config):
    """
    Regra 3: o radial não se orienta ao lado da variável transladada.

    Chamada no passo 3 do `calcular`, junto com as outras recusas da entrada.
    Não devolve nada. Levanta ValueError quando a orientação é impossível.
    """
    transladadas = getattr(dados, "variaveis_transladadas", {}) or {}
    if not transladadas:
        return
    lados = lados_transladados(
        list(transladadas),
        inputs=list(dados.inputs.columns),
        outputs_bons=list(dados.outputs_bons.columns),
        outputs_indesejaveis=list(dados.outputs_indesejaveis.columns),
        tratamento=config.tratamento_indesejavel,
    )
    motivo = motivo_da_orientacao_diante_da_translacao(
        config.modelo, config.orientacao, lados
    )
    if motivo is not None:
        raise ValueError(motivo)


def colunas_que_impedem_o_inverso(tabela, colunas):
    """
    Quais das colunas citadas têm pelo menos um valor zero ou negativo.

    São as que não admitem o tratamento "inverso", que troca b por 1/b: o
    inverso de zero não existe, e o de um número negativo inverte o sentido
    da variável. Decisão de Julia em 09/10/2026, na T5 da quinzena 5: a
    ferramenta recusa e explica, em vez de trocar o zero por um número
    pequeno, porque aí o resultado dependeria do número escolhido (Scheel,
    2001). É a exceção aberta em 21/08/2026 na regra de que zeros são
    aceitos.

    Recebe a tabela como está na planilha, antes da translação, porque a tela
    precisa da resposta antes de calcular. Colunas não numéricas são
    ignoradas, como em `colunas_com_negativos`.
    """
    problematicas = []
    for nome in colunas:
        if nome not in tabela.columns:
            continue
        numeros = pd.to_numeric(tabela[nome], errors="coerce")
        if numeros.notna().any() and numeros.min() <= 0:
            problematicas.append(nome)
    return problematicas


def motivo_do_bloqueio_do_inverso(modelo, colunas):
    """
    Por que o tratamento "inverso" não pode ser usado com estas colunas.

    Devolve o texto pronto, ou None quando não há coluna com problema.
    Separada pelo mesmo motivo de `motivo_do_bloqueio_por_negativos`: a tela
    vai precisar da mesma frase antes de calcular, na T6.
    """
    if not colunas:
        return None
    nome_modelo = NOME_DO_MODELO[modelo]
    lista = ", ".join(f"'{c}'" for c in colunas)
    return (
        f"O tratamento 'inverso' troca cada valor b por 1/b, e {lista} tem "
        f"valor zero ou negativo. O inverso de zero não existe, e o de um "
        f"número negativo inverte o sentido da variável.\n"
        f"Para seguir com o {nome_modelo}, use o tratamento 'input'. Ou use a "
        f"DDF, que trata o indesejável na própria formulação e aceita zero."
    )


def conferir_inverso_possivel(dados, config):
    """
    Regra do "inverso": a coluna indesejável precisa ser toda positiva.

    Chamada no passo 3 do `calcular`, como `conferir_modelo_diante_da_translacao`:
    a recusa acontece na entrada, e não no meio da PL.

    Olha os valores da planilha, e não os transladados: uma coluna negativa já
    chega aqui deslocada para o lado positivo, e é a translação guardada em
    `variaveis_transladadas` que devolve o valor original.

    Não devolve nada. Levanta ValueError quando o inverso é impossível.
    """
    if config.tratamento_indesejavel != "inverso":
        return
    transladadas = getattr(dados, "variaveis_transladadas", {}) or {}
    originais = dados.outputs_indesejaveis.copy()
    for nome in originais.columns:
        originais[nome] = originais[nome] - transladadas.get(nome, 0)
    colunas = colunas_que_impedem_o_inverso(originais, list(originais.columns))
    motivo = motivo_do_bloqueio_do_inverso(config.modelo, colunas)
    if motivo is not None:
        raise ValueError(motivo)


def direcao_efetiva(dados, variaveis_orientadas=None):
    """
    Regra 2: quais variáveis recebem melhoria, e a recusa de orientar
    variável transladada.

    Instrução da Profa. Lidia em 21/09/2026. Uma variável transladada entra no
    cálculo como referência e não recebe melhoria: a origem dela deixou de ser
    o zero da planilha, e o fator (1 ± beta), que é proporcional ao próprio
    valor da unidade, passaria a medir proporção de um número escolhido por
    nós, e não do dado.

    O que recebe:
        dados (DadosDDF):
            O pacote já classificado, de onde sai quem foi transladada.
        variaveis_orientadas (lista de textos ou None):
            A direção pedida. None quer dizer a direção clássica da DDF, a
            orientação C: todos os outputs, dos dois tipos, e nenhum input.

    O que devolve:
        A lista dos nomes que de fato recebem o fator (1 ± beta), na ordem dos
        papéis.

    As duas listas são tratadas de modos diferentes, de propósito:

        pedida à mão   variável transladada ali dentro é ERRO, porque foi uma
                       escolha, e corrigir por baixo do pano seria calcular
                       uma coisa diferente da que a pessoa pediu;
        padrão (None)  variável transladada sai em silêncio, que é o que o
                       motor sempre fez e o que o gabarito dos navios guarda.
                       O aviso da translação já diz que ela não recebe
                       melhoria.

    Erros:
        ValueError quando a direção pedida inclui variável transladada, e
        ValueError quando a direção fica vazia. Direção vazia não é detalhe:
        sem nenhuma variável recebendo (1 ± beta), o beta desaparece das
        restrições e a programação linear fica ilimitada, devolvendo um número
        sem sentido em vez de recusar.
    """
    transladadas = getattr(dados, "variaveis_transladadas", {}) or {}

    if variaveis_orientadas is None:
        padrao = (
            list(dados.outputs_bons.columns)
            + list(dados.outputs_indesejaveis.columns)
        )
        direcao = [nome for nome in padrao if nome not in transladadas]

        if not direcao:
            raise ValueError(
                "Não sobrou nenhuma variável para orientar.\n"
                "A direção padrão da DDF é a dos outputs, e todos os outputs "
                "deste problema foram transladados por terem valor negativo. "
                "Variável transladada não recebe melhoria, então não sobra "
                "direção em que medir a ineficiência.\n"
                "O que fazer: escolher à mão a orientação, incluindo alguma "
                "variável que não tenha sido transladada (um input, por "
                "exemplo); ou tirar do modelo a coluna negativa."
            )
        return direcao

    pedidas = list(variaveis_orientadas)

    if not pedidas:
        raise ValueError(
            "A orientação está vazia: é preciso orientar a pelo menos uma "
            "variável, senão não há direção em que medir a melhoria."
        )

    proibidas = [nome for nome in pedidas if nome in transladadas]
    if proibidas:
        lista = ", ".join(f"'{c}'" for c in proibidas)
        raise ValueError(
            f"Não é possível orientar a {lista}.\n"
            f"Por que: essa(s) variável(is) tinha(m) valor negativo e foi(ram) "
            f"transladada(s), isto é, deslocada(s) para o positivo por uma "
            f"constante somada à coluna inteira. Uma variável deslocada entra "
            f"no cálculo como referência e não recebe melhoria: o zero dela "
            f"passou a ser um ponto escolhido por nós, e a melhoria da DDF é "
            f"proporcional ao valor da própria unidade.\n"
            f"O que fazer: tirar {lista} da orientação e deixar na direção as "
            f"variáveis que não foram transladadas."
        )

    return pedidas
