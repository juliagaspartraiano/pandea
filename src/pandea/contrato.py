"""
contrato.py — o que o cálculo recebe e o que o cálculo devolve
==============================================================

Este arquivo faz parte da BIBLIOTECA (o núcleo de cálculo do sistema).
Lugar definitivo dele no projeto: src/pandea/contrato.py

Ele não calcula nada. Não monta programação linear, não lê planilha, não
desenha gráfico. Ele só define, num lugar só, o formato da conversa entre a
interface e o cálculo.

A REGRA, que está na seção 3 da proposta de IC:

    qualquer que seja o modelo, o cálculo RECEBE SEMPRE A MESMA COISA
    (a tabela de DMUs mais a configuração escolhida) e DEVOLVE SEMPRE A
    MESMA COISA (índice de eficiência, folgas, benchmarks e alvos).

É por causa dessa regra que acrescentar um modelo novo não obriga a mexer na
tela, e é ela que sustenta a afirmação de que cada modelo custa menos que o
anterior. Se cada modelo devolvesse um formato próprio, a tela precisaria
aprender três formatos, e o quarto modelo mexeria nela de novo.

Este arquivo é escrito ANTES de os modelos existirem, de propósito. Escrever
depois seria descobrir o formato comum olhando três formatos já prontos, que
é o mesmo que refazer a tela.

O que já está preenchido hoje:

    índice de eficiência      → sim, a DDF calcula (o beta)
    folgas      → sim, desde a quinzena 2
    benchmarks  → sim, desde a quinzena 2
    alvos       → sim, desde a quinzena 2

As quatro foram desenhadas antes de existir quem as preenchesse, e a DDF passou
a preencher todas. O BCC e o CCR entram sem que o formato mude: é justamente
esse o ponto.

Vocabulário (decisão da Profa. Lidia, 21/08/2026): o parâmetro que escolhe
entre CRS e VRS chama-se TIPO DE RETORNO. A palavra "fronteira" fica reservada
ao seu sentido geométrico, o lugar das unidades eficientes.
"""

from dataclasses import dataclass, field
from typing import List, Optional

import pandas as pd


# ===========================================================================
# Os valores que cada escolha aceita
# ===========================================================================
# Ficam aqui, e não espalhados pelo código, para que exista um lugar só onde
# se lê "quais são os modelos" ou "quais são as orientações". Quando o quarto
# modelo entrar, ele é acrescentado aqui.

MODELOS = ("ddf", "bcc", "ccr")

# Destes, quais o motor já sabe calcular hoje. A lista de cima é o projeto; a
# de baixo é o que está pronto. O BCC entrou em 25/09/2026 e o CCR em
# 09/10/2026, e desde então as duas listas têm os mesmos modelos.
#
# Fica aqui, e não na tela, para que a tela não precise saber de cor o que
# existe: ela pergunta. Quando um modelo fica pronto, muda uma linha só, num
# lugar só, e a tela passa a oferecê-lo sozinha.
MODELOS_IMPLEMENTADOS = ("ddf", "bcc", "ccr")

TIPOS_RETORNO = ("CRS", "VRS")

# Para que lado corre o índice de eficiência de cada modelo. É a decisão de
# 24/08/2026: o nome "índice de eficiência" é comum aos três, mas o número não
# significa a mesma coisa, e quem ordena uma tabela de índices de eficiência
# precisa saber qual ponta é a melhor.
#
# Na DDF o índice de eficiência é o beta e zero é eficiente, então menor é
# melhor. Nos radiais o índice de eficiência vai até 1 e é 1 que é eficiente,
# então maior é melhor.
INDICE_MENOR_E_MELHOR = {"ddf": True, "bcc": False, "ccr": False}

ORIENTACOES = ("inputs", "outputs", "simultanea")

# Tratamentos possíveis para output indesejável nos modelos radiais.
# Decisão da Profa. Lidia em 21/08/2026: são exatamente estes dois, nenhum
# marcado por padrão, cada um com o seu problema declarado ao lado na tela.
# A inversa aditiva (-b + w) NÃO entra: depende da restrição de convexidade,
# que o CCR não tem.
TRATAMENTOS_INDESEJAVEL = ("input", "inverso")

# Destes, quais os modelos radiais já sabem calcular. O mesmo par de listas de
# MODELOS e MODELOS_IMPLEMENTADOS: a de cima é o que o contrato aceita, a de
# baixo é o que está pronto. Os dois entraram em 09/10/2026, o "input" na T4
# da quinzena 5 e o "inverso" na T5. A lista fica, mesmo igual à de cima,
# para o caso de entrar um terceiro tratamento.
TRATAMENTOS_IMPLEMENTADOS = ("input", "inverso")


# Quantas variáveis o modelo exige, contando inputs e outputs dos dois tipos.
# Um input e um output desejável bastam para montar a programação linear, mas
# com duas variáveis a fronteira engole quase toda a amostra e o resultado
# deixa de comparar. Orientação da professora em 04/09/2026.
MINIMO_DE_VARIAVEIS = 3


# Nomes legíveis, para as mensagens e para o relatório. A tela não deve
# inventar os seus próprios: puxa daqui, e assim a palavra que aparece na
# tela é a mesma que aparece na exportação.
NOME_DO_MODELO = {
    "ddf": "DDF (função distância direcional)",
    "bcc": "BCC",
    "ccr": "CCR",
}

# O nome do número que cada modelo devolve na coluna "indice_eficiencia". Mora
# aqui, ao lado de NOME_DO_MODELO, pelo mesmo motivo: a palavra que a tela
# escreve ao lado do número tem de ser a mesma da exportação e do relatório. Na
# DDF o índice é o beta; nos radiais é a eficiência, de 0 a 1.
NOME_DO_INDICE = {
    "ddf": "Beta (β)",
    "bcc": "eficiência",
    "ccr": "eficiência",
}

NOME_DO_TIPO_RETORNO = {
    "CRS": "retornos constantes de escala (CRS)",
    "VRS": "retornos variáveis de escala (VRS)",
}

NOME_DA_ORIENTACAO = {
    "inputs": "orientação a inputs",
    "outputs": "orientação a outputs",
    "simultanea": "orientação simultânea",
}

NOME_DO_TRATAMENTO = {
    "input": "output indesejável tratado como input",
    "inverso": "output indesejável transformado em 1/b e tratado como desejável",
}


# ===========================================================================
# O que cada modelo admite
# ===========================================================================
# Esta tabela é teoria, não preferência de programação. O BCC só existe com
# retornos variáveis e o CCR só com constantes: são as definições dos dois
# modelos. Os modelos radiais escolhem uma orientação; a DDF melhora outputs
# desejáveis e indesejáveis ao mesmo tempo, e por isso a sua orientação é
# simultânea (a orientação C do trabalho de referência).
#
# Deixar isso escrito aqui, e não na tela, tem uma consequência prática: a
# regra vale igual para quem usa a tela e para quem chama a biblioteca de um
# notebook. A tela não precisa saber teoria de DEA para não oferecer uma
# combinação que não existe.

# A orientação da DDF é POR VARIÁVEL, e foi decidida em 21/09/2026. A pendência
# aberta em 04/09 se fechou nesta reunião: a Profa. Lidia disse que a DDF pode
# ser orientada a quantas variáveis o usuário quiser, em qualquer combinação
# (só um output, um input e um output, todos os outputs), com uma única
# restrição, que é a de 21/09 também: variável transladada não pode ser
# orientada.
#
# Por isso a DDF tem uma chave a mais, `orienta_variaveis`. Quem a tem não
# escolhe entre "inputs" e "outputs": escolhe o conjunto de variáveis que
# recebe melhoria, e esse conjunto viaja na ConfiguracaoDEA, no campo
# `variaveis_orientadas`. Os modelos radiais continuam escolhendo um lado.
#
# A orientação registrada para a DDF continua sendo "simultanea", que é o nome
# da formulação dela (aumenta o desejável e reduz o indesejável na mesma
# conta), e não a direção escolhida. Quem quer saber a direção lê
# `variaveis_orientadas`.
#
# O gabarito de 16/09 continua valendo sem ser regravado: a lista vazia (None)
# quer dizer a orientação C de sempre, todos os outputs e nenhum input.

REGRAS_DO_MODELO = {
    "ddf": {
        "tipos_retorno": ("CRS", "VRS"),
        "orientacoes": ("simultanea",),
        "orienta_variaveis": True,   # a direção é um conjunto de variáveis
        "trata_indesejavel": True,   # trata dentro da própria formulação
    },
    "bcc": {
        "tipos_retorno": ("VRS",),
        "orientacoes": ("inputs", "outputs"),
        "orienta_variaveis": False,
        "trata_indesejavel": False,
    },
    "ccr": {
        "tipos_retorno": ("CRS",),
        "orientacoes": ("inputs", "outputs"),
        "orienta_variaveis": False,
        "trata_indesejavel": False,
    },
}


# ===========================================================================
# LADO DE ENTRADA: o que o cálculo sempre recebe
# ===========================================================================

@dataclass
class ConfiguracaoDEA:
    """
    Tudo o que define um cálculo, menos a tabela de dados.

    Junto com a tabela, isto é o problema inteiro. Duas pessoas com a mesma
    tabela e a mesma configuração obtêm o mesmo resultado, e é isso que
    permite guardar uma configuração e repetir a rodada meses depois.

    Gavetas:
        coluna_id (texto):
            Nome da coluna que identifica cada DMU. Ex.: "DMU".
        inputs (lista de textos):
            Colunas de inputs, o que a unidade consome.
        outputs_bons (lista de textos):
            Colunas de outputs desejáveis, o que se quer aumentar.
        outputs_indesejaveis (lista de textos):
            Colunas de outputs indesejáveis, o que se quer reduzir.
            Lista vazia quando não houver.
        modelo (texto):
            "ddf", "bcc" ou "ccr".
        tipo_retorno (texto):
            "CRS" ou "VRS". Ver o vocabulário no topo deste arquivo.
        orientacao (texto):
            "inputs", "outputs" ou "simultanea".
        tratamento_indesejavel (texto ou None):
            Só se aplica a modelo radial (BCC ou CCR) que tenha output
            indesejável. "input" ou "inverso". None quando não se aplica.
        variaveis_orientadas (lista de textos ou None):
            A DIREÇÃO da DDF: quais variáveis recebem melhoria, isto é, quais
            entram no vetor direcional com o fator (1 ± beta). Pode ser
            qualquer combinação de inputs e de outputs dos dois tipos, e não
            precisa ser um lado inteiro: um output e um input é uma escolha
            válida. É a instrução da Profa. Lidia de 21/09/2026.

            None quer dizer a direção clássica da DDF, a orientação C: todos
            os outputs, desejáveis e indesejáveis, e nenhum input. É o que o
            gabarito dos 23 navios guarda, e por isso o padrão é este.

            Só se aplica a modelo que orienta por variável, hoje a DDF. Para
            os radiais, a direção é o campo `orientacao`, e este fica None.

            Variável transladada não pode entrar aqui. A conferência dessa
            regra não é deste arquivo, porque ela depende dos dados e a
            configuração não os conhece: mora em `utils.conferir_orientacao`.

    Repare no que NÃO está aqui: as colunas ignoradas. Uma planilha real tem
    colunas que não são variável nenhuma (na base de navios, "Navio" e "Ano"),
    e elas simplesmente não são citadas. O que não foi citado está fora do
    cálculo, e não é preciso listar duas vezes a mesma informação.

    Exemplo:
        config = ConfiguracaoDEA(
            coluna_id="DMU",
            inputs=["Custos operacionais ($)", "Tempo de parada (dias)"],
            outputs_bons=["Quantidade de barris produzidos"],
            outputs_indesejaveis=["Quantidade de gás queimado (mmscf)"],
            modelo="ddf",
            tipo_retorno="VRS",
            orientacao="simultanea",
        )
    """

    coluna_id: str
    inputs: List[str]
    outputs_bons: List[str]
    outputs_indesejaveis: List[str] = field(default_factory=list)
    modelo: str = "ddf"
    tipo_retorno: str = "VRS"
    orientacao: str = "simultanea"
    tratamento_indesejavel: Optional[str] = None
    variaveis_orientadas: Optional[List[str]] = None

    # -- Conferência automática ---------------------------------------------
    # O método __post_init__ é chamado pelo Python logo depois que o pacote é
    # criado. Aqui ele serve de porteiro: uma configuração impossível não
    # chega a existir, em vez de existir e quebrar lá adiante, dentro do
    # cálculo, com uma mensagem que ninguém entende.
    def __post_init__(self):
        self._conferir_escolhas_conhecidas()
        self._conferir_colunas()
        self._conferir_coerencia_com_o_modelo()
        self._conferir_tratamento_do_indesejavel()
        self._conferir_variaveis_orientadas()

    def _conferir_escolhas_conhecidas(self):
        """As três escolhas são valores que o sistema conhece?"""
        if self.modelo not in MODELOS:
            raise ValueError(
                f"Não conheço o modelo '{self.modelo}'.\n"
                f"Os modelos disponíveis são: {', '.join(MODELOS)}."
            )
        if self.tipo_retorno not in TIPOS_RETORNO:
            raise ValueError(
                f"Não conheço o tipo de retorno '{self.tipo_retorno}'.\n"
                f"Os valores aceitos são: {', '.join(TIPOS_RETORNO)}."
            )
        if self.orientacao not in ORIENTACOES:
            raise ValueError(
                f"Não conheço a orientação '{self.orientacao}'.\n"
                f"Os valores aceitos são: {', '.join(ORIENTACOES)}."
            )

    def _conferir_colunas(self):
        """
        Existe problema de DEA para montar?

        Sem input ou sem output desejável não há programação linear a montar,
        e a mensagem diz qual peça está faltando em vez de falar em "erro de
        configuração". Nomes repetidos em papéis diferentes também são
        recusados aqui: uma coluna é uma coisa só.

        São exigidas três variáveis, no mínimo. Um input e um output bastam
        para montar a programação linear, mas com duas variáveis a fronteira
        engole quase toda a amostra e a comparação deixa de distinguir. É a
        orientação da professora em 04/09/2026.

        Não conferimos se as colunas existem na tabela, porque a configuração
        não conhece a tabela. Essa conferência é de classificar_variaveis, em
        utils.py, que tem as duas coisas na mão.
        """
        if not self.inputs:
            raise ValueError(
                "Falta indicar pelo menos um input.\n"
                "Sem input não há o que economizar, e não existe problema de "
                "DEA a montar."
            )
        if not self.outputs_bons:
            raise ValueError(
                "Falta indicar pelo menos um output desejável.\n"
                "Sem output desejável não há o que aumentar, e não existe "
                "problema de DEA a montar."
            )

        n_variaveis = (
            len(self.inputs)
            + len(self.outputs_bons)
            + len(self.outputs_indesejaveis)
        )
        if n_variaveis < MINIMO_DE_VARIAVEIS:
            raise ValueError(
                f"O modelo precisa de pelo menos {MINIMO_DE_VARIAVEIS} "
                f"variáveis, e há {n_variaveis}.\n"
                f"Com duas variáveis quase toda unidade sai eficiente, e a "
                f"comparação deixa de distinguir. Marque mais uma coluna como "
                f"input, output desejável ou output indesejável."
            )

        todas = (
            [self.coluna_id]
            + list(self.inputs)
            + list(self.outputs_bons)
            + list(self.outputs_indesejaveis)
        )
        vistas, repetidas = set(), set()
        for nome in todas:
            if nome in vistas:
                repetidas.add(nome)
            vistas.add(nome)
        if repetidas:
            raise ValueError(
                f"Estas colunas foram usadas em mais de um papel ao mesmo "
                f"tempo: {sorted(repetidas)}.\n"
                f"Cada coluna tem um papel só: identificador da DMU, input, "
                f"output desejável ou output indesejável."
            )

    def _conferir_coerencia_com_o_modelo(self):
        """
        O modelo escolhido admite este tipo de retorno e esta orientação?

        É onde a teoria vira porteiro. Pedir um BCC com retornos constantes
        não é uma opção incomum: é um pedido que não descreve modelo nenhum.
        """
        regras = REGRAS_DO_MODELO[self.modelo]
        nome_modelo = NOME_DO_MODELO[self.modelo]

        if self.tipo_retorno not in regras["tipos_retorno"]:
            aceitos = ", ".join(regras["tipos_retorno"])
            raise ValueError(
                f"O modelo {nome_modelo} não existe com tipo de retorno "
                f"'{self.tipo_retorno}'.\n"
                f"Para este modelo, o tipo de retorno é: {aceitos}."
            )

        if self.orientacao not in regras["orientacoes"]:
            aceitas = ", ".join(regras["orientacoes"])
            raise ValueError(
                f"O modelo {nome_modelo} não admite a orientação "
                f"'{self.orientacao}'.\n"
                f"Para este modelo, a orientação é: {aceitas}."
            )

    def _conferir_tratamento_do_indesejavel(self):
        """
        A regra decidida com a Profa. Lidia em 21/08/2026.

        A DDF trata o output indesejável dentro da própria formulação, então
        para ela não existe tratamento a escolher. Os modelos radiais não
        tratam: se houver coluna indesejável, é preciso dizer o que fazer com
        ela, e o sistema NÃO escolhe sozinho. Nenhuma das duas alternativas é
        padrão, porque as duas têm problema documentado, e escolher por
        omissão esconderia do usuário uma decisão que é dele.

        A tela, antes de chegar aqui, avisa que a DDF é a formulação adequada
        para aquele dado e oferece a troca. Este porteiro é a última linha: ele
        garante que nenhum resultado saia sem que a escolha tenha sido feita,
        inclusive quando a biblioteca é chamada de um notebook, sem tela
        nenhuma no caminho.
        """
        tem_indesejavel = len(self.outputs_indesejaveis) > 0
        modelo_trata_sozinho = REGRAS_DO_MODELO[self.modelo]["trata_indesejavel"]
        nome_modelo = NOME_DO_MODELO[self.modelo]

        # Valor desconhecido.
        if self.tratamento_indesejavel is not None:
            if self.tratamento_indesejavel not in TRATAMENTOS_INDESEJAVEL:
                raise ValueError(
                    f"Não conheço o tratamento '{self.tratamento_indesejavel}' "
                    f"para output indesejável.\n"
                    f"Os tratamentos disponíveis são: "
                    f"{', '.join(TRATAMENTOS_INDESEJAVEL)}."
                )

        # Modelo que trata sozinho não aceita tratamento externo.
        if modelo_trata_sozinho and self.tratamento_indesejavel is not None:
            raise ValueError(
                f"O modelo {nome_modelo} trata o output indesejável dentro da "
                f"própria formulação, então não se escolhe tratamento para ele.\n"
                f"Deixe 'tratamento_indesejavel' como None."
            )

        # Tratamento pedido sem haver output indesejável.
        if not tem_indesejavel and self.tratamento_indesejavel is not None:
            raise ValueError(
                "Você escolheu um tratamento para output indesejável, mas não "
                "indicou nenhuma coluna como output indesejável.\n"
                "Ou marque a coluna, ou deixe 'tratamento_indesejavel' como None."
            )

        # O caso central: radial com indesejável e sem escolha feita.
        if tem_indesejavel and not modelo_trata_sozinho:
            if self.tratamento_indesejavel is None:
                colunas = ", ".join(f"'{c}'" for c in self.outputs_indesejaveis)
                raise ValueError(
                    f"O modelo {nome_modelo} não trata output indesejável, e "
                    f"você marcou {colunas} como indesejável.\n"
                    f"A DDF é a formulação adequada para esse dado. Se ainda "
                    f"assim quiser seguir com {nome_modelo}, é preciso escolher "
                    f"o que fazer com essa coluna:\n"
                    f"  - 'input': a coluna passa para o lado dos inputs e é "
                    f"minimizada junto com eles;\n"
                    f"  - 'inverso': a coluna vira 1/b e é tratada como output "
                    f"desejável.\n"
                    f"As duas têm problema documentado, e por isso nenhuma é "
                    f"escolhida por padrão."
                )

    def _conferir_variaveis_orientadas(self):
        """
        A direção escolhida existe, e é deste modelo?

        A regra da Profa. Lidia, de 21/09/2026: na DDF a pessoa orienta a
        quantas variáveis quiser, em qualquer combinação. O que este porteiro
        confere é só que as variáveis citadas são variáveis deste problema, e
        que quem as citou é um modelo que orienta por variável.

        O que ele NÃO confere é a segunda metade da regra, a de que variável
        transladada não pode ser orientada. Essa depende de olhar os dados, e
        a configuração não os conhece: mora em `utils.conferir_orientacao`,
        que tem a tabela e a configuração na mão ao mesmo tempo.
        """
        orienta_por_variavel = REGRAS_DO_MODELO[self.modelo]["orienta_variaveis"]
        nome_modelo = NOME_DO_MODELO[self.modelo]

        # Modelo radial não tem direção por variável: a dele é o lado inteiro.
        if not orienta_por_variavel:
            if self.variaveis_orientadas is not None:
                raise ValueError(
                    f"O modelo {nome_modelo} não se orienta a variáveis "
                    f"escolhidas uma a uma: ele se orienta a um lado inteiro, "
                    f"a inputs ou a outputs.\n"
                    f"Deixe 'variaveis_orientadas' como None e use o campo "
                    f"'orientacao'."
                )
            return

        # A DDF sem lista pedida usa a direção clássica, a orientação C.
        if self.variaveis_orientadas is None:
            return

        pedidas = list(self.variaveis_orientadas)

        if not pedidas:
            raise ValueError(
                "A lista de variáveis orientadas está vazia.\n"
                "É preciso orientar a pelo menos uma variável, senão não há "
                "direção em que medir a melhoria. Deixe 'variaveis_orientadas' "
                "como None para usar a direção clássica da DDF (todos os "
                "outputs), ou escolha as variáveis que quer orientar."
            )

        vistas, repetidas = set(), set()
        for nome in pedidas:
            if nome in vistas:
                repetidas.add(nome)
            vistas.add(nome)
        if repetidas:
            raise ValueError(
                f"Estas variáveis foram citadas mais de uma vez na "
                f"orientação: {sorted(repetidas)}.\n"
                f"Cada variável entra na direção uma vez só."
            )

        conhecidas = self.variaveis()
        desconhecidas = [nome for nome in pedidas if nome not in conhecidas]
        if desconhecidas:
            raise ValueError(
                f"Estas variáveis foram pedidas na orientação mas não são "
                f"variáveis deste problema: {desconhecidas}.\n"
                f"As variáveis disponíveis são: {conhecidas}.\n"
                f"A coluna identificadora e as colunas ignoradas não entram "
                f"na conta, então também não podem ser orientadas."
            )

    # -- Consultas ----------------------------------------------------------

    def variaveis(self):
        """
        Todas as variáveis do modelo, na ordem dos papéis: inputs, outputs
        desejáveis e outputs indesejáveis.

        Sem a coluna identificadora, que não é variável: ela nomeia a unidade,
        não mede nada dela. É por isso que esta consulta existe ao lado de
        `colunas_usadas`, que inclui o identificador.
        """
        return (
            list(self.inputs)
            + list(self.outputs_bons)
            + list(self.outputs_indesejaveis)
        )

    def orientadas_efetivas(self):
        """
        As variáveis que recebem melhoria neste cálculo, já resolvido o padrão.

        Devolve lista vazia para os modelos radiais, que não se orientam por
        variável. Para a DDF sem lista pedida, devolve a direção clássica:
        todos os outputs, desejáveis e indesejáveis.

        É o PEDIDO, e não necessariamente o que a programação linear vai
        montar: se houver variável transladada dentro da direção clássica, o
        cálculo a deixa de fora, porque transladada não recebe melhoria. Na
        direção pedida à mão isso não acontece, porque transladada ali é erro,
        e não ajuste silencioso.
        """
        if not REGRAS_DO_MODELO[self.modelo]["orienta_variaveis"]:
            return []
        if self.variaveis_orientadas is None:
            return list(self.outputs_bons) + list(self.outputs_indesejaveis)
        return list(self.variaveis_orientadas)

    def descricao_da_orientacao(self):
        """
        A orientação em palavras, para a tela, a exportação e o relatório.

        Existe porque a orientação de um modelo radial e a de um modelo
        direcional não se dizem do mesmo jeito. O radial tem um lado, e o
        NOME_DA_ORIENTACAO basta. A DDF tem um conjunto de variáveis, e dizer
        "orientação simultânea" quando a pessoa escolheu um input só seria
        escrever ao lado do número uma coisa que o número não fez.
        """
        if not REGRAS_DO_MODELO[self.modelo]["orienta_variaveis"]:
            return NOME_DA_ORIENTACAO[self.orientacao]

        orientadas = ", ".join(self.orientadas_efetivas())
        if self.variaveis_orientadas is None:
            return f"orientada a todos os outputs ({orientadas})"
        return f"orientada a {orientadas}"

    def colunas_usadas(self):
        """
        Todas as colunas que participam do cálculo, incluindo a identificadora.

        Serve para a tela responder "o que está sendo usado" e para separar,
        por diferença com as colunas da planilha, o que ficou de fora.
        """
        return (
            [self.coluna_id]
            + list(self.inputs)
            + list(self.outputs_bons)
            + list(self.outputs_indesejaveis)
        )

    def descricao(self):
        """
        A frase que acompanha o resultado, em português.

        Existe por causa da decisão de 21/08/2026: o tratamento escolhido para
        o output indesejável viaja com o resultado, aparecendo na tela, na
        exportação e no relatório. Ter a frase montada aqui, e não em cada um
        desses três lugares, é o que garante que os três digam a mesma coisa.

        Exemplo do que devolve:
            "CCR, retornos constantes de escala (CRS), orientação a inputs,
             output indesejável tratado como input"
        """
        partes = [
            NOME_DO_MODELO[self.modelo],
            NOME_DO_TIPO_RETORNO[self.tipo_retorno],
            self.descricao_da_orientacao(),
        ]
        if self.tratamento_indesejavel is not None:
            partes.append(NOME_DO_TRATAMENTO[self.tratamento_indesejavel])
        return ", ".join(partes)


# ===========================================================================
# LADO DE SAÍDA: o que o cálculo sempre devolve
# ===========================================================================

@dataclass
class ResultadoDEA:
    """
    O resultado de uma rodada, no formato comum aos três modelos.

    Gavetas:
        índices de eficiência (tabela):
            Uma linha por DMU. Colunas:
              - a coluna identificadora, com o nome que ela tem na planilha;
              - "índice de eficiência": o valor que o modelo calculou;
              - "eficiente": verdadeiro ou falso;
              - "situacao": "eficiente", "fracamente eficiente",
                "ineficiente" ou o aviso de que o solver não achou solução
                ótima para aquela DMU.
        folgas (tabela ou None):
            Uma linha por DMU, uma coluna por variável. Quanto sobra ou falta
            em cada variável depois do movimento até a fronteira.
        benchmarks (tabela ou None):
            Quem serve de referência para quem. Uma linha por par
            (DMU avaliada, DMU de referência), com o lambda daquela referência.
        alvos (tabela ou None):
            Uma linha por DMU, uma coluna por variável. O valor que cada
            variável teria se a unidade estivesse na fronteira.
        configuracao (ConfiguracaoDEA):
            A configuração que produziu este resultado. Não é enfeite: é o que
            permite ao resultado dizer sozinho como foi obtido, sem depender
            de quem o gerou ainda estar por perto.

            É a configuração USADA, que nem sempre é a pedida. Quando alguma
            variável precisa ser transladada por ter valores negativos, o
            cálculo exige VRS, e um pedido de CRS vira VRS pelo caminho. O que
            fica guardado aqui é o que de fato produziu o número, e a troca
            aparece nos avisos.
        avisos (lista de textos):
            O que vale ser mostrado junto do resultado sem impedir a leitura
            dele: variável transladada, poucas unidades para tantas variáveis,
            tipo de retorno trocado.

            Existe pelo mesmo motivo da gaveta de avisos do DadosDDF. A
            biblioteca escreve esses recados no terminal, e uma tela de
            navegador não vê o que foi impresso lá. Guardados aqui, viajam com
            o resultado e chegam a qualquer interface.

    Sobre a gaveta "indices", uma armadilha que vale conhecer.

    O nome é comum aos três modelos, mas o número NÃO significa a mesma coisa
    nos três. Na DDF o índice de eficiência é o beta, e zero quer dizer
    eficiente: quanto maior, pior. Nos modelos radiais o índice de eficiência
    vai até 1, e é 1 que quer dizer eficiente: quanto menor, pior. As duas
    escalas correm em sentidos opostos.

    Por isso existe a coluna "eficiente", que vale para os três do mesmo jeito.
    Quem só precisa saber quem está na fronteira lê essa coluna e não erra.
    Quem mostra o número na tela mostra junto de que modelo ele veio, e o
    método `como_ler_o_indice` devolve essa explicação pronta.

    E uma segunda armadilha, na coluna "eficiente": ela olha só para o
    índice. Uma unidade pode estar na fronteira e ainda ter folga em alguma
    variável
    específica, o que em DEA se chama eficiência fraca. Ela conta como
    eficiente na coluna, e o método `fracamente_eficientes` separa essas
    unidades cruzando a coluna com a gaveta das folgas. A tela e o resumo
    mostram as duas contagens separadas desde 05/10/2026, e a coluna
    "situacao" as chama de "fracamente eficiente".

    As quatro gavetas foram desenhadas antes de existir quem as preenchesse, e
    a DDF passou a preencher todas na quinzena 2. O BCC e o CCR entram nas
    quinzenas seguintes sem que este formato mude: é esse o ponto do contrato.
    """

    indices: pd.DataFrame
    configuracao: ConfiguracaoDEA
    folgas: Optional[pd.DataFrame] = None
    benchmarks: Optional[pd.DataFrame] = None
    alvos: Optional[pd.DataFrame] = None
    avisos: List[str] = field(default_factory=list)
    # Na DDF, a conta que levou o beta à eficiência entre 0 e 1, escrita com o
    # β, como "(1−β)/(1+β)". Nos radiais é None, porque o índice já é a
    # eficiência. Pedido da Profa. Lidia em 09/11/2026.
    formula_da_eficiencia: Optional[str] = None

    def nome_da_eficiencia(self):
        """
        O cabeçalho da coluna de eficiência entre 0 e 1, com a conta ao lado
        quando ela existe: "eficiência = (1−β)/(1+β)". A tela, o Excel e o
        relatório usam este mesmo.
        """
        if self.formula_da_eficiencia:
            return f"eficiência = {self.formula_da_eficiencia}"
        return "eficiência"

    def como_ler_o_indice(self):
        """
        Explica, em uma frase, o que o número da coluna "indice_eficiencia"
        quer dizer neste resultado. Serve à tela e ao relatório.
        """
        if INDICE_MENOR_E_MELHOR[self.configuracao.modelo]:
            texto = (
                "O índice de eficiência é o Beta (β): 0 significa eficiente, e "
                "quanto maior o valor, mais longe da fronteira está a unidade."
            )
            if self.formula_da_eficiencia:
                texto += (
                    f" A eficiência entre 0 e 1 é {self.formula_da_eficiencia}, "
                    "e 1 significa eficiente."
                )
            return texto
        return (
            "O índice de eficiência vai de 0 a 1: 1 significa eficiente, e "
            "quanto menor o valor, mais longe da fronteira está a unidade."
        )

    def indices_ordenados(self):
        """
        Os índices de eficiência, da unidade mais eficiente para a menos.

        Existe aqui, e não em quem desenha a tabela, porque a ponta boa da
        escala muda com o modelo: na DDF é o menor beta, nos radiais é o maior
        índice de eficiência. Uma tela que ordenasse por conta própria
        acertaria hoje e passaria a errar calada quando o BCC chegasse.

        As unidades que o solver não resolveu vão para o fim, porque elas não
        têm índice de eficiência para comparar com ninguém.
        """
        crescente = INDICE_MENOR_E_MELHOR[self.configuracao.modelo]
        return self.indices.sort_values(
            "indice_eficiencia", ascending=crescente, na_position="last"
        )

    def quantas_eficientes(self):
        """Quantas DMUs ficaram na fronteira."""
        return int(self.indices["eficiente"].sum())

    def fracamente_eficientes(self):
        """
        As unidades com índice de eficiência no máximo, mas com folga em
        alguma variável. Devolve os identificadores, na ordem da tabela.

        A folga que é só imprecisão do solver já chega zerada da biblioteca,
        então qualquer valor diferente de zero aqui é folga de verdade. Sem
        gaveta de folgas não há como separar, e a lista sai vazia.
        """
        if self.folgas is None:
            return []
        coluna = self.configuracao.coluna_id
        folgas = self.folgas.set_index(coluna)
        com_folga = (folgas.fillna(0).abs() > 0).any(axis=1)
        eficientes = self.indices.set_index(coluna)["eficiente"]
        fracas = eficientes & com_folga.reindex(eficientes.index, fill_value=False)
        return list(fracas[fracas].index)

    def resumo(self):
        """
        Um pequeno dicionário com o que a tela e o relatório mostram no alto:
        quantas unidades, quantas eficientes, e como o cálculo foi feito.
        """
        total = len(self.indices)
        eficientes = self.quantas_eficientes()
        fracas = self.fracamente_eficientes()
        return {
            "dmus": total,
            "eficientes": eficientes,
            "fortemente_eficientes": eficientes - len(fracas),
            "fracamente_eficientes": len(fracas),
            "quais_fracamente_eficientes": fracas,
            "ineficientes": total - eficientes,
            "configuracao": self.configuracao.descricao(),
            "leitura_do_indice": self.como_ler_o_indice(),
        }
