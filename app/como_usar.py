"""
como_usar.py — a página "Como usar"
===================================

O roteiro da planilha ao resultado, para quem não programa, partindo do botão
"Abrir exemplo pronto". É a documentação de uso que o cronograma pede para a
quinzena 8. Julia decidiu em 09/11/2026 que ela fica dentro do site, e não num
arquivo do repositório, para não depender de o repositório abrir.

Fica em "Saiba mais", ao lado de "Sobre o projeto" e "Referências", porque não
é um passo da análise: é o caminho pelos passos.

**O texto não está escrito aqui.** Ele mora em `docs/como-usar.md`, pelo mesmo
motivo de `referencias.py`: mudar uma frase é escrever, não programar. O
"Manual de uso" da página inicial continua explicando o formato da planilha e
o que é cada tipo de coluna; este roteiro diz onde clicar e aponta para lá.

**As capturas de tela.** Decidido por Julia em 15/11/2026: uma por passo. No
arquivo, cada lugar de captura é um comentário `<!-- CAPTURA n: ... -->`. Se
existir `docs/capturas/como-usar-n.png`, a imagem entra ali; se não existir, o
comentário some e a página segue sem ela. Assim o texto pode ir para o site
antes das capturas, e cada captura entra só pondo o arquivo na pasta.

**O vídeo.** Decidido por Julia em 30/11/2026: o mesmo roteiro em vídeo, no
topo da página, guardado no repositório em `docs/video/como-usar.mp4`. Ele é
gravado pelo `docs/video/gravar.py`, que abre o site num navegador automático,
faz os passos com a base de exemplo e escreve as explicações por cima da tela.
Se a tela mudar, é só rodar o script de novo. Se o arquivo não existir, a
página segue sem o vídeo, como com as capturas.
"""

import re
from pathlib import Path

import streamlit as st

from app import estilo


PASTA_DOCS = Path(__file__).resolve().parent.parent / "docs"
CAMINHO_DO_ROTEIRO = PASTA_DOCS / "como-usar.md"
PASTA_DAS_CAPTURAS = PASTA_DOCS / "capturas"
CAMINHO_DO_VIDEO = PASTA_DOCS / "video" / "como-usar.mp4"

# Velocidades de reprodução oferecidas embaixo do vídeo (pedido da Julia em 02/12/2026).
VELOCIDADES = {"1x": 1.0, "1,25x": 1.25, "1,5x": 1.5, "2x": 2.0}

# Um lugar de captura no texto: <!-- CAPTURA 3: o que a imagem mostra -->
MARCA_DE_CAPTURA = re.compile(r"<!--\s*CAPTURA\s+(\d+)\s*:(.*?)-->", re.DOTALL)


def caminho_da_captura(numero):
    """Onde fica a imagem do lugar de captura `numero`."""
    return PASTA_DAS_CAPTURAS / f"como-usar-{numero}.png"


def pedacos_do_roteiro(texto):
    """
    Separa o roteiro em pedaços de texto e lugares de captura, na ordem.

    Devolve uma lista de ("texto", markdown) e ("captura", número, legenda).
    O título de nível 1 sai, porque o st.title da página já o dá.
    """
    linhas = texto.splitlines()
    if linhas and linhas[0].startswith("# "):
        linhas = linhas[1:]
    texto = "\n".join(linhas)

    pedacos = []
    inicio = 0
    for marca in MARCA_DE_CAPTURA.finditer(texto):
        antes = texto[inicio:marca.start()].strip()
        if antes:
            pedacos.append(("texto", antes))
        pedacos.append(("captura", int(marca.group(1)), marca.group(2).strip()))
        inicio = marca.end()
    resto = texto[inicio:].strip()
    if resto:
        pedacos.append(("texto", resto))
    return pedacos


def velocidade(escolha):
    """
    Aplica a velocidade escolhida ao vídeo da página. O st.video não tem essa opção,
    então um script pequeno muda a velocidade direto no player do navegador. Sem
    escolha (o botão pode ser desmarcado), o vídeo volta para 1x.
    """
    taxa = VELOCIDADES.get(escolha, 1.0)
    st.html(
        "<script>(() => { let tentativas = 0; const aplicar = () => {"
        " const videos = document.querySelectorAll('[data-testid=stVideo], video');"
        " if (!videos.length && tentativas++ < 50) { setTimeout(aplicar, 100); return; }"
        f" videos.forEach(v => {{ v.defaultPlaybackRate = {taxa}; v.playbackRate = {taxa}; }});"
        " }; aplicar(); })();</script>",
        unsafe_allow_javascript=True,
    )


def pagina_como_usar():
    """Monta a página "Como usar"."""
    estilo.olho("Saiba mais")
    st.title("Como usar")

    if CAMINHO_DO_VIDEO.exists():
        st.markdown("**O roteiro em vídeo.** Os mesmos cinco passos, feitos no site com a base "
                    "de exemplo. O vídeo é narrado, e as explicações também aparecem escritas na tela.")
        st.video(str(CAMINHO_DO_VIDEO))
        velocidade(st.segmented_control("Velocidade do vídeo", list(VELOCIDADES), default="1x",
                                        key="velocidade_do_video"))
        st.divider()

    try:
        texto = CAMINHO_DO_ROTEIRO.read_text(encoding="utf-8")
    except OSError:
        # Como em referencias.py: a falta do arquivo não pode virar erro vermelho.
        st.info("O roteiro não pôde ser carregado agora.", icon="📄")
        return

    for pedaco in pedacos_do_roteiro(texto):
        if pedaco[0] == "texto":
            st.markdown(pedaco[1])
        else:
            _, numero, legenda = pedaco
            imagem = caminho_da_captura(numero)
            if imagem.exists():
                # Dentro de uma moldura: sem ela, a captura de uma página do
                # site parece parte desta página, e a pessoa tenta clicar nela.
                with st.container(border=True):
                    st.image(str(imagem), caption=(legenda[:1].upper() + legenda[1:]) or None)
