"""PANDEA — eficiência produtiva pelo modelo DDF (Directional Distance Function).

Este arquivo existe para dizer ao Python que a pasta `pandea` é uma biblioteca.
Ele fica praticamente vazio de propósito: o conteúdo está nos módulos.

    contrato → o que o cálculo recebe e o que devolve, igual para todo modelo
    io       → ler planilhas (CSV/Excel) e salvar resultados
    utils    → conferir e organizar as colunas, e a regra do tipo de retorno
    core     → o caminho comum a todos os modelos, e a porta única
    ddf      → o cálculo da DDF
    viz      → os gráficos

Uso típico, de dentro de um notebook:

    from pandea.io import ler_dados
    from pandea.utils import limpar_nomes_colunas, classificar_variaveis
    from pandea.core import calcular_ddf
    from pandea.viz import plotar_betas, plotar_fronteira

Há também uma porta única, `core.calcular`, que recebe o problema inteiro no
formato do `contrato` e devolve o resultado no mesmo formato:

    from pandea.contrato import ConfiguracaoDEA
    from pandea.core import calcular

    resultado = calcular(tabela, config)

É por ela que a tela de navegador entra. Um notebook pode usar as duas: as
chamadas passo a passo mostram o caminho, e a porta única é o caminho inteiro
de uma vez, com a mesma conferência valendo para os dois.
"""

__version__ = "0.1.0"
