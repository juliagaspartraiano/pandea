"""
app — a interface do PANDEA (a tela de navegador)
=================================================

Esta pasta guarda TUDO que é tela. Ela conhece a biblioteca de cálculo
(`src/pandea/`) e chama as funções de lá.

O contrário não vale: a biblioteca não sabe que esta pasta existe, e nenhum
arquivo de `src/pandea/` importa nada daqui. A separação é proposital e está
na seção 4 da proposta de IC. É o que permite trocar a interface no futuro
sem reescrever uma fórmula sequer, e é o que mantém os notebooks funcionando
sem depender do Streamlit.

    streamlit_app.py   → a porta de entrada, na raiz do projeto
    app/principal.py   → monta a tela
"""
