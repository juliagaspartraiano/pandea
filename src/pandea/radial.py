"""
radial.py: o cálculo dos dois modelos radiais, o BCC e o CCR

Este arquivo faz parte da BIBLIOTECA (o núcleo do sistema).
Lugar definitivo dele no projeto: src/pandea/radial.py

Responsabilidade desta camada: resolver o BCC e o CCR, e nada além disso. Não
lê arquivos, não desenha gráficos e não sabe que existe uma tela. Recebe os
dados já preparados (o pacote DadosDDF, que apesar do nome serve aos três
modelos) e devolve os registros no formato de `docs/modelo-novo.md`.

O BCC entrou em 25/09/2026, na T3 da quinzena 4, num arquivo chamado `bcc.py`.
O CCR entrou em 09/10/2026, na T2 da quinzena 5, e o arquivo passou a se
chamar `radial.py`, por decisão de Julia: os dois modelos são a mesma PL com
uma linha de diferença, e o tratamento do output indesejável, que vem a seguir
na mesma quinzena, também é comum aos dois. Cada um entrou pela porta que a
quinzena 3 deixou pronta: uma linha em `core.RESOLVEDORES` e outra em
`contrato.MODELOS_IMPLEMENTADOS`, sem que `calcular` fosse reescrito.

O modelo do envelope, para cada unidade "o", nas duas orientações:

    ORIENTAÇÃO A OUTPUTS                    ORIENTAÇÃO A INPUTS
    max  phi                                min  theta
    s.a. soma_k λ_k x_ik <= x_io            s.a. soma_k λ_k x_ik <= theta x_io
         soma_k λ_k y_rk >= phi y_ro             soma_k λ_k y_rk >= y_ro
         soma_k λ_k = 1     (só no BCC)          soma_k λ_k = 1     (só no BCC)
         λ_k >= 0                                λ_k >= 0
    índice = 1/phi                          índice = theta

A linha da soma dos lambdas é a CONVEXIDADE: com ela é o BCC, em retornos
variáveis (VRS); sem ela é o CCR, em retornos constantes (CRS). É a única
diferença entre os dois, e no código ela é o parâmetro `convexo`. Nas duas
orientações há uma segunda fase: com o fator cravado, a maior soma de folgas.

O ÍNDICE GUARDADO VAI DE 0 A 1, e 1 é eficiente, nas duas orientações: 1/phi a
outputs, na convenção do SIAD, e theta a inputs. É o que o contrato promete em
`INDICE_MENOR_E_MELHOR` e em `ResultadoDEA.como_ler_o_indice`. No BCC o índice
muda com a orientação, porque a fronteira é a mesma mas a direção do movimento
até ela não é. No CCR não muda: em CRS, theta é exatamente 1/phi. Nos dois, o
conjunto de eficientes é o mesmo nas duas orientações.

O código chama os dois de FATOR RADIAL: o número que multiplica o lado que se
move. A outputs ele é o phi, maior ou igual a 1; a inputs é o theta, menor ou
igual a 1. Os limites valem nos dois modelos, porque a própria unidade com λ
igual a 1 é sempre uma solução possível.

O tratamento do output indesejável entrou na T4 e na T5 da quinzena 5, em
09/10/2026: o "input" e o "inverso", os dois descritos em `_resolver_radial`.

As conferências: o BCC orientado a outputs contra quatro casos publicados, e o
CCR contra os 69 cursos de Freitas Alves (2016), todos calculados no SIAD em
trabalhos orientados pela Profa. Lidia. O BCC orientado a inputs não tem caso
publicado, e é conferido por propriedade; o CCR orientado a inputs é conferido
pelo mesmo número publicado, porque em CRS o índice não muda com a orientação.
Ver `gabaritos/README.md`, `tests/test_fonte_bcc.py` e `tests/test_fonte_ccr.py`.
"""

import pandas as pd
import pulp     # "PuLP": ferramenta que resolve programação linear (otimização)

# A tolerância e o fechamento de folga são os da DDF, importados em vez de
# copiados: o que conta como "zero" precisa ser o mesmo nos dois modelos, senão
# a mesma unidade apareceria eficiente num e com folga de 0,000001 no outro.
from pandea.ddf import TOLERANCIA, _folga_e_alvo
from pandea.utils import motivo_sem_tratamento_do_indesejavel

# O quanto o fator radial pode recuar na segunda fase, em tentativas
# crescentes. Ver _segunda_fase.
RECUOS_DO_FATOR = (0.0, 1e-9, 1e-8, 1e-7, TOLERANCIA)


def resolver_bcc(dados, retornos, config):
    """
    Resolve o BCC para todas as unidades e devolve tudo o que a PL sabe.

    Uso interno: é o que `core.calcular` chama pelo dicionário RESOLVEDORES. O
    `retornos` chega sempre "VRS", porque o contrato não admite BCC em CRS, e
    fica na assinatura porque é a assinatura comum a todos os resolvedores.

    O registro devolvido está descrito em `_resolver_radial`.
    """
    return _resolver_radial(dados, config, convexo=True)


def resolver_ccr(dados, retornos, config):
    """
    Resolve o CCR para todas as unidades e devolve tudo o que a PL sabe.

    Uso interno, como `resolver_bcc`. O `retornos` chega sempre "CRS", porque o
    contrato não admite CCR em VRS. Também não chega aqui CCR com variável
    transladada: `utils.conferir_modelo_diante_da_translacao` recusa antes,
    porque a translação exige VRS.

    O registro devolvido está descrito em `_resolver_radial`.
    """
    return _resolver_radial(dados, config, convexo=False)


def _resolver_radial(dados, config, convexo):
    """
    A PL comum aos dois modelos radiais, para todas as unidades.

    Uso interno. `convexo` diz se a linha soma λ = 1 entra: True no BCC, False
    no CCR.

    Devolve uma lista de registros, um por unidade e na ordem delas:

        {
            "dmu":      o nome da unidade,
            "indice_eficiencia":
                        entre 0 e 1, ou None se não resolveu: 1/phi a
                        outputs, theta a inputs,
            "situacao": "eficiente", "ineficiente" ou o recado do solver,
            "lambdas":  {nome da unidade de referência: λ}, só os maiores
                        que zero,
            "folgas":   {"inputs": [...], "bons": [...], "ruins": []},
            "alvos":    {"inputs": [...], "bons": [...], "ruins": []},
        }

    A gaveta "ruins" traz folga e alvo das colunas indesejáveis, na escala da
    planilha, e sai vazia quando não há nenhuma.

    O TRATAMENTO "input" (T4 da quinzena 5, 09/10/2026): a coluna indesejável
    entra na PL junto com os inputs, e é minimizada com eles. Ela continua
    sendo indesejável para a tela e para a exportação; só a PL a trata como
    input. Por isso a folga e o alvo dela voltam na gaveta "ruins", com o
    sinal de folga de input: positiva quando o alvo é menor que o observado,
    que é também o sinal que a DDF usa para o indesejável.

    O TRATAMENTO "inverso" (T5 da quinzena 5, 09/10/2026): a coluna vira 1/b e
    entra na PL como output desejável, depois dos outputs bons. Zero e
    negativo são recusados antes, em `utils.conferir_inverso_possivel`. O alvo
    volta à escala da planilha desinvertido, 1 dividido pelo alvo de 1/b, e a
    folga é medida nessa mesma escala: a distância entre onde o fator radial
    sozinho levaria b e o alvo, positiva quando o alvo é menor. Multiplicar a
    coluna por uma constante, como o 1000/b de Saboia Junior (2020), não muda
    o índice radial. O motor usa média(b)/b, pelo motivo escrito no código,
    e quem lê o resultado não vê a constante: alvo e folga voltam em b.
    """
    a_outputs = config.orientacao == "outputs"

    # Só chega aqui quem escolheu um tratamento, porque o contrato recusa
    # modelo radial com indesejável sem escolha. O que esta conferência pega é
    # o tratamento escolhido que ainda não calcula. A tela avisa antes, com a
    # mesma frase.
    nomes_ruins = list(dados.outputs_indesejaveis.columns)
    motivo = motivo_sem_tratamento_do_indesejavel(
        config.modelo, nomes_ruins, config.tratamento_indesejavel
    )
    if motivo is not None:
        raise NotImplementedError(motivo)

    # As colunas indesejáveis vão para o fim de uma das duas matrizes: a dos
    # inputs, no tratamento "input", ou a dos outputs, como 1/b, no "inverso".
    # Daqui até o registro, a PL não sabe a diferença.
    inverso = config.tratamento_indesejavel == "inverso"
    nomes_ins = list(dados.inputs.columns)
    if inverso:
        # A coluna entra como média(b)/b, e não como 1/b. O índice radial não
        # muda quando uma coluna é multiplicada por uma constante, então os
        # dois dão o mesmo número na teoria; na conta não dão. Com devoluções
        # entre 50 e 170, 1/b fica perto de 0,007, a tolerância do solver
        # (perto de 1e-7) passa a pesar, e a volta para a escala da planilha
        # amplia o erro: no varejo de Saboia Junior (2020) apareciam folgas
        # negativas de 0,002 e alvos 0,011 longe da fonte. Com a média, a
        # coluna fica perto de 1. É provável que seja pelo mesmo motivo que o
        # trabalho usou 1000/b.
        escala_inverso = dados.outputs_indesejaveis.mean().to_numpy(dtype=float)
        X = dados.inputs.to_numpy(dtype=float)
        Y = pd.concat(
            [dados.outputs_bons, escala_inverso / dados.outputs_indesejaveis], axis=1
        ).to_numpy(dtype=float)
    else:
        X = pd.concat(
            [dados.inputs, dados.outputs_indesejaveis], axis=1
        ).to_numpy(dtype=float)
        Y = dados.outputs_bons.to_numpy(dtype=float)
    nomes = list(dados.nomes_dmus)
    nomes_bons = list(dados.outputs_bons.columns)
    K, n_ins, n_bons, n_ruins = len(nomes), len(nomes_ins), len(nomes_bons), len(nomes_ruins)

    # O BCC é VRS por definição, e é isso que permite a translação de negativos
    # sem mudar a fronteira. O alvo volta à escala da planilha aqui, como na DDF.
    # No CCR o dicionário chega sempre vazio: CCR com variável transladada é
    # recusado antes, no passo 3 do `calcular`.
    transladadas = getattr(dados, "variaveis_transladadas", {}) or {}

    def desfazer_translacao(valores, nomes_colunas):
        return [
            v - transladadas[nome] if nome in transladadas else v
            for v, nome in zip(valores, nomes_colunas)
        ]

    registros = []

    for o in range(K):
        fator, situacao, lambdas_da_primeira = _primeira_fase(
            X, Y, K, o, a_outputs, convexo
        )

        if fator is None:
            registros.append({
                "dmu": nomes[o],
                "indice_eficiencia": None,
                "situacao": situacao,
                "lambdas": {},
                "folgas": {
                    "inputs": [None] * n_ins, "bons": [None] * n_bons, "ruins": [None] * n_ruins,
                },
                "alvos": {
                    "inputs": [None] * n_ins, "bons": [None] * n_bons, "ruins": [None] * n_ruins,
                },
            })
            continue

        # Se a segunda fase não fechar, ficam os lambdas da primeira, sem folga
        # maximizada. É a informação menos boa, mas é verdadeira.
        detalhe = _segunda_fase(X, Y, K, o, a_outputs, convexo, fator)
        if detalhe is None:
            lambdas_z, fator_do_alvo = lambdas_da_primeira, fator
        else:
            lambdas_z, fator_do_alvo = detalhe

        # O alvo é a mistura das referências; a folga é a distância entre onde
        # o fator radial sozinho levaria a unidade e onde essa mistura está. O
        # lado que não é o da orientação não se move radialmente: só a folga
        # o move.
        fator_ins = 1.0 if a_outputs else fator_do_alvo
        fator_bons = fator_do_alvo if a_outputs else 1.0

        # Percorre a matriz inteira, inputs e indesejáveis; a separação é feita
        # no registro.
        alvos_ins, folgas_ins = [], []
        for i in range(X.shape[1]):
            alvo = sum(lambdas_z[k] * X[k, i] for k in range(K))
            folga, alvo = _folga_e_alvo(
                fator_ins * X[o, i], alvo, folga_positiva_quando_alvo_maior=False
            )
            alvos_ins.append(alvo)
            folgas_ins.append(folga)

        alvos_bons, folgas_bons = [], []
        for r in range(Y.shape[1]):
            alvo = sum(lambdas_z[k] * Y[k, r] for k in range(K))
            folga, alvo = _folga_e_alvo(
                fator_bons * Y[o, r], alvo, folga_positiva_quando_alvo_maior=True
            )
            alvos_bons.append(alvo)
            folgas_bons.append(folga)

        # As colunas indesejáveis saem do fim da matriz em que entraram. No
        # "inverso", a conta é refeita na escala da planilha: o alvo de b é a
        # escala dividida pelo alvo de escala/b, e o fator radial, que
        # multiplica escala/b, divide b.
        if inverso:
            alvos_ruins, folgas_ruins = [], []
            for j in range(n_ruins):
                coluna = n_bons + j
                alvo_inverso = sum(lambdas_z[k] * Y[k, coluna] for k in range(K))
                c = escala_inverso[j]
                folga, alvo = _folga_e_alvo(
                    c / (fator_bons * Y[o, coluna]), c / alvo_inverso,
                    folga_positiva_quando_alvo_maior=False,
                )
                alvos_ruins.append(alvo)
                folgas_ruins.append(folga)
        else:
            alvos_ruins = desfazer_translacao(alvos_ins[n_ins:], nomes_ruins)
            folgas_ruins = folgas_ins[n_ins:]

        registros.append({
            "dmu": nomes[o],
            "indice_eficiencia": 1.0 / fator if a_outputs else fator,
            "situacao": situacao,
            "lambdas": {
                nomes[k]: float(lambdas_z[k]) for k in range(K) if lambdas_z[k] > TOLERANCIA
            },
            "folgas": {
                "inputs": [float(v) for v in folgas_ins[:n_ins]],
                "bons": [float(v) for v in folgas_bons[:n_bons]],
                "ruins": [float(v) for v in folgas_ruins],
            },
            "alvos": {
                "inputs": desfazer_translacao(alvos_ins[:n_ins], nomes_ins),
                "bons": desfazer_translacao(alvos_bons[:n_bons], nomes_bons),
                "ruins": [float(v) for v in alvos_ruins],
            },
        })

    return registros


def _primeira_fase(X, Y, K, o, a_outputs, convexo):
    """
    O fator radial ótimo: o maior phi a outputs, o menor theta a inputs.

    Uso interno. Devolve (fator, situacao, lambdas). Os lambdas desta fase
    servem de reserva se a segunda falhar. Sem o solver fechar, o fator é None,
    a situação é o recado dele e os lambdas vêm vazios.
    """
    # O fator vale 1 quando a própria unidade é a referência: com lambda 1
    # nela e zero nas outras, todas as restrições fecham. Daí o piso de 1 no
    # phi e o teto de 1 no theta.
    if a_outputs:
        prob = pulp.LpProblem("radial_outputs", pulp.LpMaximize)
        fator = pulp.LpVariable("fator", lowBound=1)
    else:
        prob = pulp.LpProblem("radial_inputs", pulp.LpMinimize)
        fator = pulp.LpVariable("fator", lowBound=0, upBound=1)
    z = [pulp.LpVariable(f"z_{k}", lowBound=0) for k in range(K)]

    prob += fator

    fator_ins = 1 if a_outputs else fator
    fator_bons = fator if a_outputs else 1
    for i in range(X.shape[1]):
        prob += pulp.lpSum(z[k] * X[k, i] for k in range(K)) <= fator_ins * X[o, i]
    for r in range(Y.shape[1]):
        prob += pulp.lpSum(z[k] * Y[k, r] for k in range(K)) >= fator_bons * Y[o, r]
    # A convexidade: com ela é o BCC, sem ela é o CCR.
    if convexo:
        prob += pulp.lpSum(z) == 1

    prob.solve(pulp.PULP_CBC_CMD(msg=0))

    estado = pulp.LpStatus[prob.status]
    if estado != "Optimal":
        return None, f"não resolvido ({estado})", []

    valor = float(fator.value())
    # Um fator praticamente 1 significa unidade na fronteira.
    if abs(valor - 1) < TOLERANCIA:
        valor, situacao = 1.0, "eficiente"
    else:
        situacao = "ineficiente"

    return valor, situacao, [float(v.value() or 0.0) for v in z]


def _segunda_fase(X, Y, K, o, a_outputs, convexo, valor):
    """
    Com o fator radial já alcançado, a mistura de referências de maior folga.

    Uso interno. Devolve (lambdas, fator_usado), ou None se o solver não fechar.

    Existe pelo mesmo motivo da segunda fase da DDF: quando há mais de uma
    mistura que alcança o mesmo fator, a primeira fase devolve qualquer uma, e
    a folga e os lambdas que saem junto dependeriam da escolha do solver. Os
    lambdas desta fase são os que a tela mostra como benchmark.

    Cravado no valor exato, o fator pode deixar a PL sem saída por um fio de
    tolerância do solver, como na DDF. No BCC isso acontece muito mais: em
    quase um terço das unidades das IES. Por isso o recuo cresce aos poucos, de 1e-9
    até a tolerância, em vez de saltar direto para ela. Recuo grande demais
    abre espaço para uma mistura um pouco diferente, e com 1e-6 de uma vez
    apareciam referências de lambda 0,0006 que o SIAD não lista. O alvo vem do
    fator recuado, para que a folga não saia negativa por causa da diferença.

    Recuar é ir para o lado mais fácil: o phi desce, o theta sobe.
    """
    for recuo in RECUOS_DO_FATOR:
        prob = pulp.LpProblem("radial_folgas", pulp.LpMaximize)
        if a_outputs:
            fator = pulp.LpVariable("fator", lowBound=valor - recuo)
        else:
            fator = pulp.LpVariable("fator", lowBound=0, upBound=valor + recuo)
        z = [pulp.LpVariable(f"z_{k}", lowBound=0) for k in range(K)]
        folga_ins = [pulp.LpVariable(f"si_{i}", lowBound=0) for i in range(X.shape[1])]
        folga_bons = [pulp.LpVariable(f"sb_{r}", lowBound=0) for r in range(Y.shape[1])]

        # A soma junta unidades diferentes e só serve para desempatar, como na
        # DDF: o número da soma em si não quer dizer nada.
        prob += pulp.lpSum(folga_ins) + pulp.lpSum(folga_bons)

        fator_ins = 1 if a_outputs else fator
        fator_bons = fator if a_outputs else 1
        for i in range(X.shape[1]):
            prob += (
                pulp.lpSum(z[k] * X[k, i] for k in range(K)) + folga_ins[i]
                == fator_ins * X[o, i]
            )
        for r in range(Y.shape[1]):
            prob += (
                pulp.lpSum(z[k] * Y[k, r] for k in range(K)) - folga_bons[r]
                == fator_bons * Y[o, r]
            )
        if convexo:
            prob += pulp.lpSum(z) == 1

        prob.solve(pulp.PULP_CBC_CMD(msg=0))
        if pulp.LpStatus[prob.status] == "Optimal":
            return [float(v.value() or 0.0) for v in z], float(fator.value())

    return None
