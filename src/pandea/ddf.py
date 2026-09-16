"""
ddf.py: o cálculo da DDF (Função Distância Direcional)

Este arquivo faz parte da BIBLIOTECA (o núcleo do sistema).
Lugar definitivo dele no projeto: src/pandea/ddf.py

Responsabilidade desta camada: resolver a DDF, e nada além disso. Ela não lê
arquivos, não desenha gráficos e não sabe que existe uma tela. Recebe os dados
já preparados (o pacote DadosDDF) e devolve números.

Este código morava em `core.py` até 16/09/2026, quando a quinzena 3 separou o
caminho comum aos três modelos do cálculo de um modelo só. **Ele veio inteiro,
sem alteração de fórmula**, e os treze testes de `tests/` provam isso: os mesmos
23 índices, as mesmas folgas, os mesmos alvos e os mesmos benchmarks. A única
mudança de escrita foi o nome de `_rodar_ddf`, que virou `resolver_ddf`, porque
deixou de ser detalhe interno de um arquivo e passou a ser a porta deste módulo.

Esta versão implementa a ORIENTAÇÃO C dos slides da Profa. Lidia: melhorar os
outputs desejáveis (aumentar) E os indesejáveis (reduzir) ao mesmo tempo, com a
restrição clássica de inputs (a "opção ii" combinada em 24/08). Em 16/09/2026
ela foi conferida contra a fonte de onde a base de navios saiu, e reproduz os 23
índices publicados. Ver `gabaritos/README.md`.

Para cada unidade resolvemos UM problema de programação linear com o PuLP.

Duas portas:

    calcular_ddf(dados, retornos)   devolve a tabela de DMU, beta e situação,
                                    que é o que os notebooks usam
    resolver_ddf(dados, retornos)   devolve os registros completos, com folgas,
                                    alvos e lambdas, que é o que o core.py pede
                                    quando monta o ResultadoDEA
"""

import pandas as pd
import pulp     # "PuLP": ferramenta que resolve programação linear (otimização)

from pandea.utils import tipo_de_retorno_efetivo



# A tolerância do arquivo, num lugar só. Abaixo disso é imprecisão do solver, e
# não número: vale para o beta que conta como zero, para o lambda pequeno
# demais para ser referência de alguém e para a folga que não existe.
TOLERANCIA = 1e-6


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
    # A regra mora em tipo_de_retorno_efetivo, no utils.py, e não
    # aqui dentro: a porta única precisa da mesma resposta para poder mostrar
    # o aviso numa tela. Escrita em dois lugares, uma hora as duas versões
    # discordariam, e a que estivesse errada seria a silenciosa.
    transladadas = getattr(dados, "variaveis_transladadas", {}) or {}
    retornos, aviso = tipo_de_retorno_efetivo(dados, retornos)
    if aviso:
        print("AVISO: " + aviso)

    # O trabalho todo acontece em resolver_ddf, logo abaixo. Ele resolve as duas
    # fases e sabe também os lambdas, as folgas e os alvos de cada unidade.
    # Esta função fica com o recorte que os notebooks pedem desde sempre: uma
    # tabela de DMU, beta e situação, no mesmo formato de antes.
    #
    # `detalhar=False` pula a segunda fase, que é o dobro do trabalho e serve
    # só para folgas e alvos, que esta função não devolve. Quem quiser o
    # detalhe entra pela porta única.
    registros = resolver_ddf(dados, retornos, detalhar=False)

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


def resolver_ddf(dados, retornos, detalhar=True):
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
