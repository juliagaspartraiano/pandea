"""PANDEA — eficiência produtiva pelo modelo DDF (Directional Distance Function).

Este arquivo existe para dizer ao Python que a pasta `pandea` é uma biblioteca.
Ele fica praticamente vazio de propósito: o conteúdo está nos quatro módulos.

    io     → ler planilhas (CSV/Excel) e salvar resultados
    utils  → conferir e organizar as colunas
    core   → o cálculo do DDF
    viz    → os gráficos

Uso típico, de dentro de um notebook:

    from pandea.io import ler_dados
    from pandea.utils import limpar_nomes_colunas, classificar_variaveis
    from pandea.core import calcular_ddf
    from pandea.viz import plotar_betas, plotar_fronteira
"""

__version__ = "0.1.0"
