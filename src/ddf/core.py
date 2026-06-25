"""
core.py — Núcleo de cálculo do Sistema DDF
==========================================

Este arquivo faz parte da BIBLIOTECA (o núcleo do sistema).
Lugar definitivo dele no projeto: src/ddf/core.py

Responsabilidade desta camada: CALCULAR a eficiência via DDF (Função
Distância Direcional). Ela NÃO lê arquivos e NÃO desenha gráficos —
recebe os dados já preparados (o pacote DadosDDF) e devolve os resultados.

Esta primeira versão implementa a ORIENTAÇÃO C dos slides da Profa. Lidia:
melhorar os outputs desejáveis (aumentar) E os indesejáveis (reduzir) ao
mesmo tempo. Como você tem insumos de verdade, incluímos também a restrição
clássica de insumos (a "opção ii" que combinamos).

Para cada unidade resolvemos UM problema de programação linear com o PuLP.
"""

import pandas as pd
import pulp     # "PuLP": ferramenta que resolve programação linear (otimização)


def calcular_ddf(dados, retornos="VRS"):
    """
    Calcula o beta (grau de ineficiência) de cada unidade pela DDF.

    Orientação desta versão: C (outputs desejáveis E indesejáveis ao mesmo
    tempo) — aumentar produção/vendas e reduzir emissões simultaneamente,
    sem usar mais insumos do que a própria unidade já usa.

    O que faz:
        Para cada unidade (DMU), monta e resolve um problema de programação
        linear que procura o MAIOR beta possível: o quanto aquela unidade
        poderia melhorar naquela direção, tendo as outras como referência.

    O que recebe:
        dados (pacote DadosDDF):
            Os dados já preparados, com as gavetas insumos, outputs_bons,
            outputs_indesejaveis e nomes_dmus.
        retornos (texto, "VRS" ou "CRS", padrão "VRS"):
            Tipo de retornos de escala.
            - "CRS": escala neutra (dobrar insumos dobra produtos).
            - "VRS": admite que unidades grandes e pequenas operam diferente
                     (acrescenta a restrição de que os pesos somam 1).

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
    transladadas = getattr(dados, "variaveis_transladadas", {}) or {}
    if transladadas and retornos == "CRS":
        print(
            "AVISO: há variável(is) transladada(s) por conter valores negativos "
            f"({', '.join(transladadas)}). A translação exige VRS, então mudei "
            "automaticamente de CRS para VRS."
        )
        retornos = "VRS"

    # --- Preparamos os dados em formato numérico para o cálculo -------------
    # Cada um vira uma matriz: linhas = unidades, colunas = variáveis.
    X = dados.insumos.to_numpy(dtype=float)               # insumos
    Yb = dados.outputs_bons.to_numpy(dtype=float)         # outputs bons (desejáveis)
    Ym = dados.outputs_indesejaveis.to_numpy(dtype=float) # outputs ruins (indesejáveis)
    nomes = list(dados.nomes_dmus)

    K = len(nomes)                 # número de unidades (DMUs)
    n_ins = X.shape[1]             # quantos insumos
    n_bons = Yb.shape[1]           # quantos outputs bons
    n_ruins = Ym.shape[1]          # quantos outputs ruins

    # Descobrimos quais colunas (por posição) foram transladadas em cada grupo.
    # Variável transladada NÃO recebe melhoria (sai do vetor direcional): o
    # termo (1±beta) dela vira apenas 1 (entra como valor fixo na restrição).
    nomes_bons = list(dados.outputs_bons.columns)
    nomes_ruins = list(dados.outputs_indesejaveis.columns)
    bons_transladados = {j for j, nome in enumerate(nomes_bons) if nome in transladadas}
    ruins_transladados = {j for j, nome in enumerate(nomes_ruins) if nome in transladadas}

    resultados = []   # vamos guardando o resultado de cada unidade aqui

    # =======================================================================
    # Resolvemos UM problema de PL para CADA unidade avaliada (índice "o").
    # =======================================================================
    for o in range(K):

        # Criamos o problema: queremos MAXIMIZAR (o beta).
        prob = pulp.LpProblem("DDF_orientacaoC", pulp.LpMaximize)

        # --- Variáveis de decisão ------------------------------------------
        # beta: o "quanto melhorar". Não pode ser negativo.
        beta = pulp.LpVariable("beta", lowBound=0)

        # z[k]: o peso de cada unidade de referência na "mistura".
        # São os pesos que constroem a unidade-modelo imaginária.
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

        # --- Restrição dos INSUMOS (a "opção ii" que escolhemos) -----------
        # Para cada insumo i:  soma_k z_k * x_k  <=  x_o
        # Ou seja: a unidade-modelo não pode gastar MAIS insumo que a avaliada.
        for i in range(n_ins):
            prob += (
                pulp.lpSum(z[k] * X[k, i] for k in range(K)) <= X[o, i]
            )

        # --- Restrição de escala (só no VRS) -------------------------------
        # No VRS, os pesos da mistura precisam somar 1.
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

        resultados.append({
            "DMU": nomes[o],
            "beta": valor_beta,
            "situacao": situacao,
        })

    # Devolvemos tudo como uma tabela, na mesma ordem das unidades.
    return pd.DataFrame(resultados)
