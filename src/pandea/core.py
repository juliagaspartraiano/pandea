"""
core.py — Núcleo de cálculo do PANDEA
==========================================

Este arquivo faz parte da BIBLIOTECA (o núcleo do sistema).
Lugar definitivo dele no projeto: src/pandea/core.py

Responsabilidade desta camada: CALCULAR a eficiência via DDF (Função
Distância Direcional). Ela NÃO lê arquivos e NÃO desenha gráficos —
recebe os dados já preparados (o pacote DadosDDF) e devolve os resultados.

Esta primeira versão implementa a ORIENTAÇÃO C dos slides da Profa. Lidia:
melhorar os outputs desejáveis (aumentar) E os indesejáveis (reduzir) ao
mesmo tempo. Como você tem inputs de verdade, incluímos também a restrição
clássica de inputs (a "opção ii" que combinamos).

Para cada unidade resolvemos UM problema de programação linear com o PuLP.

Duas funções públicas, e a diferença entre elas importa:

    calcular_ddf(dados, retornos)   o cálculo da DDF em si, que recebe o
                                    pacote DadosDDF já montado
    calcular(tabela, config)        a PORTA ÚNICA, no fim do arquivo, que
                                    recebe o problema no formato do contrato
                                    e devolve o resultado no formato do
                                    contrato

Quem quer um resultado entra pela porta única, seja a tela, seja o notebook.
A quinzena 3 reorganiza o miolo para os três modelos; a porta não muda.
"""

from dataclasses import replace

import pandas as pd
import pulp     # "PuLP": ferramenta que resolve programação linear (otimização)

from pandea.contrato import MODELOS_IMPLEMENTADOS, NOME_DO_MODELO, ResultadoDEA
from pandea.utils import classificar_variaveis


# A tolerância do arquivo, num lugar só. Abaixo disso é imprecisão do solver, e
# não número: vale para o beta que conta como zero, para o lambda pequeno
# demais para ser referência de alguém e para a folga que não existe.
TOLERANCIA = 1e-6


def _tipo_de_retorno_efetivo(dados, tipo_retorno):
    """
    Diz qual tipo de retorno o cálculo vai realmente usar, e por quê.

    Uso interno. Existe para que a regra fique escrita num lugar só. Quem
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


def calcular_ddf(dados, retornos="VRS"):
    """
    Calcula o beta (grau de ineficiência) de cada unidade pela DDF.

    Orientação desta versão: C (outputs desejáveis E indesejáveis ao mesmo
    tempo) — aumentar produção/vendas e reduzir emissões simultaneamente,
    sem usar mais inputs do que a própria unidade já usa.

    O que faz:
        Para cada unidade (DMU), monta e resolve um problema de programação
        linear que procura o MAIOR beta possível: o quanto aquela unidade
        poderia melhorar naquela direção, tendo as outras como referência.

    O que recebe:
        dados (pacote DadosDDF):
            Os dados já preparados, com as gavetas inputs, outputs_bons,
            outputs_indesejaveis e nomes_dmus.
        retornos (texto, "VRS" ou "CRS", padrão "VRS"):
            Tipo de retornos de escala.
            - "CRS": escala neutra (dobrar inputs dobra produtos).
            - "VRS": admite que unidades grandes e pequenas operam diferente
                     (acrescenta a restrição de que os lambdas somam 1).

    O que devolve:
        Uma tabela (DataFrame) com uma linha por unidade e as colunas:
            - "DMU": o nome da unidade
            - "beta": o grau de ineficiência (0 = eficiente; quanto maior,
                      mais longe da fronteira)
            - "situacao": "eficiente" (beta ~ 0) ou "ineficiente"

    Exemplo:
        resultado = calcular_ddf(dados, retornos="VRS")
        # resultado é uma tabela: DMU | beta | situacao
    """

    # Validamos a opção de retornos logo no começo, com mensagem amigável.
    retornos = str(retornos).upper()
    if retornos not in ("CRS", "VRS"):
        raise ValueError(
            f"O parâmetro 'retornos' deve ser 'CRS' ou 'VRS', mas recebi "
            f"'{retornos}'. Use retornos='VRS' ou retornos='CRS'."
        )

    # Se houve translação de variáveis (por causa de negativos), o método
    # EXIGE VRS. Se o usuário pediu CRS, trocamos para VRS e avisamos.
    #
    # A regra mora em _tipo_de_retorno_efetivo, no alto do arquivo, e não
    # aqui dentro: a porta única precisa da mesma resposta para poder mostrar
    # o aviso numa tela. Escrita em dois lugares, uma hora as duas versões
    # discordariam, e a que estivesse errada seria a silenciosa.
    transladadas = getattr(dados, "variaveis_transladadas", {}) or {}
    retornos, aviso = _tipo_de_retorno_efetivo(dados, retornos)
    if aviso:
        print("AVISO: " + aviso)

    # O trabalho todo acontece em _rodar_ddf, logo abaixo. Ele resolve as duas
    # fases e sabe também os lambdas, as folgas e os alvos de cada unidade.
    # Esta função fica com o recorte que os notebooks pedem desde sempre: uma
    # tabela de DMU, beta e situação, no mesmo formato de antes.
    #
    # `detalhar=False` pula a segunda fase, que é o dobro do trabalho e serve
    # só para folgas e alvos, que esta função não devolve. Quem quiser o
    # detalhe entra pela porta única.
    registros = _rodar_ddf(dados, retornos, detalhar=False)

    return pd.DataFrame([
        {"DMU": r["dmu"], "beta": r["beta"], "situacao": r["situacao"]}
        for r in registros
    ])


# ===========================================================================
# O CÁLCULO EM DUAS FASES
# ===========================================================================
# A primeira fase é a que sempre existiu: procura o maior beta possível, isto
# é, o quanto a unidade poderia melhorar na direção escolhida.
#
# A segunda fase existe porque o beta sozinho não conta a história inteira.
# Depois de a unidade andar até a fronteira, ainda pode sobrar coisa em alguma
# variável específica: input que dava para cortar, produção que dava para
# subir mais. Isso é a FOLGA, e ela não aparece no beta.
#
# Por que uma segunda PL, em vez de ler a folga da primeira. A primeira fase
# decide o beta, mas quando há empate entre vários jeitos de alcançá-lo ela
# devolve um qualquer, e a folga que sai junto depende de qual o solver
# escolheu. Duas rodadas idênticas poderiam mostrar folgas diferentes. A
# segunda fase tira o empate por uma regra explícita: entre todos os jeitos de
# alcançar aquele mesmo beta, fica com o de maior folga.
#
# O beta NÃO é renegociado na segunda fase: entra cravado no valor que a
# primeira achou. O índice de antes continua sendo o índice de agora, e é por
# isso que os gabaritos continuam valendo. A única exceção está explicada em
# _segunda_fase, e é do tamanho da tolerância do solver.
#
# Uma ressalva que vale conhecer: a segunda fase maximiza a SOMA das folgas, e
# essa soma junta unidades de medida diferentes (dinheiro, dias, barris). Ela
# só serve para desempatar, e o número da soma em si não quer dizer nada. É o
# procedimento clássico, e a alternativa (normalizar cada folga antes de somar)
# é decisão metodológica a levar para a orientação.


def _segunda_fase(dados_pl, o, valor_beta):
    """
    Com o beta já alcançado, procura a mistura de referências de maior folga.

    Uso interno. Devolve (lambdas, beta_usado), ou None se o solver não fechar.

    Tenta duas vezes, e a ordem tem motivo.

    A primeira tentativa crava o beta no valor que a primeira fase achou. É o
    certo: o índice de eficiência que aparece na tela e os alvos que aparecem
    ao lado passam a vir do mesmo número.

    Só que a primeira fase resolve com tolerância, e o beta que ela devolve
    pode estar um fio acima do verdadeiro máximo. Quando isso acontece, cravar
    o valor deixa a PL sem saída nenhuma. Na base de navios são 2 das 23
    unidades. A segunda tentativa deixa o beta recuar dentro da tolerância, o
    que sempre resolve, e aí os alvos passam a vir desse beta recuado, e não do
    índice de eficiência, para que a folga não saia negativa por causa da
    diferença.

    Não dá para começar pela segunda: com o beta livre para recuar, recuar
    aumenta a folga disponível, então o solver recua sempre, e todos os alvos
    ficariam deslocados em vez de só os dois que precisam.
    """
    for folga_no_beta in (0.0, TOLERANCIA):
        resultado = _resolver_folgas(dados_pl, o, valor_beta, folga_no_beta)
        if resultado is not None:
            return resultado
    return None


def _resolver_folgas(dados_pl, o, valor_beta, folga_no_beta):
    """
    A PL da segunda fase. Uso interno, chamada por _segunda_fase.

    `folga_no_beta` é o quanto o beta pode recuar abaixo do valor da primeira
    fase. Zero significa cravado.
    """
    X, Yb, Ym = dados_pl["X"], dados_pl["Yb"], dados_pl["Ym"]
    K = dados_pl["K"]
    n_ins, n_bons, n_ruins = dados_pl["n_ins"], dados_pl["n_bons"], dados_pl["n_ruins"]

    prob = pulp.LpProblem("DDF_folgas", pulp.LpMaximize)

    beta = pulp.LpVariable("beta", lowBound=0)
    z = [pulp.LpVariable(f"z_{k}", lowBound=0) for k in range(K)]
    folga_ins = [pulp.LpVariable(f"si_{i}", lowBound=0) for i in range(n_ins)]
    folga_bons = [pulp.LpVariable(f"sb_{j}", lowBound=0) for j in range(n_bons)]
    folga_ruins = [pulp.LpVariable(f"sr_{j}", lowBound=0) for j in range(n_ruins)]

    # Objetivo: a maior folga possível, somando todas.
    prob += pulp.lpSum(folga_ins) + pulp.lpSum(folga_bons) + pulp.lpSum(folga_ruins)

    # O beta não recua além do combinado: ele é o que a primeira fase garantiu.
    prob += beta >= valor_beta - folga_no_beta

    # As mesmas restrições da primeira fase, agora com a folga escrita como
    # variável, para o solver poder maximizá-la. O que era "menor ou igual"
    # vira "igual, mais a folga".
    for j in range(n_bons):
        fator = 1 if j in dados_pl["bons_transladados"] else (1 + beta)
        prob += (
            pulp.lpSum(z[k] * Yb[k, j] for k in range(K)) - folga_bons[j]
            == fator * Yb[o, j]
        )

    for j in range(n_ruins):
        fator = 1 if j in dados_pl["ruins_transladados"] else (1 - beta)
        prob += (
            pulp.lpSum(z[k] * Ym[k, j] for k in range(K)) + folga_ruins[j]
            == fator * Ym[o, j]
        )

    for i in range(n_ins):
        prob += (
            pulp.lpSum(z[k] * X[k, i] for k in range(K)) + folga_ins[i] == X[o, i]
        )

    if dados_pl["retornos"] == "VRS":
        prob += pulp.lpSum(z[k] for k in range(K)) == 1

    prob.solve(pulp.PULP_CBC_CMD(msg=0))

    if pulp.LpStatus[prob.status] != "Optimal":
        return None

    # Voltam os lambdas e o beta que os produziu. As folgas são calculadas a
    # partir deles, em um lugar só, para que folga e alvo nunca discordem.
    return [float(v.value() or 0.0) for v in z], float(beta.value() or 0.0)


def _folga_e_alvo(projetado, alvo, folga_positiva_quando_alvo_maior):
    """
    Fecha a conta de uma variável: quanto sobrou e onde é a fronteira.

    Uso interno. O `projetado` é onde o beta sozinho levaria a unidade, e o
    `alvo` é onde a mistura de referências de fato está. A distância entre os
    dois é a folga.

    Também zera a folga que é só imprecisão do solver. Uma restrição que fecha
    exata costuma sair com sobra na sexta ou sétima casa, e mostrar 0,00002 de
    folga em custo operacional faria a pessoa procurar significado onde não há.
    A tolerância é relativa ao tamanho da própria variável, porque 1e-6 em cima
    de um custo de milhares não é a mesma coisa que 1e-6 em cima de um tempo de
    parada de seis dias.
    """
    if folga_positiva_quando_alvo_maior:
        folga = alvo - projetado
    else:
        folga = projetado - alvo

    if abs(folga) <= TOLERANCIA * max(1.0, abs(projetado)):
        return 0.0, projetado

    return folga, alvo


def _rodar_ddf(dados, retornos, detalhar=True):
    """
    Resolve a DDF para todas as unidades e devolve tudo o que a PL sabe.

    Uso interno, e é aqui que o cálculo mora de verdade. O `retornos` já chega
    conferido por quem chamou.

    Com `detalhar=False`, roda só a primeira fase e devolve o beta, deixando
    lambdas, folgas e alvos vazios. É o que basta a quem só quer o índice de
    eficiência, e poupa uma PL por unidade.

    Devolve uma lista de registros, um por unidade e na ordem delas:

        {
            "dmu":      o nome da unidade,
            "beta":     o grau de ineficiência, ou None se não resolveu,
            "situacao": "eficiente", "ineficiente" ou o recado do solver,
            "lambdas":  {nome da unidade de referência: λ}, só os maiores
                        que zero, que é o que se chama de benchmark,
            "folgas":   {"inputs": [...], "bons": [...], "ruins": [...]},
            "alvos":    {"inputs": [...], "bons": [...], "ruins": [...]},
        }

    Sobre os ALVOS: são a unidade-modelo, a mistura das referências, que é o
    ponto da fronteira contra o qual esta unidade está sendo comparada. Sai de
    soma_k z_k vezes o valor de cada variável, e dá no mesmo que caminhar o
    beta e depois descontar a folga.

    Variável transladada volta aqui para a escala original, subtraindo a
    constante que foi somada. A folga não precisa de conserto: ela é uma
    diferença, e a translação, que exige VRS, se cancela nela.
    """
    # --- Preparamos os dados em formato numérico para o cálculo -------------
    # Cada um vira uma matriz: linhas = unidades, colunas = variáveis.
    X = dados.inputs.to_numpy(dtype=float)               # inputs
    Yb = dados.outputs_bons.to_numpy(dtype=float)         # outputs bons (desejáveis)
    Ym = dados.outputs_indesejaveis.to_numpy(dtype=float) # outputs ruins (indesejáveis)
    nomes = list(dados.nomes_dmus)

    K = len(nomes)                 # número de unidades (DMUs)
    n_ins = X.shape[1]             # quantos inputs
    n_bons = Yb.shape[1]           # quantos outputs bons
    n_ruins = Ym.shape[1]          # quantos outputs ruins

    # Descobrimos quais colunas (por posição) foram transladadas em cada grupo.
    # Variável transladada NÃO recebe melhoria (sai do vetor direcional): o
    # termo (1±beta) dela vira apenas 1 (entra como valor fixo na restrição).
    transladadas = getattr(dados, "variaveis_transladadas", {}) or {}
    nomes_ins = list(dados.inputs.columns)
    nomes_bons = list(dados.outputs_bons.columns)
    nomes_ruins = list(dados.outputs_indesejaveis.columns)
    bons_transladados = {j for j, nome in enumerate(nomes_bons) if nome in transladadas}
    ruins_transladados = {j for j, nome in enumerate(nomes_ruins) if nome in transladadas}

    # Tudo o que as duas fases precisam saber sobre o problema, num pacote só,
    # para não repetir dez argumentos em cada chamada.
    dados_pl = {
        "X": X, "Yb": Yb, "Ym": Ym, "K": K,
        "n_ins": n_ins, "n_bons": n_bons, "n_ruins": n_ruins,
        "bons_transladados": bons_transladados,
        "ruins_transladados": ruins_transladados,
        "retornos": retornos,
    }

    def desfazer_translacao(valores, nomes_colunas):
        """Devolve o alvo à escala da planilha original."""
        return [
            v - transladadas[nome] if nome in transladadas else v
            for v, nome in zip(valores, nomes_colunas)
        ]

    registros = []

    # =======================================================================
    # Resolvemos UM problema de PL para CADA unidade avaliada (índice "o").
    # =======================================================================
    for o in range(K):

        # Criamos o problema: queremos MAXIMIZAR (o beta).
        prob = pulp.LpProblem("DDF_orientacaoC", pulp.LpMaximize)

        # --- Variáveis de decisão ------------------------------------------
        # beta: o "quanto melhorar". Não pode ser negativo.
        beta = pulp.LpVariable("beta", lowBound=0)

        # z[k]: o lambda de cada unidade de referência na "mistura".
        # São os lambdas que constroem a unidade-modelo imaginária.
        z = [pulp.LpVariable(f"z_{k}", lowBound=0) for k in range(K)]

        # --- Função objetivo: maximizar beta -------------------------------
        prob += beta

        # --- Restrição dos OUTPUTS BONS ------------------------------------
        # Para cada output bom j:  (1 + beta) * y_o  <=  soma_k z_k * y_k
        # Ou seja: a produção AUMENTADA precisa ser alcançável pela mistura.
        # EXCEÇÃO: se a variável foi transladada, ela não recebe melhoria —
        # o fator (1+beta) vira apenas 1 (valor fixo, sem beta).
        for j in range(n_bons):
            fator = 1 if j in bons_transladados else (1 + beta)
            prob += (
                fator * Yb[o, j] <= pulp.lpSum(z[k] * Yb[k, j] for k in range(K))
            )

        # --- Restrição dos OUTPUTS RUINS (indesejáveis) --------------------
        # Para cada output ruim j:  (1 - beta) * p_o  >=  soma_k z_k * p_k
        # Ou seja: a emissão REDUZIDA precisa ser compatível com a mistura.
        # EXCEÇÃO: se a variável foi transladada, ela não recebe melhoria —
        # o fator (1-beta) vira apenas 1 (valor fixo, sem beta).
        for j in range(n_ruins):
            fator = 1 if j in ruins_transladados else (1 - beta)
            prob += (
                fator * Ym[o, j] >= pulp.lpSum(z[k] * Ym[k, j] for k in range(K))
            )

        # --- Restrição dos INPUTS (a "opção ii" que escolhemos) -----------
        # Para cada input i:  soma_k z_k * x_k  <=  x_o
        # Ou seja: a unidade-modelo não pode gastar MAIS input que a avaliada.
        for i in range(n_ins):
            prob += (
                pulp.lpSum(z[k] * X[k, i] for k in range(K)) <= X[o, i]
            )

        # --- Restrição de escala (só no VRS) -------------------------------
        # No VRS, os lambdas da mistura precisam somar 1.
        if retornos == "VRS":
            prob += pulp.lpSum(z[k] for k in range(K)) == 1

        # --- Resolvemos o problema (em silêncio) ---------------------------
        prob.solve(pulp.PULP_CBC_CMD(msg=0))

        # --- Lemos o resultado ---------------------------------------------
        situacao_solver = pulp.LpStatus[prob.status]
        if situacao_solver != "Optimal":
            # Se o solver não achou solução ótima, avisamos em vez de fingir.
            valor_beta = None
            situacao = f"não resolvido ({situacao_solver})"
        else:
            valor_beta = beta.value()
            # Um beta praticamente zero significa unidade eficiente.
            if valor_beta is not None and valor_beta < 1e-6:
                valor_beta = 0.0
                situacao = "eficiente"
            else:
                situacao = "ineficiente"

        # --- Sem beta não há segunda fase nem detalhe que faça sentido -----
        if valor_beta is None:
            registros.append({
                "dmu": nomes[o],
                "beta": None,
                "situacao": situacao,
                "lambdas": {},
                "folgas": {
                    "inputs": [None] * n_ins,
                    "bons": [None] * n_bons,
                    "ruins": [None] * n_ruins,
                },
                "alvos": {
                    "inputs": [None] * n_ins,
                    "bons": [None] * n_bons,
                    "ruins": [None] * n_ruins,
                },
            })
            continue

        # --- Sem detalhe pedido, o beta já basta ---------------------------
        if not detalhar:
            registros.append({
                "dmu": nomes[o],
                "beta": valor_beta,
                "situacao": situacao,
                "lambdas": {},
                "folgas": {"inputs": [], "bons": [], "ruins": []},
                "alvos": {"inputs": [], "bons": [], "ruins": []},
            })
            continue

        # --- Segunda fase: entre os empates, o de maior folga --------------
        # Se ela não fechar, ficamos com os lambdas da primeira fase. É a
        # informação menos boa, mas é verdadeira, e nada é inventado.
        detalhe = _segunda_fase(dados_pl, o, valor_beta)
        if detalhe is None:
            lambdas_z = [float(v.value() or 0.0) for v in z]
            beta_do_alvo = valor_beta
        else:
            lambdas_z, beta_do_alvo = detalhe

        # --- Alvos e folgas ------------------------------------------------
        # O alvo é a unidade-modelo: a mistura das referências, cada uma com o
        # seu lambda. A folga é a distância entre onde o beta sozinho levaria a
        # unidade e onde essa mistura de fato está.
        #
        # Os dois saem da mesma conta, de propósito. Enquanto as folgas vinham
        # da PL e os alvos da mistura, eram duas fontes para a mesma verdade, e
        # elas discordavam na sexta casa.
        alvos_ins, folgas_ins = [], []
        for i in range(n_ins):
            alvo = sum(lambdas_z[k] * X[k, i] for k in range(K))
            folga, alvo = _folga_e_alvo(
                X[o, i], alvo, folga_positiva_quando_alvo_maior=False
            )
            alvos_ins.append(alvo)
            folgas_ins.append(folga)

        alvos_bons, folgas_bons = [], []
        for j in range(n_bons):
            fator = 1 if j in bons_transladados else (1 + beta_do_alvo)
            alvo = sum(lambdas_z[k] * Yb[k, j] for k in range(K))
            folga, alvo = _folga_e_alvo(
                fator * Yb[o, j], alvo, folga_positiva_quando_alvo_maior=True
            )
            alvos_bons.append(alvo)
            folgas_bons.append(folga)

        alvos_ruins, folgas_ruins = [], []
        for j in range(n_ruins):
            fator = 1 if j in ruins_transladados else (1 - beta_do_alvo)
            alvo = sum(lambdas_z[k] * Ym[k, j] for k in range(K))
            folga, alvo = _folga_e_alvo(
                fator * Ym[o, j], alvo, folga_positiva_quando_alvo_maior=False
            )
            alvos_ruins.append(alvo)
            folgas_ruins.append(folga)

        # Lambdas praticamente nulos não são referência de ninguém: só
        # poluiriam a lista de benchmarks com nomes que pesam 0,0000001.
        lambdas = {
            nomes[k]: float(lambdas_z[k])
            for k in range(K)
            if lambdas_z[k] > TOLERANCIA
        }

        registros.append({
            "dmu": nomes[o],
            "beta": valor_beta,
            "situacao": situacao,
            "lambdas": lambdas,
            "folgas": {
                "inputs": [float(v) for v in folgas_ins],
                "bons": [float(v) for v in folgas_bons],
                "ruins": [float(v) for v in folgas_ruins],
            },
            "alvos": {
                "inputs": desfazer_translacao(alvos_ins, nomes_ins),
                "bons": desfazer_translacao(alvos_bons, nomes_bons),
                "ruins": desfazer_translacao(alvos_ruins, nomes_ruins),
            },
        })

    return registros


# ===========================================================================
# A PORTA ÚNICA DO CÁLCULO
# ===========================================================================
# Tudo o que quer um resultado entra por aqui: a tela e o notebook. Recebe o
# problema no formato do contrato e devolve o resultado no formato do
# contrato, e é por isso que a tela não precisa saber que a DDF existe nem
# como ela é montada.
#
# O que está abaixo é uma casca fina. O miolo continua sendo o calcular_ddf
# acima. A quinzena 3 reorganiza esse miolo para os três modelos, e quando
# isso acontecer esta função continua com a mesma assinatura: quem chama não
# fica sabendo que alguma coisa mudou de lugar.


def calcular(tabela, config):
    """
    Calcula a eficiência a partir do problema inteiro, no formato do contrato.

    O que faz:
        Recebe a tabela lida da planilha e a configuração escolhida, organiza
        as colunas por papel, chama o modelo pedido e devolve o resultado no
        formato comum a todos os modelos (o ResultadoDEA de contrato.py).

        É a única porta do cálculo. A tela entra por aqui, e o notebook também
        pode: assim o que vale para uma vale para o outro, sem depender de
        alguém lembrar de repetir a mesma conferência dos dois lados.

    O que recebe:
        tabela (tabela do pandas):
            Os dados lidos do arquivo, de preferência já passados por
            limpar_nomes_colunas.
        config (ConfiguracaoDEA):
            O problema inteiro: qual coluna identifica a DMU, quais colunas
            são input, output desejável e output indesejável, o modelo, o
            tipo de retorno, a orientação e o tratamento do indesejável.

    O que devolve:
        Um ResultadoDEA com as quatro gavetas preenchidas (índices, folgas,
        benchmarks e alvos), mais a configuração que de fato produziu o número
        e os avisos que valem ser mostrados junto.

        Atenção a uma leitura que engana: a coluna "eficiente" olha só para o
        beta. Uma unidade pode ter beta zero e ainda assim ter folga em alguma
        variável, o que em DEA se chama eficiência fraca. Ela aparece como
        eficiente aqui, que é como o cálculo sempre tratou, e a folga fica
        visível ao lado para quem for olhar.

    Erros:
        NotImplementedError quando o modelo pedido ainda não existe no motor.
        A ConfiguracaoDEA aceita "bcc" e "ccr" porque são modelos legítimos e
        já estão no cronograma; quem ainda não sabe calculá-los é o motor, e é
        aqui que isso se diz, em vez de a tela ter de saber sozinha.

    Exemplo:
        config = ConfiguracaoDEA(
            coluna_id="DMU",
            inputs=["Custos operacionais ($)", "Tempo de parada (dias)"],
            outputs_bons=["Quantidade de barris produzidos"],
            outputs_indesejaveis=["Quantidade de gás queimado (mmscf)"],
            modelo="ddf",
            tipo_retorno="VRS",
        )
        resultado = calcular(tabela, config)
        resultado.indices      # DMU | indice_eficiencia | eficiente | situacao
        resultado.resumo()     # quantas unidades, quantas na fronteira
    """

    # --- Passo 1: o motor sabe calcular o modelo pedido? -------------------
    if config.modelo not in MODELOS_IMPLEMENTADOS:
        raise NotImplementedError(
            f"O modelo {NOME_DO_MODELO[config.modelo]} ainda não está "
            f"implementado neste sistema.\n"
            f"Por enquanto, só a {NOME_DO_MODELO['ddf']} calcula."
        )

    # --- Passo 2: organizar as colunas por papel ---------------------------
    # A mesma função que os notebooks chamam. Ela confere os dados, translada
    # o que estiver negativo e guarda os avisos do caminho.
    dados = classificar_variaveis(
        tabela,
        coluna_id=config.coluna_id,
        inputs=config.inputs,
        outputs_bons=config.outputs_bons,
        outputs_indesejaveis=config.outputs_indesejaveis,
    )
    avisos = list(dados.avisos)

    # --- Passo 3: qual tipo de retorno vai ser usado de verdade ------------
    # Havendo variável transladada, a translação exige VRS. Se o resultado
    # guardasse a configuração pedida em vez da usada, ele diria CRS tendo
    # sido calculado em VRS, e quem lesse o arquivo meses depois não teria
    # como desconfiar.
    retorno_usado, aviso = _tipo_de_retorno_efetivo(dados, config.tipo_retorno)
    if aviso:
        avisos.append(aviso)
        config = replace(config, tipo_retorno=retorno_usado)

    # --- Passo 4: calcular -------------------------------------------------
    registros = _rodar_ddf(dados, retorno_usado)

    # --- Passo 5: vestir o resultado com o formato do contrato -------------
    # A coluna identificadora sai com o nome que tem na planilha. O motor a
    # chama de "DMU" por dentro, mas quem abrir o arquivo baixado espera
    # reencontrar o cabeçalho da própria planilha.
    #
    # A coluna "eficiente" é a decisão de 24/08: o índice de eficiência corre
    # em sentidos opostos conforme o modelo, e esta coluna vale igual para os
    # três.
    indices = pd.DataFrame([
        {
            config.coluna_id: r["dmu"],
            "indice_eficiencia": r["beta"],
            "eficiente": r["situacao"] == "eficiente",
            "situacao": r["situacao"],
        }
        for r in registros
    ])

    # Folgas e alvos têm o mesmo formato: uma linha por DMU, uma coluna por
    # variável, na ordem em que os papéis aparecem na configuração.
    nomes_variaveis = (
        list(dados.inputs.columns)
        + list(dados.outputs_bons.columns)
        + list(dados.outputs_indesejaveis.columns)
    )

    def tabela_por_variavel(gaveta):
        return pd.DataFrame([
            {
                config.coluna_id: r["dmu"],
                **dict(zip(
                    nomes_variaveis,
                    r[gaveta]["inputs"] + r[gaveta]["bons"] + r[gaveta]["ruins"],
                )),
            }
            for r in registros
        ])

    # Benchmarks são uma lista de pares, e não uma matriz: quase toda unidade é
    # comparada a duas ou três referências, e uma tabela de 23 por 23 seria
    # quase toda zero.
    benchmarks = pd.DataFrame(
        [
            {config.coluna_id: r["dmu"], "referencia": referencia, "lambda": lam}
            for r in registros
            for referencia, lam in sorted(
                r["lambdas"].items(), key=lambda par: -par[1]
            )
        ],
        columns=[config.coluna_id, "referencia", "lambda"],
    )

    return ResultadoDEA(
        indices=indices,
        configuracao=config,
        folgas=tabela_por_variavel("folgas"),
        benchmarks=benchmarks,
        alvos=tabela_por_variavel("alvos"),
        avisos=avisos,
    )
