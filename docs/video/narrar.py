"""
Gera os áudios da narração do vídeo "Como usar".

Lê as falas numeradas de docs/video/narracao/ROTEIRO.md e grava cada uma num
arquivo com o número dela (01.mp3, 02.mp3, ...) na mesma pasta. A voz é a
Thalita, uma voz sintética da Microsoft em português do Brasil, um pouco mais
lenta que o normal. Julia escolheu essa voz em 01/12/2026, ouvindo amostras de
três vozes.

Para trocar uma fala por uma gravação de verdade, basta pôr o arquivo no lugar
do mp3 com o mesmo número. Para gerar de novo só algumas falas:

    video-env\\Scripts\\pip install edge-tts
    video-env\\Scripts\\python -X utf8 docs\\video\\narrar.py 03 17

Sem números, gera todas. Depois é preciso gravar o vídeo de novo (gravar.py),
porque cada tela fica parada o tempo que a fala dela dura.
"""

import asyncio
import re
import sys
from pathlib import Path

import edge_tts

PASTA = Path(__file__).resolve().parent / "narracao"
VOZ = "pt-BR-ThalitaMultilingualNeural"
VELOCIDADE = "-5%"

# Palavras que a voz lê errado escritas do jeito que se fala. Só vale para o
# áudio: a legenda do vídeo e o ROTEIRO.md continuam com a grafia normal.
PRONUNCIA = {
    "PANDEA": "Pandéa",  # sem isso a voz diz "Pandia"; Julia escolheu esta grafia em 02/12/2026
}


def falas():
    texto = (PASTA / "ROTEIRO.md").read_text(encoding="utf-8")
    return dict(re.findall(r"^\*\*(\d{2})\.\*\* (.+)$", texto, flags=re.M))


async def gerar(numero, fala):
    for escrito, falado in PRONUNCIA.items():
        fala = re.sub(rf"\b{re.escape(escrito)}\b", falado, fala)
    await edge_tts.Communicate(fala, VOZ, rate=VELOCIDADE).save(str(PASTA / f"{numero}.mp3"))
    print(numero, fala)


async def main():
    todas = falas()
    pedidas = sys.argv[1:] or sorted(todas)
    for numero in pedidas:
        await gerar(numero, todas[numero])


if __name__ == "__main__":
    asyncio.run(main())
