"""
explicacao.py — o resultado explicado para quem não conhece DEA
===============================================================

Este arquivo faz parte da BIBLIOTECA (o núcleo de cálculo do sistema).
Lugar definitivo dele no projeto: src/pandea/explicacao.py

Responsabilidade: escrever, em frases, o que um resultado quer dizer, para um
leitor que não sabe o que é DEA: um cliente, um gestor, outro setor. Não
calcula nada e não desenha nada. Recebe o `ResultadoDEA` e a planilha, e
devolve textos. O relatório em PDF (`relatorio.py`) usa estes textos na
versão "para quem não conhece DEA", decidida por Julia em 22/10/2026.

Mora separado do relatório porque as frases são a parte delicada: a mesma
distância se diz de um jeito na DDF, de outro no radial orientado a outputs e
de outro no orientado a inputs. Errar aqui é explicar errado justamente para
quem não tem como perceber o erro. Separadas, cada frase tem teste próprio, e
a tela pode usá-las um dia sem passar pelo PDF.

**De onde vêm os números das frases.** Do alvo que o motor já calculou, e não
de uma conta feita aqui. "Passar de 3.000 para 4.400 barris" é a coluna da
planilha contra a coluna do alvo; o índice só dá a frase de abertura. Assim a
explicação não pode discordar do que está nas tabelas do anexo.
"""

import pandas as pd

from pandea.contrato import REGRAS_DO_MODELO


# Abaixo desta mudança relativa, a variável não entra na lista do que mudar:
# 0,5% é ruído para quem lê, e encheria a frase de "de 12,75 para 12,76".
MUDANCA_MINIMA = 0.005

# Quantas unidades de referência a frase cita, das de maior peso.
REFERENCIAS_CITADAS = 3


# ===========================================================================
# Pequenas peças
# ===========================================================================

def _num(valor, casas=2):
    """Um número no jeito brasileiro, sem casas desnecessárias."""
    valor = float(valor)
    if abs(valor - round(valor)) < 1e-9 and abs(valor) >= 1:
        escrito = f"{valor:,.0f}"
    else:
        escrito = f"{valor:,.{casas}f}"
    return escrito.replace(",", "_").replace(".", ",").replace("_", ".")


def _pct(fracao):
    """Uma fração como porcentagem: 0,4536 vira "45%", 0,0055 vira "0,6%"."""
    valor = float(fracao) * 100
    if valor < 1:
        return f"{valor:.1f}%".replace(".", ",")
    return f"{valor:.0f}%"


def _lista(nomes):
    """ "a", "a e b", "a, b e c"."""
    nomes = [str(n) for n in nomes]
    if len(nomes) <= 1:
        return "".join(nomes)
    return ", ".join(nomes[:-1]) + " e " + nomes[-1]


def _plural(n, singular, plural):
    return singular if n == 1 else plural


# ===========================================================================
# O que os dados são
# ===========================================================================

def sobre_os_dados(resultado, nome_da_planilha=None):
    """
    Uma frase com o que a ferramenta sabe dos dados: quantas unidades, de onde,
    e o papel de cada coluna. O que os dados SÃO (empresa, período, origem) a
    ferramenta não sabe, e vem do campo "Sobre os dados" que a pessoa escreve.
    """
    config = resultado.configuracao
    n = len(resultado.indices)
    partes = [f"{n} {_plural(n, 'unidade', 'unidades')} avaliadas"
              f" (coluna '{config.coluna_id}')"]
    if nome_da_planilha:
        partes[0] += f", da planilha {nome_da_planilha}"
    texto = partes[0] + ". "
    texto += f"Recursos consumidos (inputs): {_lista(config.inputs)}. "
    texto += f"Resultados desejáveis (outputs): {_lista(config.outputs_bons)}."
    if config.outputs_indesejaveis:
        texto += (f" Resultados indesejáveis, que se quer reduzir: "
                  f"{_lista(config.outputs_indesejaveis)}.")
    return texto


# ===========================================================================
# O que a análise faz
# ===========================================================================

def o_que_a_analise_faz(resultado):
    """
    Dois parágrafos: o que a DEA faz, e como ler o número deste modelo.

    O segundo muda com o modelo e a orientação, porque o número muda de
    sentido: na DDF zero é o melhor; nos radiais, 100% é o melhor, e o que
    falta até 100% se lê como "produzir mais" ou "usar menos" conforme a
    orientação.
    """
    config = resultado.configuracao
    n = len(resultado.indices)

    geral = (
        f"Esta análise compara {n} unidades entre si. Cada uma usa recursos "
        f"({_lista(config.inputs)}) para gerar resultados "
        f"({_lista(config.outputs_bons + config.outputs_indesejaveis)}). A "
        f"técnica, chamada Análise Envoltória de Dados (DEA), identifica as "
        f"unidades que obtêm os melhores resultados para os recursos que "
        f"usam. Elas formam a fronteira: a referência desta amostra. Para "
        f"cada uma das outras, a análise mede a distância até essa fronteira "
        f"e aponta unidades que servem de exemplo (referência)."
    )

    if REGRAS_DO_MODELO[config.modelo]["orienta_variaveis"]:
        orientadas = config.orientadas_efetivas()
        especifico = (
            f"O número de cada unidade diz quanto ela poderia melhorar, ao "
            f"mesmo tempo, em {_lista(orientadas)}, em proporção ao que ela já "
            f"tem: aumentando o que é desejável e reduzindo o que é "
            f"indesejável. 0% quer dizer que a unidade está na fronteira. "
            f"25% quer dizer que ela poderia melhorar 25% em cada uma dessas "
            f"variáveis."
        )
    elif config.orientacao == "outputs":
        especifico = (
            "O número de cada unidade diz quanto ela produz do que poderia "
            "produzir com os recursos que tem. 100% quer dizer que está na "
            "fronteira. 80% quer dizer que, com os mesmos recursos, ela "
            "produz 80% do que as melhores produziriam, e poderia produzir "
            "cerca de 25% a mais."
        )
    else:
        especifico = (
            "O número de cada unidade diz que parte dos recursos que ela usa "
            "seria suficiente para os resultados que ela tem. 100% quer dizer "
            "que está na fronteira. 80% quer dizer que as melhores obteriam "
            "os mesmos resultados com 80% desses recursos, ou seja, 20% a "
            "menos."
        )

    return [geral, especifico]


# ===========================================================================
# O resumo
# ===========================================================================

def resumo_simples(resultado):
    """O resumo em uma frase, sem termo técnico."""
    resumo = resultado.resumo()
    n = resumo["dmus"]
    fortes = resumo["fortemente_eficientes"]
    fracas = resumo["fracamente_eficientes"]
    texto = (
        f"Das {n} unidades, {fortes} {_plural(fortes, 'está', 'estão')} na "
        f"fronteira, isto é, {_plural(fortes, 'é uma', 'são')} "
        f"{_plural(fortes, 'das melhores', 'as melhores')} da amostra"
    )
    if fracas:
        texto += (
            f"; {fracas} {_plural(fracas, 'está', 'estão')} na fronteira mas "
            f"ainda {_plural(fracas, 'tem', 'têm')} algum ponto a ajustar"
        )
    ineficientes = resumo["ineficientes"]
    texto += (
        f"; e {ineficientes} {_plural(ineficientes, 'pode', 'podem')} melhorar."
    )
    return texto


# ===========================================================================
# Unidade por unidade
# ===========================================================================

def _o_que_mudar(resultado, unidade, dados):
    """
    As variáveis em que o alvo difere do observado, como frases curtas.

    Devolve uma lista de textos do tipo "Custos operacionais ($) de 4.624
    para 3.512". Lista vazia quando não há planilha para comparar ou nada
    muda além do ruído.
    """
    config = resultado.configuracao
    if dados is None or resultado.alvos is None:
        return []

    coluna = config.coluna_id
    alvos = resultado.alvos.set_index(coluna)
    observados = dados.set_index(coluna)
    if unidade not in alvos.index or unidade not in observados.index:
        return []

    mudancas = []
    for variavel in alvos.columns:
        if variavel not in observados.columns:
            continue
        alvo = alvos.at[unidade, variavel]
        observado = observados.at[unidade, variavel]
        if pd.isna(alvo) or pd.isna(observado):
            continue
        base = max(abs(float(observado)), 1e-9)
        if abs(float(alvo) - float(observado)) / base <= MUDANCA_MINIMA:
            continue
        mudancas.append(f"{variavel} de {_num(observado)} para {_num(alvo)}")
    return mudancas


def referencias(resultado, unidade):
    """
    As unidades que servem de exemplo para esta, das de maior peso para as de
    menor, sem ela mesma. Lista vazia para quem está na fronteira.
    """
    if resultado.benchmarks is None:
        return []
    coluna = resultado.configuracao.coluna_id
    tabela = resultado.benchmarks
    dela = tabela[(tabela[coluna] == unidade) & (tabela["referencia"] != unidade)]
    dela = dela[dela["lambda"] > 1e-6].sort_values("lambda", ascending=False)
    return list(dela["referencia"].head(REFERENCIAS_CITADAS))


def quantas_tem_como_referencia(resultado, unidade):
    """Para quantas outras unidades esta serve de exemplo."""
    if resultado.benchmarks is None:
        return 0
    coluna = resultado.configuracao.coluna_id
    tabela = resultado.benchmarks
    outras = tabela[(tabela["referencia"] == unidade) & (tabela[coluna] != unidade)
                    & (tabela["lambda"] > 1e-6)]
    return int(outras[coluna].nunique())


def _abertura_da_unidade(resultado, indice):
    """
    A primeira frase de uma unidade fora da fronteira, a partir do índice.

    É a única frase que sai do índice, e por isso é a que muda com o modelo:
      - DDF: o beta é a fração de melhoria em cada variável orientada;
      - radial a outputs: o índice é o que ela produz do que poderia, e o que
        falta é 1/índice - 1 a mais;
      - radial a inputs: o índice é a parte dos recursos que bastaria, e o
        que sobra é 1 - índice.
    """
    config = resultado.configuracao
    if REGRAS_DO_MODELO[config.modelo]["orienta_variaveis"]:
        orientadas = config.orientadas_efetivas()
        aumentar = [v for v in orientadas if v in config.outputs_bons]
        reduzir = [v for v in orientadas if v not in config.outputs_bons]
        acoes = []
        if aumentar:
            acoes.append(f"aumentar {_lista(aumentar)}")
        if reduzir:
            acoes.append(f"reduzir {_lista(reduzir)}")
        return (f"Poderia {' e '.join(acoes)} em cerca de {_pct(indice)} do "
                f"que tem hoje, ao mesmo tempo.")
    if config.orientacao == "outputs":
        return (f"Produz cerca de {_pct(indice)} do que poderia: sem usar mais "
                f"recursos, poderia produzir cerca de {_pct(1 / indice - 1)} a "
                f"mais.")
    return (f"Poderia obter os mesmos resultados com cerca de "
            f"{_pct(1 - indice)} menos recursos.")


def frase_da_unidade(resultado, unidade, dados=None):
    """
    O que o resultado diz sobre uma unidade, em uma ou duas frases.

    Exemplo, DDF nos navios:
        "Poderia aumentar Quantidade de barris produzidos e reduzir
        Quantidade de gás queimado (mmscf) em cerca de 45% do que tem hoje,
        ao mesmo tempo. Para chegar à fronteira: ..."
    """
    coluna = resultado.configuracao.coluna_id
    linha = resultado.indices.set_index(coluna).loc[unidade]
    situacao = linha["situacao"]
    indice = linha["indice_eficiencia"]
    mudancas = _o_que_mudar(resultado, unidade, dados)

    if situacao == "eficiente":
        n = quantas_tem_como_referencia(resultado, unidade)
        if n:
            return (f"Está na fronteira e serve de exemplo (referência) para {n} "
                    f"{_plural(n, 'outra unidade', 'outras unidades')}.")
        return "Está na fronteira."

    if situacao == "fracamente eficiente":
        texto = "Está na fronteira, mas ainda tem um ponto a ajustar"
        if mudancas:
            texto += f": {'; '.join(mudancas)}"
        return texto + "."

    if situacao != "ineficiente" or pd.isna(indice):
        return "O cálculo não encontrou solução para esta unidade."

    texto = _abertura_da_unidade(resultado, float(indice))
    if mudancas:
        texto += f" Para chegar à fronteira: {'; '.join(mudancas)}."
    return texto


# ===========================================================================
# Como ler com cuidado
# ===========================================================================

_TIPO_DE_RETORNO_SIMPLES = {
    "VRS": ("cada unidade foi comparada com unidades de porte parecido, "
            "porque o cálculo admite que crescer nem sempre aumenta os "
            "resultados na mesma proporção (retornos variáveis de escala)"),
    "CRS": ("as unidades foram comparadas sem levar o porte em conta, porque "
            "o cálculo supõe que dobrar os recursos dobraria os resultados "
            "(retornos constantes de escala)"),
}

_TRATAMENTO_SIMPLES = {
    "input": ("foi tratado como um recurso a economizar. É uma simplificação "
              "aceita na literatura, mas com limitações conhecidas"),
    "inverso": ("entrou invertido (1 dividido pelo valor), como um resultado "
                "a aumentar. É uma simplificação aceita na literatura, mas "
                "com limitações conhecidas"),
}


def cuidados(resultado):
    """
    O que quem lê precisa saber antes de tirar conclusão. Uma lista de frases.
    """
    config = resultado.configuracao
    lista = [
        "A eficiência é relativa: compara as unidades desta planilha entre "
        "si. Estar na fronteira quer dizer estar entre as melhores desta "
        "amostra, e não ser perfeita. Com outras unidades na comparação, o "
        "resultado pode mudar.",
        "O resultado mostra onde e quanto cada unidade poderia melhorar, mas "
        "não o porquê. As causas precisam ser investigadas por quem conhece "
        "a operação.",
        f"Os números dependem das variáveis escolhidas: "
        f"{_lista(config.inputs)} como recursos e "
        f"{_lista(config.outputs_bons + config.outputs_indesejaveis)} como "
        f"resultados. Outra escolha daria outro resultado.",
        f"Neste cálculo, {_TIPO_DE_RETORNO_SIMPLES[config.tipo_retorno]}.",
    ]

    if config.outputs_indesejaveis:
        nomes = _lista(config.outputs_indesejaveis)
        if config.tratamento_indesejavel:
            lista.append(
                f"O resultado indesejável ({nomes}) "
                f"{_TRATAMENTO_SIMPLES[config.tratamento_indesejavel]}."
            )
        else:
            lista.append(
                f"O resultado indesejável ({nomes}) entrou no próprio "
                f"cálculo, que procura reduzi-lo ao mesmo tempo que aumenta "
                f"os resultados desejáveis."
            )

    sem_solucao = resultado.indices["indice_eficiencia"].isna().sum()
    if sem_solucao:
        lista.append(
            f"Para {sem_solucao} {_plural(sem_solucao, 'unidade', 'unidades')}, "
            f"o cálculo não encontrou solução, e ela fica sem número."
        )
    return lista


# ===========================================================================
# O rascunho da leitura dos resultados
# ===========================================================================
# Pedido de Julia em 22/10/2026: um botão que preenche o campo da leitura com
# um rascunho, que a pessoa edita. O rascunho só DESCREVE padrões que estão
# nos números: onde as unidades na fronteira se concentram, quem mais serve
# de exemplo, o que mais precisa mudar. Não diz causa, porque causa pede
# conhecer a operação, e termina lembrando disso. É uma regra fixa, e não
# IA: os mesmos dados dão sempre o mesmo texto.

# Uma coluna ignorada serve para agrupar quando tem poucos valores, repetidos:
# Ano (4 valores em 23 linhas) e Navio (6) servem; um nome por linha não.
MAXIMO_DE_GRUPOS = 8
COLUNAS_DE_GRUPO_CITADAS = 2


def _colunas_de_grupo(resultado, dados):
    """As colunas ignoradas que servem para agrupar, das de menos grupos."""
    config = resultado.configuracao
    usadas = set(config.colunas_usadas())
    n = len(dados)
    candidatas = []
    for coluna in dados.columns:
        if coluna in usadas:
            continue
        grupos = dados[coluna].nunique(dropna=True)
        if 2 <= grupos <= min(MAXIMO_DE_GRUPOS, n // 2):
            candidatas.append((grupos, coluna))
    return [coluna for _, coluna in sorted(candidatas)][:COLUNAS_DE_GRUPO_CITADAS]


def _nome_do_grupo(valor):
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor)


def _frases_por_grupo(resultado, dados, coluna):
    """Como as unidades na fronteira e o índice médio se distribuem nos grupos."""
    config = resultado.configuracao
    juntos = dados[[config.coluna_id, coluna]].merge(
        resultado.indices, on=config.coluna_id
    )
    por_grupo = juntos.groupby(coluna).agg(
        na_fronteira=("eficiente", "sum"),
        total=("eficiente", "size"),
        media=("indice_eficiencia", "mean"),
    )
    por_grupo["fracao"] = por_grupo["na_fronteira"] / por_grupo["total"]
    por_grupo = por_grupo.sort_values(["fracao", "na_fronteira"], ascending=False)

    partes = []
    for grupo, linha in por_grupo.iterrows():
        quantas = int(linha["na_fronteira"])
        total = int(linha["total"])
        if quantas:
            partes.append(f"{_nome_do_grupo(grupo)}, {quantas} de {total}")
        else:
            partes.append(f"{_nome_do_grupo(grupo)}, nenhuma de {total}")
    frases = [f"Por {coluna}, as unidades na fronteira se distribuem assim: "
              f"{'; '.join(partes)}."]

    medias = por_grupo["media"].dropna()
    if len(medias) >= 2:
        menor, maior = medias.idxmin(), medias.idxmax()
        if REGRAS_DO_MODELO[config.modelo]["orienta_variaveis"]:
            frases.append(
                f"A distância média até a fronteira vai de "
                f"{_pct(medias[menor])} ({_nome_do_grupo(menor)}) a "
                f"{_pct(medias[maior])} ({_nome_do_grupo(maior)})."
            )
        else:
            frases.append(
                f"O índice médio vai de {_pct(medias[menor])} "
                f"({_nome_do_grupo(menor)}) a {_pct(medias[maior])} "
                f"({_nome_do_grupo(maior)})."
            )
    return frases


def _frase_dos_exemplos(resultado):
    """As unidades que mais servem de exemplo para as outras."""
    if resultado.benchmarks is None:
        return None
    coluna = resultado.configuracao.coluna_id
    tabela = resultado.benchmarks
    outras = tabela[(tabela[coluna] != tabela["referencia"]) & (tabela["lambda"] > 1e-6)]
    if outras.empty:
        return None
    contagem = outras.groupby("referencia")[coluna].nunique().sort_values(ascending=False)
    citadas = [f"{ref} (para {int(n)} {_plural(int(n), 'outra', 'outras')})"
               for ref, n in contagem.head(REFERENCIAS_CITADAS).items()]
    return (f"As unidades que mais servem de exemplo (referência) para as outras são "
            f"{_lista(citadas)}.")


def _frase_das_mudancas(resultado, dados):
    """O que mais precisa mudar, entre as unidades que podem melhorar."""
    config = resultado.configuracao
    if dados is None or resultado.alvos is None:
        return None
    coluna = config.coluna_id
    fora = resultado.indices.loc[resultado.indices["situacao"] == "ineficiente", coluna]
    if fora.empty:
        return None
    alvos = resultado.alvos.set_index(coluna).loc[lambda t: t.index.isin(fora)]
    observados = dados.set_index(coluna)

    contagem = []
    for variavel in alvos.columns:
        if variavel not in observados.columns:
            continue
        alvo = alvos[variavel].astype(float)
        observado = observados.loc[alvo.index, variavel].astype(float)
        relativa = (alvo - observado) / observado.abs().clip(lower=1e-9)
        sobe = int((relativa > MUDANCA_MINIMA).sum())
        desce = int((relativa < -MUDANCA_MINIMA).sum())
        if sobe:
            contagem.append((sobe, f"aumentar {variavel}"))
        if desce:
            contagem.append((desce, f"reduzir {variavel}"))
    if not contagem:
        return None
    contagem.sort(key=lambda par: -par[0])
    partes = [f"{acao} ({n} {_plural(n, 'unidade', 'unidades')})"
              for n, acao in contagem[:2]]
    return (f"Entre as {len(fora)} que podem melhorar, as mudanças mais "
            f"frequentes são {_lista(partes)}.")


def rascunho_da_leitura(resultado, dados=None):
    """
    Um rascunho da leitura dos resultados, para a pessoa editar.

    Exemplo, BCC nos navios:
        "Por Ano, as unidades na fronteira se distribuem assim: 2023, 4 de
        6; 2020, 3 de 6; 2021, 1 de 6; 2022, nenhuma de 5. O índice médio vai
        de 81% (2021) a 91% (2023). ..."
    """
    frases = []
    if dados is not None:
        for coluna in _colunas_de_grupo(resultado, dados):
            frases.extend(_frases_por_grupo(resultado, dados, coluna))
    for frase in (_frase_dos_exemplos(resultado), _frase_das_mudancas(resultado, dados)):
        if frase:
            frases.append(frase)
    frases.append(
        "[Completar com o que explica esses padrões, que os números sozinhos "
        "não dizem.]"
    )
    return " ".join(frases)
