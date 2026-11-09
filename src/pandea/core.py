"""
core.py: o caminho comum a todos os modelos

Este arquivo faz parte da BIBLIOTECA (o núcleo do sistema).
Lugar definitivo dele no projeto: src/pandea/core.py

Responsabilidade desta camada: receber o problema no formato do contrato,
preparar o que todo modelo precisa, chamar QUEM SABE calcular o modelo pedido e
devolver o resultado no formato do contrato.

**O cálculo da DDF não mora mais aqui.** Ele foi para `ddf.py` em 16/09/2026,
quando a quinzena 3 separou o que é comum aos três modelos do que é de um modelo
só. O que ficou neste arquivo vale para a DDF, para o BCC e para o CCR.

Dos cinco passos de `calcular`, quatro são comuns e um é costura:

    1. o motor sabe calcular o modelo pedido?      comum
    2. organizar as colunas por papel              comum
    3. as regras da translação, e o tipo de retorno  comum
    4. CALCULAR                                    é aqui que o modelo entra
    5. montar o ResultadoDEA                       comum

O passo 4 pergunta ao dicionário RESOLVEDORES quem resolve o modelo pedido. Um
modelo novo entra acrescentando uma linha lá, sem que `calcular` mude. O que um
resolvedor precisa entregar está escrito em `docs/modelo-novo.md`.

A porta única continua sendo `calcular(tabela, config)`, com a mesma assinatura
de sempre: quem chama não fica sabendo que alguma coisa mudou de lugar.
"""

from dataclasses import replace

import pandas as pd

from pandea.contrato import (
    MODELOS_IMPLEMENTADOS,
    NOME_DO_MODELO,
    REGRAS_DO_MODELO,
    ResultadoDEA,
)
from pandea.utils import (
    classificar_variaveis,
    conferir_inverso_possivel,
    conferir_modelo_diante_da_translacao,
    conferir_orientacao_diante_da_translacao,
    direcao_efetiva,
    tipo_de_retorno_efetivo,
)

# `calcular_ddf` é reexportado de propósito: os notebooks fazem
# `from pandea.core import calcular_ddf` desde julho, e a quinzena 3 prometeu
# que a assinatura de antes continuaria valendo.
from pandea.ddf import (calcular_ddf, eficiencia_do_beta,             # noqa: F401
                        formula_da_eficiencia, resolver_ddf)
from pandea.radial import resolver_bcc, resolver_ccr


# ===========================================================================
# QUEM RESOLVE CADA MODELO
# ===========================================================================
# A costura entre o caminho comum e o cálculo de um modelo só. Um dicionário, e
# não uma classe, porque os três modelos não compartilham estado: classe aqui
# seria estrutura sem conteúdo (decisão de 05/09/2026).
#
# O BCC entrou assim em 25/09/2026: uma linha aqui e outra em
# MODELOS_IMPLEMENTADOS, no contrato.py. O CCR entrou do mesmo jeito em
# 09/10/2026, e os dois moram em radial.py. A
# conferência logo abaixo existe para
# que essas duas listas não possam discordar em silêncio: se uma for mexida sem
# a outra, o programa não chega a rodar.

RESOLVEDORES = {
    "ddf": resolver_ddf,
    "bcc": resolver_bcc,
    "ccr": resolver_ccr,
}

if set(RESOLVEDORES) != set(MODELOS_IMPLEMENTADOS):
    raise RuntimeError(
        "Os modelos registrados em core.RESOLVEDORES e os declarados em "
        "contrato.MODELOS_IMPLEMENTADOS precisam ser os mesmos.\n"
        f"Registrados aqui: {sorted(RESOLVEDORES)}\n"
        f"Declarados lá:    {sorted(MODELOS_IMPLEMENTADOS)}"
    )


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
        eficiente nessa coluna, e a coluna "situacao" a chama de "fracamente
        eficiente" desde 05/10/2026.

    Erros:
        NotImplementedError quando o modelo pedido ainda não existe no motor.
        A ConfiguracaoDEA aceita "ccr" porque é um modelo legítimo e já
        está no cronograma; quem ainda não sabe calculá-lo é o motor, e é
        aqui que isso se diz, em vez de a tela ter de saber sozinha.

        ValueError quando a tabela tem variável negativa e o modelo pedido só
        existe com retornos constantes de escala, que é o caso do CCR. A
        translação que trata o negativo exige VRS, e as duas coisas não cabem
        juntas: a regra é da Profa. Lidia, de 21/09/2026, e a mensagem diz
        para qual modelo ir.

        ValueError quando a direção escolhida inclui variável transladada, que
        é a outra metade da mesma regra.

        ValueError quando o modelo radial é orientado ao lado de uma variável
        transladada, que é a terceira regra, de 27/10/2026.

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
            f"Por enquanto, calculam: "
            f"{', '.join(NOME_DO_MODELO[m] for m in MODELOS_IMPLEMENTADOS)}."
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

    # --- Passo 3: as regras da translação, e o tipo de retorno -------------
    # Primeiro a recusa, e só depois o ajuste. A ordem tem motivo: havendo
    # variável transladada e sendo o modelo de retornos constantes apenas, a
    # troca automática logo abaixo montaria um CCR em VRS, que é uma
    # combinação que o próprio contrato recusa, e o erro sairia falando de
    # tipo de retorno em vez de falar de valor negativo. Regra da Profa.
    # Lidia, 21/09/2026.
    conferir_modelo_diante_da_translacao(dados, config)

    # O tratamento "inverso" troca b por 1/b, e não existe com zero nem com
    # negativo na coluna. Recusa aqui, na entrada, pelo mesmo motivo da regra
    # acima: no meio da PL o erro sairia falando de divisão por zero.
    # Decisão de Julia em 09/10/2026, na T5 da quinzena 5.
    conferir_inverso_possivel(dados, config)

    # No radial, a orientação não pode ser o lado da variável transladada: ali
    # o índice multiplica a variável, e o resultado dependeria da constante
    # somada. Regra da Profa. Lidia, 27/10/2026.
    conferir_orientacao_diante_da_translacao(dados, config)

    # Havendo variável transladada, a translação exige VRS. Se o resultado
    # guardasse a configuração pedida em vez da usada, ele diria CRS tendo
    # sido calculado em VRS, e quem lesse o arquivo meses depois não teria
    # como desconfiar.
    retorno_usado, aviso = tipo_de_retorno_efetivo(dados, config.tipo_retorno)
    if aviso:
        avisos.append(aviso)
        config = replace(config, tipo_retorno=retorno_usado)

    # Havendo variável transladada dentro da direção padrão, ela sai: não
    # recebe melhoria. Quando isso acontece, a configuração guardada passa a
    # ser a direção USADA, pelo mesmo motivo do tipo de retorno logo acima. Um
    # resultado que dissesse "orientada a todos os outputs" tendo deixado um
    # deles parado descreveria um cálculo que não foi feito.
    if REGRAS_DO_MODELO[config.modelo]["orienta_variaveis"]:
        direcao = direcao_efetiva(dados, config.variaveis_orientadas)
        if config.variaveis_orientadas is None and direcao != (
            list(dados.outputs_bons.columns)
            + list(dados.outputs_indesejaveis.columns)
        ):
            config = replace(config, variaveis_orientadas=direcao)

    # --- Passo 4: calcular -------------------------------------------------
    # O resolvedor recebe a configuração inteira, e não só o tipo de retorno.
    # É o que a DDF precisa desde 21/09/2026, para saber a que variáveis foi
    # orientada, e é o que um modelo radial vai precisar para saber a
    # orientação e o tratamento do output indesejável.
    registros = RESOLVEDORES[config.modelo](dados, retorno_usado, config)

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
            "indice_eficiencia": r["indice_eficiencia"],
            "eficiente": r["situacao"] == "eficiente",
            "situacao": r["situacao"],
        }
        for r in registros
    ])

    # Na DDF o índice é o beta, e a eficiência entre 0 e 1 vem numa coluna ao
    # lado, logo depois dele. Pedido da Profa. Lidia em 23/10/2026. A
    # conversão depende da direção, e mora em `ddf.eficiencia_do_beta`.
    if config.modelo == "ddf":
        indices.insert(
            2,
            "eficiencia",
            [
                eficiencia_do_beta(r["indice_eficiencia"], dados,
                                   config.variaveis_orientadas)
                for r in registros
            ],
        )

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

    resultado = ResultadoDEA(
        indices=indices,
        configuracao=config,
        folgas=tabela_por_variavel("folgas"),
        benchmarks=benchmarks,
        alvos=tabela_por_variavel("alvos"),
        avisos=avisos,
        formula_da_eficiencia=(
            formula_da_eficiencia(dados, config.variaveis_orientadas)
            if config.modelo == "ddf" else None
        ),
    )

    # A situação das fracamente eficientes muda de nome desde 05/10/2026: a
    # contagem já as separava, e a tabela continuava dizendo só "eficiente".
    # A coluna "eficiente" fica verdadeira para elas, porque estão na fronteira
    # e é dela que a contagem parte.
    fracas = resultado.fracamente_eficientes()
    if fracas:
        resultado.indices.loc[
            resultado.indices[config.coluna_id].isin(fracas), "situacao"
        ] = "fracamente eficiente"

    return resultado
