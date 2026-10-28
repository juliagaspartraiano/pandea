"""
test_orientacao_e_negativos.py: as regras da orientação e dos valores negativos

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_orientacao_e_negativos.py

O que ele confere, em duas frases. Primeira: a DDF pode ser orientada a
qualquer combinação de variáveis, e a direção de sempre continua dando o
número de sempre. Segunda: variável negativa não entra na direção, e modelo
que só existe em CRS não roda com ela. As duas são da reunião de 21/09/2026.
A terceira, de 27/10/2026, está no fim: o modelo radial não se orienta ao lado
da variável transladada.

Por que ele existe. As duas regras vieram da Profa. Lidia em 21/09/2026, e as
duas são recusas. Recusa é o tipo de comportamento que se perde sem ninguém
notar: ninguém repara que o sistema parou de bloquear, porque o cálculo passa
a sair normalmente, só que errado. Os gabaritos não pegam isso, porque
gabarito confere número de cálculo que aconteceu.

O que NÃO está aqui: o número da DDF orientada a outras variáveis. Ele não tem
gabarito de fonte externa, e inventar um agora a partir do próprio motor seria
guardar como verdade o que o motor faz hoje. O que se confere de uma
orientação sem gabarito é propriedade, que é a mesma regra escrita na
`gabaritos/README.md` para a orientação a inputs do BCC.

Como rodar:

    .venv\\Scripts\\activate
    pytest
"""

from pathlib import Path

import pandas as pd
import pytest

from pandea.contrato import ConfiguracaoDEA
from pandea.core import calcular
from pandea.io import ler_dados
from pandea.utils import (
    classificar_variaveis,
    colunas_com_negativos,
    conferir_modelo_diante_da_translacao,
    direcao_efetiva,
    lados_transladados,
    limpar_nomes_colunas,
    motivo_da_orientacao_diante_da_translacao,
    motivo_do_bloqueio_por_negativos,
)


RAIZ = Path(__file__).resolve().parent.parent
BASE = RAIZ / "data" / "DMUs_Inputs_Outputs.xlsx"

COLUNA_ID = "DMU"
INPUTS = ["Custos operacionais ($)", "Tempo de parada (dias)"]
OUTPUTS_BONS = ["Quantidade de barris produzidos"]
OUTPUTS_INDESEJAVEIS = ["Quantidade de gás queimado (mmscf)"]

TOLERANCIA = 1e-9


@pytest.fixture(scope="module")
def tabela():
    """A base de navios lida uma vez só, e reaproveitada pelos testes."""
    return limpar_nomes_colunas(ler_dados(BASE))


@pytest.fixture(scope="module")
def tabela_com_negativo(tabela):
    """
    A mesma base, com uma coluna de lucro que tem prejuízo em algumas unidades.

    A base de navios não tem valor negativo, e é por isso que a translação
    nunca ficou ativa no projeto. Para conferir uma regra sobre negativos é
    preciso ter um, e ele é acrescentado aqui em vez de virar mais um arquivo
    em `data/`: é dado inventado, e dado inventado não deve ficar num lugar de
    onde alguém possa carregá-lo achando que é real.
    """
    com_negativo = tabela.copy()
    com_negativo["Lucro"] = [linha - 5 for linha in range(len(com_negativo))]
    return com_negativo


def configurar(**mudancas):
    """A configuração da base de navios, com o que o teste quiser trocar."""
    base = dict(
        coluna_id=COLUNA_ID,
        inputs=INPUTS,
        outputs_bons=OUTPUTS_BONS,
        outputs_indesejaveis=OUTPUTS_INDESEJAVEIS,
        modelo="ddf",
        tipo_retorno="VRS",
    )
    base.update(mudancas)
    return ConfiguracaoDEA(**base)


def classificar(tabela, **mudancas):
    """O pacote de dados da base de navios, com o que o teste quiser trocar."""
    base = dict(
        coluna_id=COLUNA_ID,
        inputs=INPUTS,
        outputs_bons=OUTPUTS_BONS,
        outputs_indesejaveis=OUTPUTS_INDESEJAVEIS,
    )
    base.update(mudancas)
    return classificar_variaveis(tabela, **base)


# ===========================================================================
# A direção de sempre continua dando o número de sempre
# ===========================================================================

def test_direcao_classica_escrita_a_mao_reproduz_a_padrao(tabela):
    """
    Marcar todos os outputs na tela dá o mesmo que não marcar nada.

    É a conferência que sustenta o padrão da tela. Ela começa com todos os
    outputs marcados, e o gabarito dos 23 navios foi gerado sem lista nenhuma.
    Se os dois caminhos divergissem, a tela estaria calculando uma coisa e o
    gabarito guardando outra.
    """
    padrao = calcular(tabela, configurar())
    a_mao = calcular(
        tabela,
        configurar(variaveis_orientadas=OUTPUTS_BONS + OUTPUTS_INDESEJAVEIS),
    )

    junto = padrao.indices.merge(
        a_mao.indices, on=COLUNA_ID, suffixes=("_padrao", "_a_mao")
    )
    diferenca = (
        junto["indice_eficiencia_padrao"] - junto["indice_eficiencia_a_mao"]
    ).abs()

    assert len(junto) == len(padrao.indices)
    assert diferenca.max() == 0, (
        "a direção clássica escrita à mão devolveu índice diferente do padrão"
    )


def test_a_fronteira_nao_muda_com_a_orientacao(tabela):
    """
    Quem está na fronteira é o mesmo, oriente-se a que variável for.

    É propriedade, e não número: a orientação escolhe a direção do movimento
    até a fronteira, e não a fronteira. Uma mudança de orientação que mexesse
    no conjunto de eficientes seria erro de formulação, e esta é a conferência
    que pega isso sem depender de gabarito externo.
    """
    direcoes = [
        None,
        OUTPUTS_BONS,
        [INPUTS[0]],
        [INPUTS[0]] + OUTPUTS_BONS,
        INPUTS + OUTPUTS_BONS + OUTPUTS_INDESEJAVEIS,
    ]

    eficientes = []
    for direcao in direcoes:
        resultado = calcular(tabela, configurar(variaveis_orientadas=direcao))
        eficientes.append(
            set(resultado.indices.loc[resultado.indices["eficiente"], COLUNA_ID])
        )

    assert all(conjunto == eficientes[0] for conjunto in eficientes), (
        "o conjunto de unidades eficientes mudou com a orientação, e não devia"
    )


def test_direcao_maior_nao_aumenta_o_beta(tabela):
    """
    Acrescentar variável à direção não aumenta o beta de ninguém.

    Também é propriedade. O beta é o quanto a unidade melhora em TODAS as
    variáveis orientadas ao mesmo tempo; acrescentar uma exige melhorar
    naquela também, o que só pode apertar o que é alcançável. Uma direção
    maior que desse beta maior seria restrição escrita ao contrário.
    """
    menor = calcular(tabela, configurar(variaveis_orientadas=OUTPUTS_BONS))
    maior = calcular(
        tabela,
        configurar(variaveis_orientadas=OUTPUTS_BONS + OUTPUTS_INDESEJAVEIS),
    )

    junto = menor.indices.merge(
        maior.indices, on=COLUNA_ID, suffixes=("_menor", "_maior")
    )
    piorou = junto[
        junto["indice_eficiencia_maior"]
        > junto["indice_eficiencia_menor"] + TOLERANCIA
    ]

    assert piorou.empty, (
        f"{len(piorou)} unidades ficaram com beta MAIOR ao receber mais uma "
        f"variável na direção:\n{piorou}"
    )


def test_a_configuracao_guarda_a_direcao_usada(tabela_com_negativo):
    """
    O resultado diz a que variáveis o cálculo foi orientado de verdade.

    Mesma regra do tipo de retorno, de 16/09: o que fica guardado é o que
    produziu o número. Com um output transladado, a direção padrão deixa de
    incluí-lo, e um resultado que continuasse dizendo "todos os outputs"
    descreveria um cálculo que não aconteceu. Quem lê o arquivo baixado três
    meses depois não tem como desconfiar.
    """
    resultado = calcular(
        tabela_com_negativo,
        configurar(outputs_bons=OUTPUTS_BONS + ["Lucro"]),
    )

    assert resultado.configuracao.variaveis_orientadas is not None
    assert "Lucro" not in resultado.configuracao.variaveis_orientadas
    assert "Lucro" not in resultado.configuracao.descricao_da_orientacao()
    assert "Lucro" in resultado.configuracao.outputs_bons


# ===========================================================================
# O que a configuração recusa antes de existir
# ===========================================================================

def test_orientacao_vazia_e_recusada():
    """Sem variável na direção não há em que medir a melhoria."""
    with pytest.raises(ValueError, match="vazia"):
        configurar(variaveis_orientadas=[])


def test_orientar_a_coluna_que_nao_e_variavel_e_recusado():
    """
    Coluna ignorada e coluna identificadora não entram na direção.

    Na base de navios, "Ano" e "Navio" não são variável nenhuma. Orientar a
    elas é pedir melhoria numa coisa que o modelo não mede.
    """
    with pytest.raises(ValueError, match="não são variáveis deste problema"):
        configurar(variaveis_orientadas=["Ano"])


def test_variavel_repetida_na_orientacao_e_recusada():
    """Cada variável entra na direção uma vez só."""
    with pytest.raises(ValueError, match="mais de uma vez"):
        configurar(variaveis_orientadas=OUTPUTS_BONS * 2)


def test_modelo_radial_nao_se_orienta_por_variavel():
    """
    O BCC e o CCR escolhem um lado inteiro, e não variáveis soltas.

    A regra de 21/09 é da DDF. Deixar um modelo radial aceitar a lista em
    silêncio seria guardar na configuração uma escolha que a formulação dele
    não usa.
    """
    with pytest.raises(ValueError, match="não se orienta a variáveis"):
        configurar(
            modelo="bcc",
            tipo_retorno="VRS",
            orientacao="outputs",
            outputs_indesejaveis=[],
            variaveis_orientadas=OUTPUTS_BONS,
        )


# ===========================================================================
# As duas regras da translação
# ===========================================================================

def test_a_base_de_navios_nao_tem_negativo(tabela):
    """
    O ponto de partida das outras conferências.

    Se um dia a base passar a ter negativo, os testes acima mudam de
    significado sem mudar de texto, e é melhor descobrir por aqui.
    """
    variaveis = INPUTS + OUTPUTS_BONS + OUTPUTS_INDESEJAVEIS
    assert colunas_com_negativos(tabela, variaveis) == []


def test_modelo_so_de_crs_e_bloqueado_por_variavel_negativa(tabela_com_negativo):
    """
    A regra 1, que é a resposta à pergunta aberta desde 16/09/2026.

    O CCR existe apenas em CRS e a translação exige VRS. A recusa acontece na
    entrada, e a mensagem diz por que e para onde ir, em vez de o cálculo
    parar no meio falando de tipo de retorno.
    """
    dados = classificar(
        tabela_com_negativo, outputs_bons=OUTPUTS_BONS + ["Lucro"]
    )
    assert "Lucro" in dados.variaveis_transladadas

    config = configurar(
        modelo="ccr",
        tipo_retorno="CRS",
        orientacao="inputs",
        outputs_bons=OUTPUTS_BONS + ["Lucro"],
        outputs_indesejaveis=[],
    )

    with pytest.raises(ValueError) as erro:
        conferir_modelo_diante_da_translacao(dados, config)

    mensagem = str(erro.value)
    assert "CCR" in mensagem
    assert "Lucro" in mensagem
    assert "VRS" in mensagem
    # A instrução pede que a recusa indique outro modelo, e não só recuse.
    assert "DDF" in mensagem


def test_modelo_que_aceita_vrs_nao_e_bloqueado(tabela_com_negativo):
    """
    O BCC passa com a mesma tabela, e a DDF também.

    A regra é sobre o modelo não admitir VRS, e não sobre haver negativo.
    Bloquear os três seria transformar uma restrição de um modelo em uma
    restrição do sistema.
    """
    dados = classificar(
        tabela_com_negativo, outputs_bons=OUTPUTS_BONS + ["Lucro"]
    )

    for modelo in ("bcc", "ddf"):
        assert motivo_do_bloqueio_por_negativos(modelo, ["Lucro"]) is None

    conferir_modelo_diante_da_translacao(dados, configurar(
        outputs_bons=OUTPUTS_BONS + ["Lucro"]
    ))


def test_nao_se_orienta_a_variavel_transladada(tabela_com_negativo):
    """
    A regra 2. Pedida à mão, a variável transladada é erro.

    Corrigir por baixo do pano seria calcular uma direção diferente da que a
    pessoa pediu, e devolver o número como se fosse o pedido.
    """
    dados = classificar(
        tabela_com_negativo, outputs_bons=OUTPUTS_BONS + ["Lucro"]
    )

    with pytest.raises(ValueError, match="Lucro"):
        direcao_efetiva(dados, ["Lucro"])

    with pytest.raises(ValueError, match="Lucro"):
        direcao_efetiva(dados, OUTPUTS_BONS + ["Lucro"])


def test_a_direcao_padrao_deixa_a_transladada_de_fora(tabela_com_negativo):
    """
    Na direção padrão, a transladada sai em silêncio.

    É o que o motor sempre fez, desde a regra de 27/06/2026, e é o que o
    aviso da translação já conta a quem está lendo. O que mudou em 21/09 foi a
    escolha à mão, e não este caminho.
    """
    dados = classificar(
        tabela_com_negativo, outputs_bons=OUTPUTS_BONS + ["Lucro"]
    )
    direcao = direcao_efetiva(dados, None)

    assert "Lucro" not in direcao
    assert direcao == OUTPUTS_BONS + OUTPUTS_INDESEJAVEIS


def test_direcao_que_fica_vazia_e_recusada(tabela_com_negativo):
    """
    Todos os outputs transladados: não sobra direção, e o cálculo recusa.

    Sem nenhuma variável recebendo (1 ± beta), o beta desaparece das
    restrições e a programação linear fica ilimitada. Ela devolveria um número
    grande e sem sentido em vez de recusar, e esse é o pior jeito de errar.
    """
    com_dois_negativos = tabela_com_negativo.copy()
    com_dois_negativos["Emissao com credito"] = [
        linha - 3 for linha in range(len(com_dois_negativos))
    ]

    dados = classificar_variaveis(
        com_dois_negativos,
        coluna_id=COLUNA_ID,
        inputs=INPUTS,
        outputs_bons=["Lucro"],
        outputs_indesejaveis=["Emissao com credito"],
    )

    with pytest.raises(ValueError, match="Não sobrou nenhuma variável"):
        direcao_efetiva(dados, None)


# ===========================================================================
# A terceira regra, de 27/10/2026: o radial não se orienta ao lado da
# variável transladada
# ===========================================================================
# Profa. Lidia, pelo WhatsApp: "translação no BCC não pode orientar a essa
# variável". O BCC orientado a inputs não muda com a translação dos outputs, e
# o orientado a outputs não muda com a dos inputs; o lado da orientação é o
# que fica proibido. As contas aqui são do BCC, porque o CCR já é bloqueado
# por qualquer negativo, pela regra 1.

@pytest.fixture(scope="module")
def tabela_com_gas_negativo(tabela):
    """
    A base de navios com o gás deslocado para baixo, para ter negativo.

    O gás vai de 32,93 a 1.000; tirando 100, sete unidades ficam negativas. É
    o caso do output indesejável transladado, que é o da pergunta de 27/10.
    """
    com_negativo = tabela.copy()
    com_negativo[OUTPUTS_INDESEJAVEIS[0]] = com_negativo[OUTPUTS_INDESEJAVEIS[0]] - 100
    return com_negativo


def test_bcc_com_output_transladado_nao_se_orienta_a_outputs(tabela_com_negativo):
    """Output transladado: a orientação a outputs é recusada, e a mensagem diz para ir a inputs."""
    config = configurar(
        modelo="bcc",
        orientacao="outputs",
        outputs_bons=OUTPUTS_BONS + ["Lucro"],
        outputs_indesejaveis=[],
    )

    with pytest.raises(ValueError) as erro:
        calcular(tabela_com_negativo, config)

    mensagem = str(erro.value)
    assert "Lucro" in mensagem
    assert "orientado a outputs" in mensagem
    assert "orientação a inputs" in mensagem


def test_bcc_com_output_transladado_calcula_a_inputs(tabela_com_negativo):
    """O mesmo problema, orientado a inputs, calcula: a regra proíbe um lado, e não o modelo."""
    config = configurar(
        modelo="bcc",
        orientacao="inputs",
        outputs_bons=OUTPUTS_BONS + ["Lucro"],
        outputs_indesejaveis=[],
    )

    resultado = calcular(tabela_com_negativo, config)

    assert len(resultado.indices) == len(tabela_com_negativo)


def test_bcc_com_input_transladado_nao_se_orienta_a_inputs(tabela_com_negativo):
    """Input transladado: o simétrico. A inputs recusa, a outputs calcula."""
    recusada = configurar(
        modelo="bcc",
        orientacao="inputs",
        inputs=INPUTS + ["Lucro"],
        outputs_indesejaveis=[],
    )
    with pytest.raises(ValueError, match="orientação a outputs"):
        calcular(tabela_com_negativo, recusada)

    aceita = configurar(
        modelo="bcc",
        orientacao="outputs",
        inputs=INPUTS + ["Lucro"],
        outputs_indesejaveis=[],
    )
    calcular(tabela_com_negativo, aceita)


def test_gas_transladado_com_tratamento_input_conta_como_input(tabela_com_gas_negativo):
    """
    O indesejável com o tratamento "input" entra do lado dos inputs.

    É ali que ele pesa na PL, então é esse o lado que a regra olha: com o gás
    transladado, a orientação a inputs é recusada e a a outputs calcula.
    """
    dados = classificar(tabela_com_gas_negativo)
    assert OUTPUTS_INDESEJAVEIS[0] in dados.variaveis_transladadas

    recusada = configurar(modelo="bcc", orientacao="inputs", tratamento_indesejavel="input")
    with pytest.raises(ValueError, match="orientação a outputs"):
        calcular(tabela_com_gas_negativo, recusada)

    aceita = configurar(modelo="bcc", orientacao="outputs", tratamento_indesejavel="input")
    calcular(tabela_com_gas_negativo, aceita)


def test_lado_do_indesejavel_depende_do_tratamento():
    """Sem tratamento, ou com o inverso (que recusa negativo antes), o indesejável não entra na conta."""
    gas = OUTPUTS_INDESEJAVEIS[0]
    for tratamento, esperado in (
        ("input", {"inputs": [gas], "outputs": []}),
        ("inverso", {"inputs": [], "outputs": []}),
        (None, {"inputs": [], "outputs": []}),
    ):
        lados = lados_transladados(
            [gas], INPUTS, OUTPUTS_BONS, OUTPUTS_INDESEJAVEIS, tratamento
        )
        assert lados == esperado, tratamento


def test_transladadas_dos_dois_lados_mandam_para_a_ddf():
    """Um input e um output transladados: nenhuma orientação serve, e a mensagem indica a DDF."""
    lados = {"inputs": ["Prejuizo"], "outputs": ["Lucro"]}
    for orientacao in ("inputs", "outputs"):
        motivo = motivo_da_orientacao_diante_da_translacao("bcc", orientacao, lados)
        assert motivo is not None
        assert "DDF" in motivo
        assert "Prejuizo" in motivo and "Lucro" in motivo


def test_a_ddf_nao_passa_pela_terceira_regra():
    """A DDF se orienta por variável e tem a regra 2; esta não se aplica a ela."""
    lados = {"inputs": ["Prejuizo"], "outputs": ["Lucro"]}
    assert motivo_da_orientacao_diante_da_translacao("ddf", "simultanea", lados) is None
