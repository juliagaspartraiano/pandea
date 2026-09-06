"""Desenho da marca do PANDEA, e o gerador dos arquivos dela.

**Por que existe este arquivo.** A marca sai em cinco tamanhos e dois formatos, e
manter o mesmo desenho copiado em sete lugares é como as versoes comecam a
divergir. Aqui a geometria e escrita uma vez; o SVG e o PNG sao duas leituras
dela.

**Como usar.** Mexeu no desenho, roda daqui:

    python app/marca/marca.py

e todos os arquivos da pasta sao regravados de uma vez.

**Uma ressalva sobre o bloco horizontal.** Ele leva o nome em texto de verdade,
e nao em curva, entao depende da serifada estar instalada em quem abre. Isso e
proposital: texto continua sendo texto, da para copiar e para ler em leitor de
tela. Para grafica, ou para qualquer lugar que nao tenha Georgia, gerar um PNG
a partir dele numa maquina que tenha.

O porque de cada escolha esta em LEIA-ME.md, ao lado.
"""

from pathlib import Path

# ---------------------------------------------------------------- as cores
#
# Fixas, e nao tokens do tema. E o que faz a cara do panda continuar clara no
# modo escuro. Sao as unicas cores do projeto que nao acompanham o tema, e o
# motivo esta no LEIA-ME.

PAPEL = "#F7FAFC"  # a cara, a barriga do olho, a linha em volta da orelha
TINTA = "#101E2B"  # a mancha, a orelha, a pata, o focinho
BAMBU = "#B07C22"  # o caule, que e a fronteira
NO = "#F0E4CB"     # os nos do caule, que sao os vertices da fronteira


# ------------------------------------------------------------- a geometria
#
# Tudo num quadrado de 100 por 100. O caule passa do quadro de proposito, nas
# duas pontas: a fronteira continua para fora da moldura.

# A mancha do olho, em quatro curvas cubicas. Comeca e termina no mesmo ponto.
GOTA = (
    (43.6, 27.4),
    [
        ((47.8, 29.6), (48.4, 36.4), (46.2, 42.0)),
        ((44.0, 47.6), (39.0, 50.4), (35.2, 48.2)),
        ((31.6, 46.2), (31.0, 40.4), (33.0, 34.8)),
        ((34.9, 29.6), (39.4, 25.2), (43.6, 27.4)),
    ],
)

# A mesma mancha, engordada. Em 16 px a curva fina desaparece na grade de pixels.
GOTA_16 = (
    (43.8, 26.6),
    [
        ((48.4, 29.0), (49.2, 36.4), (46.8, 42.4)),
        ((44.4, 48.4), (38.8, 51.4), (34.6, 49.0)),
        ((30.8, 46.8), (30.2, 40.4), (32.4, 34.4)),
        ((34.4, 28.8), (39.2, 24.2), (43.8, 26.6)),
    ],
)

CAULE = [(5, 79), (37, 64), (69, 53), (97, 48)]

# Os dois quadros.
#
# `CHEIO` e o desenho como ele foi aprovado, com folga em volta: e o que entra
# na pagina, onde o espaco em volta quem da e o layout.
#
# `ICONE` e o mesmo desenho mais perto. Numa aba de navegador o quadrado tem
# 16 px e nao ha layout nenhum: a folga do quadro cheio come um quarto da
# largura e a cabeca vira um borrao cinza. O recorte nao muda uma curva, so
# aproxima. O caule continua saindo pelos dois lados, que e o ponto dele.
CHEIO = (0, 0, 100, 100)
ICONE = (12, 3, 78, 78)


def espelhar_ponto(p):
    """Reflete um ponto no eixo vertical do quadro."""
    return (100 - p[0], p[1])


def espelhar_gota(gota):
    inicio, segmentos = gota
    return (
        espelhar_ponto(inicio),
        [tuple(espelhar_ponto(p) for p in seg) for seg in segmentos],
    )


def desenho(variante="cheia"):
    """As formas da marca, na ordem em que sao pintadas.

    Tres variantes, e a diferenca entre elas e o que **sai**, nao o que muda:
    quanto menor o tamanho, menos detalhe cabe. Reduzir a versao cheia para
    16 px empasta o brilho do olho com a pupila e fecha a boca num borrao.
    """
    cheia = variante == "cheia"
    media = variante == "media"
    pequena = variante == "pequena"

    if pequena:
        orelha_r, orelha_linha = 11.4, 2.6
        orelhas = [(30, 18.5), (70, 18.5)]
        cabeca_rx, cabeca_ry, cabeca_linha = 24.0, 21.0, 4.0
        gota = GOTA_16
        olho_r = 5.6
        olho = (40.6, 35.2)
        caule_w, no_w = 15.0, 0  # sem nos: em 16 px eles viram sujeira
        nos = []
        pata_r, pata_linha = 9.0, 3.2
    elif media:
        orelha_r, orelha_linha = 10.4, 2.8
        orelhas = [(31, 19), (69, 19)]
        cabeca_rx, cabeca_ry, cabeca_linha = 23.5, 20.5, 4.4
        gota = GOTA
        olho_r = 4.5
        olho = (41, 35.6)
        caule_w, no_w = 13.5, 2.8
        nos = [((34.1, 57.8), (39.9, 70.2)), ((66.8, 46.6), (71.2, 59.4))]
        pata_r, pata_linha = 8.4, 2.6
    else:
        orelha_r, orelha_linha = 10.0, 2.4
        orelhas = [(31, 19), (69, 19)]
        cabeca_rx, cabeca_ry, cabeca_linha = 23.5, 20.5, 3.6
        gota = GOTA
        olho_r = 4.3
        olho = (41, 35.6)
        caule_w, no_w = 12.5, 2.4
        nos = [((34.1, 57.8), (39.9, 70.2)), ((66.8, 46.6), (71.2, 59.4))]
        pata_r, pata_linha = 8.0, 2.2

    ops = []

    # 1. As orelhas, atras da cabeca. A linha clara em volta nao e enfeite: sem
    #    ela, tinta sobre fundo escuro some e o bicho fica sem orelha.
    for cx, cy in orelhas:
        ops.append(("circulo_linha", cx, cy, orelha_r, TINTA, PAPEL, orelha_linha))

    # 2. A cabeca.
    ops.append(
        ("elipse_linha", 50, 36, cabeca_rx, cabeca_ry, PAPEL, TINTA, cabeca_linha)
    )

    # 3. As duas manchas, a segunda espelhada da primeira.
    ops.append(("caminho", gota, TINTA))
    ops.append(("caminho", espelhar_gota(gota), TINTA))

    # 4. Os olhos. A pupila e o brilho caem antes do focinho porque em tamanho
    #    pequeno eles sao os primeiros a empastar.
    ops.append(("circulo", olho[0], olho[1], olho_r, PAPEL))
    ops.append(("circulo", 100 - olho[0], olho[1], olho_r, PAPEL))
    if cheia or media:
        pupila_r = 2.4 if cheia else 2.5
        ops.append(("circulo", 41.6, 36.3, pupila_r, TINTA))
        ops.append(("circulo", 58.4, 36.3, pupila_r, TINTA))
    if cheia:
        ops.append(("circulo", 40.8, 35.5, 1.1, PAPEL))
        ops.append(("circulo", 57.6, 35.5, 1.1, PAPEL))

    # 5. Focinho e boca.
    if cheia:
        ops.append(("elipse", 50, 45, 3.6, 2.7, TINTA))
        ops.append(("curva", (50, 47.7), (48.4, 51.7), (44.8, 50.1), TINTA, 2.2))
        ops.append(("curva", (50, 47.7), (51.6, 51.7), (55.2, 50.1), TINTA, 2.2))
    elif media:
        ops.append(("elipse", 50, 45, 3.8, 2.9, TINTA))

    # 6. O caule, por cima da cabeca: o panda espia por tras dele.
    ops.append(("traco", CAULE, BAMBU, caule_w))

    # 7. Os nos, que caem exatamente nos vertices da fronteira.
    for a, b in nos:
        ops.append(("traco", [a, b], NO, no_w))

    # 8. As patas, apoiadas no caule. Em 16 px elas saem: sao dois borroes
    #    escuros do tamanho das manchas do olho, e a cara perde a disputa.
    patas = [] if pequena else [(34, 60), (66, 48.8)]
    for cx, cy in patas:
        ops.append(("circulo_linha", cx, cy, pata_r, TINTA, PAPEL, pata_linha))
    if cheia:
        for cx, cy in patas:
            for dx in (-2.6, 0, 2.6):
                topo = cy - (3.0 if dx else 3.6)
                ops.append(
                    ("traco", [(cx + dx, topo + 0.6), (cx + dx, topo - 2.0)], PAPEL, 1.5)
                )

    return ops


# --------------------------------------------------------------- saida SVG


def _d_do_caminho(gota):
    inicio, segmentos = gota
    partes = [f"M{inicio[0]:g} {inicio[1]:g}"]
    for c1, c2, p in segmentos:
        partes.append(f"C{c1[0]:g} {c1[1]:g} {c2[0]:g} {c2[1]:g} {p[0]:g} {p[1]:g}")
    return " ".join(partes) + " Z"


DESCRICAO = (
    "PANDEA: panda apoiado num bambu inclinado, que e a fronteira de eficiencia"
)


def _elementos(variante, recuo="  "):
    linhas = []
    for op in desenho(variante):
        tipo = op[0]
        if tipo == "circulo":
            _, cx, cy, r, cor = op
            linhas.append(f'{recuo}<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{cor}"/>')
        elif tipo == "circulo_linha":
            _, cx, cy, r, cor, cor_linha, w = op
            linhas.append(
                f'{recuo}<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{cor}" '
                f'stroke="{cor_linha}" stroke-width="{w:g}"/>'
            )
        elif tipo == "elipse":
            _, cx, cy, rx, ry, cor = op
            linhas.append(
                f'{recuo}<ellipse cx="{cx:g}" cy="{cy:g}" rx="{rx:g}" ry="{ry:g}" fill="{cor}"/>'
            )
        elif tipo == "elipse_linha":
            _, cx, cy, rx, ry, cor, cor_linha, w = op
            linhas.append(
                f'{recuo}<ellipse cx="{cx:g}" cy="{cy:g}" rx="{rx:g}" ry="{ry:g}" '
                f'fill="{cor}" stroke="{cor_linha}" stroke-width="{w:g}"/>'
            )
        elif tipo == "caminho":
            _, gota, cor = op
            linhas.append(f'{recuo}<path d="{_d_do_caminho(gota)}" fill="{cor}"/>')
        elif tipo == "traco":
            _, pontos, cor, w = op
            d = "M" + " L".join(f"{x:g} {y:g}" for x, y in pontos)
            linhas.append(
                f'{recuo}<path d="{d}" fill="none" stroke="{cor}" stroke-width="{w:g}" '
                'stroke-linecap="round" stroke-linejoin="round"/>'
            )
        elif tipo == "curva":
            _, p0, c, p1, cor, w = op
            d = f"M{p0[0]:g} {p0[1]:g} Q{c[0]:g} {c[1]:g} {p1[0]:g} {p1[1]:g}"
            linhas.append(
                f'{recuo}<path d="{d}" fill="none" stroke="{cor}" stroke-width="{w:g}" '
                'stroke-linecap="round"/>'
            )
    return linhas


def para_svg(variante="cheia", quadro=CHEIO):
    """O simbolo sozinho, num arquivo."""
    x0, y0, w, h = quadro
    corpo = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="{x0:g} {y0:g} {w:g} {h:g}" width="{w:g}" height="{h:g}" '
        f'role="img" aria-label="{DESCRICAO}">',
        *_elementos(variante),
        "</svg>",
    ]
    return "\n".join(corpo) + "\n"


SERIFADA = "Georgia, 'Iowan Old Style', 'Palatino Linotype', 'Times New Roman', serif"
SEM_SERIFA = (
    "'Segoe UI Variable Text', 'Segoe UI', system-ui, -apple-system, "
    "'Helvetica Neue', Arial, sans-serif"
)


def para_horizontal(cor_nome=TINTA, cor_apoio="#657892"):
    """O bloco horizontal: simbolo, nome e a sigla por extenso.

    O simbolo entra como um SVG dentro do outro, com o recorte de icone. E o
    jeito de reaproveitar o mesmo desenho sem reposicionar forma por forma.

    A serifada e a mesma reservada ao nome PANDEA na tela, e so a ele: e o que
    faz o nome parecer assinatura em vez de mais um titulo.
    """
    x0, y0, w, h = ICONE
    corpo = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 372 96" '
        'width="372" height="96" role="img" '
        f'aria-label="PANDEA, Plataforma Aberta de Analise DEA. {DESCRICAO}">',
        f'  <svg x="0" y="10" width="76" height="76" '
        f'viewBox="{x0:g} {y0:g} {w:g} {h:g}">',
        *_elementos("cheia", recuo="    "),
        "  </svg>",
        f'  <text x="96" y="46" font-family="{SERIFADA}" font-size="40" '
        f'font-weight="700" letter-spacing="0.6" fill="{cor_nome}">PANDEA</text>',
        f'  <rect x="96" y="57" width="30" height="2.4" rx="1.2" fill="{BAMBU}"/>',
        f'  <text x="96" y="79" font-family="{SEM_SERIFA}" font-size="11" '
        f'font-weight="700" letter-spacing="1.5" fill="{cor_apoio}">'
        "PLATAFORMA ABERTA DE ANÁLISE DEA</text>",
        "</svg>",
    ]
    return "\n".join(corpo) + "\n"


def para_topo():
    """O bloco compacto que vai acima do menu, no `st.logo` do Streamlit.

    Aquele slot tem **32 px de altura, no máximo**, e é isso que decide o que
    entra: cabem o bicho e o nome, e não cabe a sigla por extenso, que sairia
    com 4 px de altura. O por extenso continua abaixo do menu, em texto.

    **Por que este arquivo tem CSS dentro.** É o único da marca cuja cor
    depende do tema, porque o nome é tinta sobre a barra lateral, e a barra
    lateral troca de cor. Como o Streamlit mostra o logo dentro de uma tag
    `img`, nenhuma regra da página alcança o desenho: a única forma de ele
    saber em que modo está é trazer a própria consulta de mídia.

    Isso tem o limite que a seção 9 do docs/design.md já descreve: a consulta
    responde ao tema do **sistema**, e não ao que o usuário escolheu no menu do
    Streamlit. Quem forçar um tema contrário ao do seu sistema vê o nome na cor
    do outro modo. O desenho do panda não sofre disso, porque as cores dele são
    fixas.
    """
    x0, y0, w, h = ICONE
    corpo = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 176 44" '
        'width="176" height="44" role="img" '
        'aria-label="PANDEA, Plataforma Aberta de Analise DEA">',
        "  <style>",
        f"    .nome {{ fill: {TINTA}; }}",
        "    @media (prefers-color-scheme: dark) { .nome { fill: #E9EFF5; } }",
        "  </style>",
        f'  <svg x="0" y="0" width="44" height="44" '
        f'viewBox="{x0:g} {y0:g} {w:g} {h:g}">',
        *_elementos("cheia", recuo="    "),
        "  </svg>",
        f'  <text class="nome" x="54" y="31" font-family="{SERIFADA}" '
        'font-size="26" font-weight="700" letter-spacing="0.4">PANDEA</text>',
        "</svg>",
    ]
    return "\n".join(corpo) + "\n"


# --------------------------------------------------------------- saida PNG


def _cubica(p0, c1, c2, p3, n=64):
    pontos = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u**3 * p0[0] + 3 * u**2 * t * c1[0] + 3 * u * t**2 * c2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u**2 * t * c1[1] + 3 * u * t**2 * c2[1] + t**3 * p3[1]
        pontos.append((x, y))
    return pontos


def _quadratica(p0, c, p1, n=24):
    pontos = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u**2 * p0[0] + 2 * u * t * c[0] + t**2 * p1[0]
        y = u**2 * p0[1] + 2 * u * t * c[1] + t**2 * p1[1]
        pontos.append((x, y))
    return pontos


def _achatar(gota):
    inicio, segmentos = gota
    pontos, atual = [], inicio
    for c1, c2, p in segmentos:
        pontos.extend(_cubica(atual, c1, c2, p))
        atual = p
    return pontos


def para_png(caminho, lado, variante="cheia", quadro=ICONE):
    """Pinta a marca num PNG quadrado, com fundo transparente.

    Pinta grande e reduz depois (o `ss` abaixo), porque o Pillow nao suavisa
    borda sozinho: a escada so some se a reducao fizer a media dos pixels.
    """
    from PIL import Image, ImageDraw

    x0, y0, largura, _ = quadro
    ss = max(4, -(-1024 // lado))  # fator de ampliacao, minimo 4
    s = lado * ss
    k = s / largura

    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def cor(h):
        h = h.lstrip("#")
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)

    def p(x, y):
        """Do quadrado de 100 para o pixel, ja descontando o recorte."""
        return ((x - x0) * k, (y - y0) * k)

    def elipse(cx, cy, rx, ry, c):
        d.ellipse([*p(cx - rx, cy - ry), *p(cx + rx, cy + ry)], fill=cor(c))

    def traco(pontos, c, w):
        px = [p(x, y) for x, y in pontos]
        if len(px) > 1:
            d.line(px, fill=cor(c), width=max(1, round(w * k)), joint="curve")
        raio = w * k / 2
        for x, y in (px[0], px[-1]):  # as pontas arredondadas
            d.ellipse([x - raio, y - raio, x + raio, y + raio], fill=cor(c))

    for op in desenho(variante):
        tipo = op[0]
        if tipo == "circulo":
            _, cx, cy, r, c = op
            elipse(cx, cy, r, r, c)
        elif tipo == "circulo_linha":
            # A linha do SVG e centrada no contorno: ela cobre de r-w/2 a r+w/2.
            _, cx, cy, r, c, c_linha, w = op
            elipse(cx, cy, r + w / 2, r + w / 2, c_linha)
            elipse(cx, cy, r - w / 2, r - w / 2, c)
        elif tipo == "elipse":
            _, cx, cy, rx, ry, c = op
            elipse(cx, cy, rx, ry, c)
        elif tipo == "elipse_linha":
            _, cx, cy, rx, ry, c, c_linha, w = op
            elipse(cx, cy, rx + w / 2, ry + w / 2, c_linha)
            elipse(cx, cy, rx - w / 2, ry - w / 2, c)
        elif tipo == "caminho":
            _, gota, c = op
            d.polygon([p(x, y) for x, y in _achatar(gota)], fill=cor(c))
        elif tipo == "traco":
            _, pontos, c, w = op
            traco(pontos, c, w)
        elif tipo == "curva":
            _, p0, cc, p1, c, w = op
            traco(_quadratica(p0, cc, p1), c, w)

    img.resize((lado, lado), Image.LANCZOS).save(caminho)


# ------------------------------------------------------------------ gerar

# Qual desenho serve a qual tamanho, e em qual quadro. Acima de 64 px cabe
# tudo; abaixo, o detalhe some antes de ajudar.
ARQUIVOS = [
    ("pandea-simbolo.svg", "cheia", CHEIO, None),
    ("pandea-icone.svg", "cheia", ICONE, None),
    ("pandea-512.png", "cheia", ICONE, 512),
    ("pandea-180.png", "cheia", ICONE, 180),
    ("pandea-32.png", "media", ICONE, 32),
    ("pandea-16.png", "pequena", ICONE, 16),
]

# O bloco com o nome sai em duas cores de texto, porque texto nao tem como
# ter contorno de socorro como a orelha tem: sobre fundo escuro, tinta some.
BLOCOS = [
    ("pandea-horizontal.svg", TINTA, "#657892"),
    ("pandea-horizontal-claro.svg", "#E9EFF5", "#8496AA"),
]


def main():
    aqui = Path(__file__).parent
    for nome, variante, quadro, lado in ARQUIVOS:
        destino = aqui / nome
        if lado is None:
            destino.write_text(para_svg(variante, quadro), encoding="utf-8")
        else:
            para_png(destino, lado, variante, quadro)
        print(f"gravado: {nome}")
    for nome, cor_nome, cor_apoio in BLOCOS:
        (aqui / nome).write_text(
            para_horizontal(cor_nome, cor_apoio), encoding="utf-8"
        )
        print(f"gravado: {nome}")
    (aqui / "pandea-topo.svg").write_text(para_topo(), encoding="utf-8")
    print("gravado: pandea-topo.svg")


if __name__ == "__main__":
    main()
