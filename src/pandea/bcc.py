"""
bcc.py: o cálculo do BCC (retornos variáveis de escala)

Este arquivo faz parte da BIBLIOTECA (o núcleo do sistema).
Lugar definitivo dele no projeto: src/pandea/bcc.py

Responsabilidade desta camada: resolver o BCC, e nada além disso. Não lê
arquivos, não desenha gráficos e não sabe que existe uma tela. Recebe os dados
já preparados (o pacote DadosDDF, que apesar do nome serve aos três modelos) e
devolve os registros no formato de `docs/modelo-novo.md`.

É o segundo modelo do projeto, e entrou em 25/09/2026, na T3 da quinzena 4,
pela porta que a quinzena 3 deixou pronta: uma linha em `core.RESOLVEDORES` e
outra em `contrato.MODELOS_IMPLEMENTADOS`, sem que `calcular` fosse reescrito.

ORIENTAÇÃO A OUTPUTS, o modelo do envelope, para cada unidade "o":

    fase 1   max  phi
             s.a. soma_k (lambda_k * x_ik) <= x_io         para cada input
                  soma_k (lambda_k * y_rk) >= phi * y_ro   para cada output
                  soma_k lambda_k = 1                      é isto que faz o BCC
                  lambda_k >= 0

    fase 2   com o phi cravado, a maior soma de folgas

O ÍNDICE GUARDADO É 1/phi, na convenção do SIAD: vai de 0 a 1, e 1 é
eficiente. É o que o contrato promete em `INDICE_MENOR_E_MELHOR["bcc"]` e em
`ResultadoDEA.como_ler_o_indice`, e é a escala em que os quatro gabaritos de
`gabaritos/` foram publicados. O phi em si não sai daqui: ele diz quanto os
outputs poderiam crescer (phi = 1,25 é crescer 25%), e o alvo já mostra isso
em unidade de gente.

A orientação a inputs é a T4, e até lá o pedido é recusado com mensagem. O
tratamento do output indesejável é a quinzena 5, e até lá também.

Conferido contra quatro casos publicados, todos calculados no SIAD em trabalhos
orientados pela Profa. Lidia. Ver `gabaritos/README.md` e
`tests/test_fonte_bcc.py`.
"""

import pulp     # "PuLP": ferramenta que resolve programação linear (otimização)

# A tolerância e o fechamento de folga são os da DDF, importados em vez de
# copiados: o que conta como "zero" precisa ser o mesmo nos dois modelos, senão
# a mesma unidade apareceria eficiente num e com folga de 0,000001 no outro.
from pandea.ddf import TOLERANCIA, _folga_e_alvo

# O quanto o phi pode recuar na segunda fase, em tentativas crescentes. Ver
# _segunda_fase.
RECUOS_DO_PHI = (0.0, 1e-9, 1e-8, 1e-7, TOLERANCIA)


def resolver_bcc(dados, retornos, config):
    """
    Resolve o BCC para todas as unidades e devolve tudo o que a PL sabe.

    Uso interno: é o que `core.calcular` chama pelo dicionário RESOLVEDORES. O
    `retornos` chega sempre "VRS", porque o contrato não admite BCC em CRS, e
    fica na assinatura porque é a assinatura comum a todos os resolvedores.

    Devolve uma lista de registros, um por unidade e na ordem delas:

        {
            "dmu":      o nome da unidade,
            "indice_eficiencia":
                        1/phi, entre 0 e 1, ou None se não resolveu,
            "situacao": "eficiente", "ineficiente" ou o recado do solver,
            "lambdas":  {nome da unidade de referência: λ}, só os maiores
                        que zero,
            "folgas":   {"inputs": [...], "bons": [...], "ruins": []},
            "alvos":    {"inputs": [...], "bons": [...], "ruins": []},
        }

    A gaveta "ruins" sai sempre vazia: enquanto o tratamento do indesejável não
    existir, o BCC não recebe coluna indesejável.
    """
    if config.orientacao != "outputs":
        raise NotImplementedError(
            "O BCC orientado a inputs ainda não está implementado. "
            "Por enquanto, use a orientação a outputs."
        )

    if len(dados.outputs_indesejaveis.columns) > 0:
        raise NotImplementedError(
            "O tratamento de output indesejável no BCC ainda não está "
            "implementado.\n"
            "Por enquanto há duas saídas: usar a DDF, que trata o indesejável "
            "na própria formulação, ou marcar essa coluna como input."
        )

    X = dados.inputs.to_numpy(dtype=float)
    Y = dados.outputs_bons.to_numpy(dtype=float)
    nomes = list(dados.nomes_dmus)
    nomes_ins = list(dados.inputs.columns)
    nomes_bons = list(dados.outputs_bons.columns)
    K, n_ins, n_bons = len(nomes), X.shape[1], Y.shape[1]

    # O BCC é VRS por definição, e é isso que permite a translação de negativos
    # sem mudar a fronteira. O alvo volta à escala da planilha aqui, como na DDF.
    transladadas = getattr(dados, "variaveis_transladadas", {}) or {}

    def desfazer_translacao(valores, nomes_colunas):
        return [
            v - transladadas[nome] if nome in transladadas else v
            for v, nome in zip(valores, nomes_colunas)
        ]

    registros = []

    for o in range(K):
        valor_phi, situacao, lambdas_da_primeira = _primeira_fase(X, Y, K, o)

        if valor_phi is None:
            registros.append({
                "dmu": nomes[o],
                "indice_eficiencia": None,
                "situacao": situacao,
                "lambdas": {},
                "folgas": {"inputs": [None] * n_ins, "bons": [None] * n_bons, "ruins": []},
                "alvos": {"inputs": [None] * n_ins, "bons": [None] * n_bons, "ruins": []},
            })
            continue

        # Se a segunda fase não fechar, ficam os lambdas da primeira, sem folga
        # maximizada. É a informação menos boa, mas é verdadeira.
        detalhe = _segunda_fase(X, Y, K, o, valor_phi)
        if detalhe is None:
            lambdas_z, phi_do_alvo = lambdas_da_primeira, valor_phi
        else:
            lambdas_z, phi_do_alvo = detalhe

        # O alvo é a mistura das referências; a folga é a distância entre onde
        # o phi sozinho levaria a unidade e onde essa mistura está. Os inputs
        # não se movem radialmente na orientação a outputs: só a folga os move.
        alvos_ins, folgas_ins = [], []
        for i in range(n_ins):
            alvo = sum(lambdas_z[k] * X[k, i] for k in range(K))
            folga, alvo = _folga_e_alvo(X[o, i], alvo, folga_positiva_quando_alvo_maior=False)
            alvos_ins.append(alvo)
            folgas_ins.append(folga)

        alvos_bons, folgas_bons = [], []
        for r in range(n_bons):
            alvo = sum(lambdas_z[k] * Y[k, r] for k in range(K))
            folga, alvo = _folga_e_alvo(
                phi_do_alvo * Y[o, r], alvo, folga_positiva_quando_alvo_maior=True
            )
            alvos_bons.append(alvo)
            folgas_bons.append(folga)

        registros.append({
            "dmu": nomes[o],
            "indice_eficiencia": 1.0 / valor_phi,
            "situacao": situacao,
            "lambdas": {
                nomes[k]: float(lambdas_z[k]) for k in range(K) if lambdas_z[k] > TOLERANCIA
            },
            "folgas": {
                "inputs": [float(v) for v in folgas_ins],
                "bons": [float(v) for v in folgas_bons],
                "ruins": [],
            },
            "alvos": {
                "inputs": desfazer_translacao(alvos_ins, nomes_ins),
                "bons": desfazer_translacao(alvos_bons, nomes_bons),
                "ruins": [],
            },
        })

    return registros


def _primeira_fase(X, Y, K, o):
    """
    O maior phi que a mistura de referências alcança. Uso interno.

    Devolve (phi, situacao, lambdas). Os lambdas desta fase servem de reserva
    se a segunda falhar. Sem o solver fechar, phi é None, a situação é o recado
    dele e os lambdas vêm vazios.
    """
    prob = pulp.LpProblem("BCC_outputs", pulp.LpMaximize)
    phi = pulp.LpVariable("phi", lowBound=1)
    z = [pulp.LpVariable(f"z_{k}", lowBound=0) for k in range(K)]

    prob += phi

    # O phi tem piso 1 porque a própria unidade está entre as referências: com
    # lambda 1 nela e zero nas outras, todas as restrições fecham com phi = 1.
    for i in range(X.shape[1]):
        prob += pulp.lpSum(z[k] * X[k, i] for k in range(K)) <= X[o, i]
    for r in range(Y.shape[1]):
        prob += pulp.lpSum(z[k] * Y[k, r] for k in range(K)) >= phi * Y[o, r]
    prob += pulp.lpSum(z) == 1

    prob.solve(pulp.PULP_CBC_CMD(msg=0))

    estado = pulp.LpStatus[prob.status]
    if estado != "Optimal":
        return None, f"não resolvido ({estado})", []

    valor_phi = float(phi.value())
    # Um phi praticamente 1 significa unidade na fronteira.
    if valor_phi - 1 < TOLERANCIA:
        valor_phi, situacao = 1.0, "eficiente"
    else:
        situacao = "ineficiente"

    return valor_phi, situacao, [float(v.value() or 0.0) for v in z]


def _segunda_fase(X, Y, K, o, valor_phi):
    """
    Com o phi já alcançado, a mistura de referências de maior folga.

    Uso interno. Devolve (lambdas, phi_usado), ou None se o solver não fechar.

    Existe pelo mesmo motivo da segunda fase da DDF: quando há mais de uma
    mistura que alcança o mesmo phi, a primeira fase devolve qualquer uma, e a
    folga e os lambdas que saem junto dependeriam da escolha do solver. Os
    lambdas desta fase são os que a tela mostra como benchmark.

    Cravado no valor exato, o phi pode deixar a PL sem saída por um fio de
    tolerância do solver, como na DDF. Aqui isso acontece muito mais: em quase
    um terço das unidades das IES. Por isso o recuo cresce aos poucos, de 1e-9
    até a tolerância, em vez de saltar direto para ela. Recuo grande demais
    abre espaço para uma mistura um pouco diferente, e com 1e-6 de uma vez
    apareciam referências de lambda 0,0006 que o SIAD não lista. O alvo vem do
    phi recuado, para que a folga não saia negativa por causa da diferença.
    """
    for recuo in RECUOS_DO_PHI:
        prob = pulp.LpProblem("BCC_folgas", pulp.LpMaximize)
        phi = pulp.LpVariable("phi", lowBound=valor_phi - recuo)
        z = [pulp.LpVariable(f"z_{k}", lowBound=0) for k in range(K)]
        folga_ins = [pulp.LpVariable(f"si_{i}", lowBound=0) for i in range(X.shape[1])]
        folga_bons = [pulp.LpVariable(f"sb_{r}", lowBound=0) for r in range(Y.shape[1])]

        # A soma junta unidades diferentes e só serve para desempatar, como na
        # DDF: o número da soma em si não quer dizer nada.
        prob += pulp.lpSum(folga_ins) + pulp.lpSum(folga_bons)

        for i in range(X.shape[1]):
            prob += pulp.lpSum(z[k] * X[k, i] for k in range(K)) + folga_ins[i] == X[o, i]
        for r in range(Y.shape[1]):
            prob += pulp.lpSum(z[k] * Y[k, r] for k in range(K)) - folga_bons[r] == phi * Y[o, r]
        prob += pulp.lpSum(z) == 1

        prob.solve(pulp.PULP_CBC_CMD(msg=0))
        if pulp.LpStatus[prob.status] == "Optimal":
            return [float(v.value() or 0.0) for v in z], float(phi.value())

    return None
