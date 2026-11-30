"""
Grava o vídeo da página "Como usar".

Abre o site num navegador sem janela, faz o roteiro de docs/como-usar.md com a
base de exemplo e grava a tela. Por cima do site entram três coisas: uma
legenda que explica o que está acontecendo, um destaque em volta da parte da
tela de que a legenda fala e um cursor que mostra onde se clica.

Ele não faz parte do site: só serve para refazer o vídeo quando a tela mudar.
Por isso as duas bibliotecas que ele usa (Playwright, que controla o
navegador, e imageio-ffmpeg, que converte o vídeo para MP4) ficam fora das
dependências do projeto, num ambiente separado.

Para refazer o vídeo:

    python -m venv video-env
    video-env\\Scripts\\pip install playwright imageio-ffmpeg
    video-env\\Scripts\\python -m playwright install chromium

    (em outro terminal, com o site rodando)
    streamlit run streamlit_app.py --server.port 8599

    video-env\\Scripts\\python -X utf8 docs\\video\\gravar.py http://localhost:8599 docs\\video\\como-usar.mp4

A gravação leva uns 10 minutos, porque o vídeo é gravado em tempo real.
O texto das legendas está na função `roteiro`, abaixo, e segue docs/como-usar.md.
"""

import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

LARGURA, ALTURA = 1280, 720

# ---------------------------------------------------------------------------
# O que vai por cima do site: legenda, destaque, cursor e cartões de título
# ---------------------------------------------------------------------------
CAMADA = r"""
() => {
  if (document.getElementById('tut-raiz')) return;
  const css = document.createElement('style');
  css.textContent = `
    header[data-testid=stHeader], [data-testid=stToolbar], [data-testid=stStatusWidget] { display:none !important; }
    #tut-raiz { position:fixed; inset:0; pointer-events:none; z-index:2147483000;
      font-family:"Source Sans Pro","Source Sans 3",system-ui,sans-serif; }
    #tut-destaque { position:fixed; border:3px solid #b07d1e; border-radius:12px; opacity:0;
      box-shadow:0 0 0 9999px rgba(15,27,45,.38); transition:all .55s ease; }
    #tut-legenda { position:fixed; left:300px; right:24px; bottom:20px; background:#0f1b2d;
      color:#fff; border-radius:12px; padding:16px 22px 18px; opacity:0; transform:translateY(12px);
      transition:opacity .35s ease, transform .35s ease; box-shadow:0 8px 24px rgba(0,0,0,.25); }
    #tut-legenda.visivel { opacity:1; transform:none; }
    #tut-olho { font-size:13px; letter-spacing:.12em; text-transform:uppercase; color:#e0b45c;
      font-weight:700; margin-bottom:6px; }
    #tut-texto { font-size:21px; line-height:1.4; }
    #tut-texto b { color:#f3d28f; font-weight:700; }
    #tut-cursor { position:fixed; left:640px; top:400px; width:28px; height:28px; opacity:0;
      transition:left .8s cubic-bezier(.4,0,.2,1), top .8s cubic-bezier(.4,0,.2,1), opacity .3s; }
    #tut-onda { position:fixed; width:20px; height:20px; border-radius:50%; border:3px solid #b07d1e;
      opacity:0; transform:translate(-50%,-50%) scale(.3); }
    #tut-onda.ativa { animation:tutonda .6s ease-out; }
    @keyframes tutonda { 0%{opacity:1; transform:translate(-50%,-50%) scale(.3)}
                         100%{opacity:0; transform:translate(-50%,-50%) scale(2.6)} }
    #tut-cartao { position:fixed; inset:0; background:#f4f6f9; display:flex; align-items:center;
      justify-content:center; opacity:0; transition:opacity .5s ease; }
    #tut-cartao.visivel { opacity:1; }
    #tut-cartao .caixa { max-width:880px; text-align:center; color:#0f1b2d; }
    #tut-cartao .olho { font-size:16px; letter-spacing:.16em; text-transform:uppercase; color:#8a6116;
      font-weight:700; }
    #tut-cartao h1 { font-family:Georgia,"Times New Roman",serif; font-size:52px; margin:14px 0 10px;
      font-weight:700; color:#0f1b2d; }
    #tut-cartao .regua { width:64px; height:3px; background:#b07d1e; margin:18px auto; }
    #tut-cartao p { font-size:23px; line-height:1.5; color:#33415c; margin:0; }
    #tut-cartao ol { text-align:left; display:inline-block; font-size:23px; line-height:1.7;
      color:#33415c; margin:6px 0 0; padding-left:30px; }
  `;
  document.head.appendChild(css);
  const raiz = document.createElement('div');
  raiz.id = 'tut-raiz';
  raiz.innerHTML = `
    <div id="tut-destaque"></div>
    <div id="tut-legenda"><div id="tut-olho"></div><div id="tut-texto"></div></div>
    <div id="tut-onda"></div>
    <svg id="tut-cursor" viewBox="0 0 24 24"><path d="M3 2l7.5 19 2.6-7.9L21 10.5z"
      fill="#0f1b2d" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>
    <div id="tut-cartao"><div class="caixa"></div></div>`;
  document.body.appendChild(raiz);
}
"""


class Tutorial:
    def __init__(self, pagina):
        self.pg = pagina
        self.olho = ""

    # -- a camada -----------------------------------------------------------
    def camada(self):
        self.pg.evaluate(CAMADA)

    def js(self, codigo, arg=None):
        self.camada()
        return self.pg.evaluate(codigo, arg)

    def espera(self, segundos):
        self.pg.wait_for_timeout(int(segundos * 1000))

    # -- legenda ------------------------------------------------------------
    def legenda(self, texto, segundos=None, olho=None):
        """Mostra a legenda e espera o tempo de leitura dela."""
        if olho is not None:
            self.olho = olho
        self.js("""([o, t]) => {
            const l = document.getElementById('tut-legenda');
            document.getElementById('tut-olho').textContent = o;
            document.getElementById('tut-texto').innerHTML = t;
            l.classList.add('visivel');
        }""", [self.olho, texto])
        if segundos is None:
            sem_marcas = texto.replace("<b>", "").replace("</b>", "")
            segundos = max(3.0, len(sem_marcas) / 19 + 1.0)
        self.espera(segundos)

    def sem_legenda(self):
        self.js("() => document.getElementById('tut-legenda').classList.remove('visivel')")

    # -- destaque -----------------------------------------------------------
    def ir_ate(self, alvo, bloco="center"):
        alvo.evaluate("(e, b) => e.scrollIntoView({behavior:'smooth', block:b})", bloco)
        self.espera(1.1)

    def destacar(self, *alvos, folga=8):
        caixas = [a.bounding_box() for a in alvos]
        x0 = min(c["x"] for c in caixas) - folga
        y0 = min(c["y"] for c in caixas) - folga
        x1 = max(c["x"] + c["width"] for c in caixas) + folga
        y1 = max(c["y"] + c["height"] for c in caixas) + folga
        self.js("""([x, y, w, h]) => {
            const d = document.getElementById('tut-destaque');
            Object.assign(d.style, {left:x+'px', top:y+'px', width:w+'px', height:h+'px', opacity:1});
        }""", [x0, y0, x1 - x0, y1 - y0])
        self.espera(0.6)

    def sem_destaque(self):
        self.js("() => { document.getElementById('tut-destaque').style.opacity = 0; }")
        self.espera(0.4)

    # -- cursor -------------------------------------------------------------
    def apontar(self, alvo):
        c = alvo.bounding_box()
        x, y = c["x"] + c["width"] / 2, c["y"] + c["height"] / 2
        self.js("""([x, y]) => {
            const c = document.getElementById('tut-cursor');
            c.style.opacity = 1; c.style.left = (x-4)+'px'; c.style.top = (y-3)+'px';
        }""", [x, y])
        self.espera(1.0)
        return x, y

    def clicar(self, alvo, depois=1.5):
        x, y = self.apontar(alvo)
        self.js("""([x, y]) => {
            const o = document.getElementById('tut-onda');
            o.style.left = x+'px'; o.style.top = y+'px';
            o.classList.remove('ativa'); void o.offsetWidth; o.classList.add('ativa');
        }""", [x, y])
        self.espera(0.35)
        alvo.click()
        self.espera(depois)

    def esconder_cursor(self):
        self.js("() => { document.getElementById('tut-cursor').style.opacity = 0; }")

    # -- cartões de título --------------------------------------------------
    def cartao(self, html, segundos):
        self.js("""(h) => {
            const c = document.getElementById('tut-cartao');
            c.querySelector('.caixa').innerHTML = h;
            c.classList.add('visivel');
        }""", html)
        self.espera(segundos)

    def sem_cartao(self):
        self.js("() => document.getElementById('tut-cartao').classList.remove('visivel')")
        self.espera(0.6)

    def capitulo(self, numero, titulo):
        self.sem_legenda()
        self.sem_destaque()
        self.esconder_cursor()
        self.cartao(f'<div class="olho">Passo {numero} de 6</div><h1>{titulo}</h1>'
                    f'<div class="regua"></div>', 2.8)
        self.sem_cartao()
        self.olho = f"Passo {numero} de 6 · {titulo}"


# ---------------------------------------------------------------------------
# O roteiro
# ---------------------------------------------------------------------------
def roteiro(t: Tutorial):
    pg = t.pg
    titulo = lambda nome: pg.get_by_role("heading", name=nome, exact=True)
    botao = lambda nome: pg.get_by_role("button", name=nome, exact=True)

    # --- Abertura ----------------------------------------------------------
    t.cartao(
        '<div class="olho">PANDEA · Como usar</div>'
        '<h1>Da planilha ao resultado</h1><div class="regua"></div>'
        '<p>Este vídeo faz o roteiro da página Como usar com a base de exemplo que já está no site: '
        '23 linhas, uma por navio em cada ano.<br>Depois, os mesmos passos valem para a sua planilha.</p>',
        7.5)
    t.sem_cartao()
    t.cartao(
        '<div class="olho">O caminho</div><h1>Seis passos</h1><div class="regua"></div>'
        '<ol><li>Abrir o exemplo pronto</li><li>Dizer o que é cada coluna</li>'
        '<li>Escolher o modelo</li><li>Calcular e ler o resultado</li>'
        '<li>Baixar o resultado</li><li>Usar a sua planilha</li></ol>', 6.5)

    # --- Passo 1 -----------------------------------------------------------
    t.capitulo(1, "Abrir o exemplo pronto")
    t.legenda("A barra da esquerda leva às páginas do site. A análise segue a ordem delas: "
              "<b>Dados e modelo</b>, <b>Resultados</b> e <b>Relatório</b>.")
    quadro = pg.locator(".st-key-faixa_convite").first
    t.ir_ate(quadro)
    t.destacar(quadro)
    t.legenda("Na página <b>Início</b>, o quadro <b>Nunca usou? Comece pelo exemplo</b> abre uma "
              "base pronta. Ela mostra a forma que a planilha precisa ter.")
    t.sem_destaque()
    abrir = botao("Abrir exemplo pronto").first
    t.destacar(abrir)
    t.legenda("Clique em <b>Abrir exemplo pronto</b>.", 2.5)
    t.sem_destaque()
    t.clicar(abrir, depois=3.5)
    t.esconder_cursor()
    t.camada()

    lido = pg.locator("[data-testid=stAlert]").filter(has_text="Lido:").first
    t.ir_ate(lido)
    t.destacar(lido)
    t.legenda("O site vai para a página <b>Dados e modelo</b> e diz o que leu: o arquivo, a aba, "
              "<b>23 linhas</b> e <b>7 colunas</b>.")
    t.sem_destaque()
    tabela = pg.locator("[data-testid=stDataFrame], [data-testid=stTable]").first
    t.ir_ate(titulo("Tabela lida"), "start")
    t.destacar(titulo("Tabela lida"), tabela)
    t.legenda("Abaixo aparece o começo da planilha lida. Cada linha é uma unidade avaliada, chamada "
              "<b>DMU</b>. Neste exemplo, a DMU é um navio em um ano.")
    t.sem_destaque()

    # --- Passo 2 -----------------------------------------------------------
    t.capitulo(2, "Dizer o que é cada coluna")
    h = titulo("O que é cada coluna")
    t.ir_ate(h, "start")
    t.destacar(h, pg.locator("[data-testid=stAlert]").filter(has_text="Comecei marcando").first)
    t.legenda("Em <b>O que é cada coluna</b>, cada coluna da planilha tem uma lista ao lado. "
              "Nela você escolhe o papel da coluna no cálculo.")
    t.sem_destaque()

    def seletor(coluna):
        return pg.get_by_label(f"Papel de {coluna}").first

    def linha(coluna):
        return pg.locator("[data-testid=stHorizontalBlock]").filter(
            has=pg.locator("code", has_text=coluna)).last

    dmu = linha("DMU")
    t.ir_ate(dmu)
    t.destacar(dmu)
    t.legenda("Toda coluna começa como <b>Ignorada</b>, menos a que o site reconhece como "
              "identificador: a coluna com um valor diferente em cada linha. Aqui ele marcou a "
              "<b>DMU</b>. Confira se acertou.")
    t.sem_destaque()
    t.destacar(linha("Navio"), linha("Ano"))
    t.legenda("<b>Navio</b> e <b>Ano</b> ficam como <b>Ignorada</b>, porque a coluna DMU já dá um "
              "nome diferente a cada linha.")
    t.sem_destaque()

    papeis = [
        ("Custos operacionais ($)", "Input",
         "<b>Input</b> é o que a unidade consome e se quer economizar. Os custos operacionais são "
         "um input."),
        ("Tempo de parada (dias)", "Input",
         "O tempo de parada também é um <b>input</b>: quanto menos dias parado, melhor."),
        ("Quantidade de barris produzidos", "Output desejável",
         "<b>Output desejável</b> é o que a unidade entrega e se quer aumentar: os barris "
         "produzidos."),
        ("Quantidade de gás queimado (mmscf)", "Output indesejável",
         "<b>Output indesejável</b> é uma saída que se quer reduzir: o gás queimado."),
    ]
    for coluna, papel, explicacao in papeis:
        l = linha(coluna)
        t.ir_ate(l)
        t.destacar(l)
        t.legenda(explicacao)
        t.sem_destaque()
        sel = seletor(coluna)
        t.clicar(sel, depois=0.8)
        opcao = pg.get_by_role("option", name=papel, exact=True)
        t.apontar(opcao)
        t.espera(0.4)
        t.clicar(opcao, depois=1.4)
    t.esconder_cursor()

    contagem = pg.locator("[data-testid=stMarkdownContainer]").filter(
        has_text="Identificador da DMU:").last
    t.ir_ate(contagem)
    t.destacar(contagem)
    t.legenda("Esta linha resume o que foi marcado: <b>1</b> identificador, <b>2</b> inputs, "
              "<b>1</b> output desejável, <b>1</b> output indesejável e <b>2</b> colunas ignoradas. "
              "Enquanto faltar alguma coisa, a página diz o que falta.")
    t.sem_destaque()

    # --- Passo 3 -----------------------------------------------------------
    t.capitulo(3, "Escolher o modelo")
    h = titulo("Modelo")
    t.ir_ate(h, "start")
    pg.evaluate("() => document.querySelector('[data-testid=stMain]')?.scrollBy({top:-30})")
    t.espera(0.5)
    escolhido = botao("Escolhido")
    escolher = pg.get_by_role("button", name="Escolher", exact=True)
    t.destacar(h, escolhido, escolher.last)
    t.legenda("Em <b>Modelo</b>, os três modelos aparecem lado a lado: <b>DDF</b> (função "
              "distância direcional), <b>BCC</b> (Banker, Charnes e Cooper) e <b>CCR</b> "
              "(Charnes, Cooper e Rhodes). A DDF já vem escolhida.")
    t.sem_destaque()
    t.destacar(escolher.first)
    t.apontar(escolher.first)
    t.legenda("Para trocar de modelo, clique em <b>Escolher</b> embaixo do cartão dele. "
              "Neste vídeo, a DDF fica.")
    t.esconder_cursor()
    t.sem_destaque()

    retorno = pg.locator("[data-testid=stSelectbox]").filter(has_text="Tipo de retorno").first
    orientacao = pg.locator("[data-testid=stMultiSelect]").first
    indesejavel = pg.locator("[data-testid=stSelectbox]").filter(has_text="Output indesejável").last
    t.ir_ate(retorno)
    t.destacar(retorno, orientacao, indesejavel)
    t.legenda("Abaixo dos cartões há três campos. Na primeira vez, deixe a DDF com o que já vem "
              "marcado.")
    t.sem_destaque()
    t.destacar(retorno)
    t.legenda("<b>Tipo de retorno</b>: <b>VRS</b> são retornos variáveis de escala, e <b>CRS</b> "
              "são retornos constantes de escala. A DDF já vem com VRS.")
    t.sem_destaque()
    t.destacar(orientacao)
    t.legenda("<b>Orientação</b>: na DDF, são as variáveis que devem melhorar. Já vêm marcados os "
              "dois outputs, os barris e o gás.")
    t.sem_destaque()
    t.destacar(indesejavel)
    t.legenda("<b>Output indesejável</b>: no BCC e no CCR, diz como tratar a coluna de gás, como "
              "input ou pelo inverso 1/b. Na DDF fica desligado, porque o modelo já trata essa saída.")
    t.sem_destaque()

    # --- Passo 4 -----------------------------------------------------------
    t.capitulo(4, "Calcular e ler o resultado")
    calcular = botao("Calcular")
    t.ir_ate(calcular)
    t.destacar(titulo("Calcular"), calcular)
    t.legenda("Em <b>Calcular</b>, clique em <b>Calcular</b>. Se o botão estiver cinza, ainda falta "
              "alguma coisa nos passos 2 ou 3, e a página diz o quê, logo acima dele.")
    t.sem_destaque()
    t.clicar(calcular, depois=1.0)
    t.esconder_cursor()
    pg.wait_for_url("**/resultados", timeout=60000)
    t.espera(3.0)
    t.camada()

    resumo = titulo("Resumo")
    metricas = pg.locator("[data-testid=stMetric]")
    t.ir_ate(resumo, "start")
    pg.evaluate("() => document.querySelector('[data-testid=stMain]')?.scrollBy({top:-40})")
    t.espera(0.5)
    t.destacar(resumo, metricas.last)
    t.legenda("O site vai sozinho para a página <b>Resultados</b>. O <b>Resumo</b> diz o modelo "
              "usado e quantas unidades foram avaliadas: <b>23</b>. Dessas, <b>8</b> estão na "
              "fronteira, ou seja, são eficientes.")
    t.sem_destaque()
    aviso = pg.locator("[data-testid=stAlert]").filter(has_text="índice de eficiência").first
    t.destacar(aviso)
    t.legenda("Na DDF, o índice de eficiência é o <b>Beta (β)</b>. Beta igual a 0 quer dizer "
              "eficiente. Quanto maior o Beta, mais longe da fronteira está a unidade.")
    t.sem_destaque()

    h = titulo("Distância até a fronteira")
    t.ir_ate(h, "start")
    t.espera(0.5)
    t.legenda("<b>Distância até a fronteira</b>: o gráfico mostra o índice de cada unidade.",
              olho=t.olho)
    h = titulo("Índices de eficiência")
    t.ir_ate(h, "start")
    tab = pg.locator("[data-testid=stDataFrame], [data-testid=stTable]").filter(
        has_text="situação").first
    if tab.count() == 0:
        tab = pg.locator("[data-testid=stDataFrame]").first
    t.ir_ate(tab)
    t.destacar(tab)
    t.legenda("<b>Índices de eficiência</b>: o índice de cada unidade e se ela é eficiente. Com a "
              "DDF em VRS, ficam na fronteira A, D, E, I, R, S, T e W.")
    t.sem_destaque()
    h = titulo("Quanto ainda dá para melhorar pelas folgas")
    t.ir_ate(h, "start")
    t.espera(0.5)
    t.legenda("<b>Folgas</b>: o que ainda pode ser reduzido ou aumentado em cada variável, além do "
              "que o índice já mostra.")
    h = titulo("Uma DMU de cada vez")
    t.ir_ate(h, "start")
    unidade = pg.get_by_label("Unidade").first
    t.destacar(h, unidade)
    t.legenda("Em <b>Uma DMU de cada vez</b>, escolha uma unidade na lista. Aqui, a unidade C.", 3.5)
    t.sem_destaque()
    t.clicar(unidade, depois=0.8)
    opcao = pg.get_by_role("option", name="C", exact=True)
    if opcao.count() == 0:
        opcao = pg.get_by_role("option").nth(2)
    t.clicar(opcao, depois=1.5)
    t.esconder_cursor()
    t.sem_destaque()
    alvos = pg.get_by_text("Alvos", exact=True).last
    comparada = pg.get_by_text("Comparada com", exact=True).last
    t.ir_ate(comparada, "center")
    t.destacar(alvos, comparada, pg.locator("[data-testid=stDataFrame], [data-testid=stTable]").filter(
        has_text="Lambda").last)
    t.legenda("A página mostra os <b>alvos</b> dessa unidade, ou seja, os valores que ela teria na "
              "fronteira, e com quais unidades ela é comparada, os <b>benchmarks</b>.")
    t.sem_destaque()

    # --- Passo 5 -----------------------------------------------------------
    t.capitulo(5, "Baixar o resultado")
    exp = titulo("Exportar")
    excel = botao("Baixar Excel")
    csv = botao("Baixar CSV")
    montar = botao("Montar o relatório")
    t.ir_ate(montar)
    t.destacar(exp, excel, montar)
    t.legenda("No fim da página <b>Resultados</b>, em <b>Exportar</b>, há três botões.", 3.0)
    t.sem_destaque()
    t.destacar(excel)
    t.legenda("<b>Baixar Excel</b>: um arquivo com cinco abas, com a configuração usada, os "
              "índices, as folgas, os alvos e os benchmarks.")
    t.sem_destaque()
    t.destacar(csv)
    t.legenda("<b>Baixar CSV</b>: só os índices. Para abrir no Excel, use o botão Baixar Excel.")
    t.sem_destaque()
    t.destacar(montar)
    t.legenda("<b>Montar o relatório</b>: leva à página <b>Relatório</b>, de onde sai o PDF.", 3.0)
    t.sem_destaque()
    t.clicar(montar, depois=1.0)
    t.esconder_cursor()
    pg.wait_for_url("**/relatorio", timeout=60000)
    t.espera(3.0)
    t.camada()

    publico = pg.locator("[data-testid=stRadio]").first
    t.ir_ate(publico)
    t.destacar(publico)
    t.legenda("Primeiro, escolha para quem é o relatório: <b>Quem conhece DEA</b> ou <b>Quem não "
              "conhece DEA</b>. A escolha muda os termos usados no texto.")
    t.clicar(publico.locator("label").filter(has_text="Quem não conhece DEA").first, depois=1.2)
    t.esconder_cursor()
    t.sem_destaque()

    tit = pg.locator('[aria-label="Título do relatório"]').first
    sobre = pg.locator('[aria-label="Sobre os dados"]').first
    t.ir_ate(tit)
    t.destacar(tit, sobre)
    t.legenda("Se quiser, escreva um título e, em <b>Sobre os dados</b>, o que são os dados.", 3.0)
    t.clicar(tit, depois=0.3)
    t.esconder_cursor()
    tit.press_sequentially("Eficiência dos navios-plataforma", delay=55)
    t.clicar(sobre, depois=0.3)
    t.esconder_cursor()
    sobre.press_sequentially("Seis navios-plataforma acompanhados de 2020 a 2023; "
                             "cada linha é um navio em um ano.", delay=35)
    pg.keyboard.press("Tab")
    t.espera(1.5)
    t.sem_destaque()

    entra = titulo("O que entra no relatório")
    marcas = pg.locator("[data-testid=stCheckbox]")
    t.ir_ate(entra, "start")
    pg.evaluate("() => document.querySelector('[data-testid=stMain]')?.scrollBy({top:-40})")
    t.espera(0.5)
    t.destacar(entra, marcas.first, marcas.last)
    t.legenda("Em <b>O que entra no relatório</b>, marque as partes que vão para o PDF. A "
              "<b>prévia</b>, à direita, mostra as seções do documento.")
    t.sem_destaque()

    rascunho = botao("Sugerir um rascunho")
    leitura = pg.locator('[aria-label="Leitura dos resultados"]').first
    t.ir_ate(rascunho)
    t.destacar(leitura, rascunho)
    t.legenda("Em <b>Sua leitura dos resultados</b>, escreva o que os números querem dizer. O botão "
              "<b>Sugerir um rascunho</b> monta um texto a partir dos números, para você revisar.")
    t.clicar(rascunho, depois=2.5)
    t.esconder_cursor()
    t.sem_destaque()
    t.ir_ate(leitura)
    t.destacar(leitura)
    t.legenda("O rascunho entra no campo. Leia, corrija e complete com a sua análise.")
    t.sem_destaque()

    pdf = botao("Baixar PDF")
    t.ir_ate(pdf)
    t.destacar(pdf)
    t.legenda("Por fim, clique em <b>Baixar PDF</b>. O PDF leva o que estiver marcado e a sua "
              "leitura.", 3.5)
    with pg.expect_download(timeout=60000):
        t.clicar(pdf, depois=1.0)
    t.esconder_cursor()
    t.sem_destaque()
    t.espera(1.0)

    # --- Passo 6 -----------------------------------------------------------
    t.capitulo(6, "Usar a sua planilha")
    link = pg.get_by_role("link", name="Dados e modelo")
    t.clicar(link, depois=2.5)
    t.esconder_cursor()
    t.camada()
    outra = botao("Usar outra planilha")
    t.ir_ate(outra)
    t.destacar(outra)
    t.legenda("Na página <b>Dados e modelo</b>, clique em <b>Usar outra planilha</b>.", 3.0)
    t.clicar(outra, depois=2.5)
    t.esconder_cursor()
    t.sem_destaque()
    t.camada()
    envio = pg.locator("[data-testid=stFileUploader]").first
    t.ir_ate(envio)
    t.destacar(envio)
    t.legenda("Arraste o seu arquivo para esta área, ou clique para procurar. O site lê "
              "<b>CSV</b> e <b>Excel</b>.")
    t.legenda("A planilha precisa ter uma linha por unidade e uma coluna por variável, com o nome "
              "de cada coluna na primeira linha.")
    t.legenda("Precisa também de uma coluna com um nome diferente para cada unidade e de pelo menos "
              "três variáveis: um input, um output desejável e mais uma.")
    t.sem_destaque()
    t.legenda("Se o cabeçalho sair errado ou vier outra aba do arquivo, abra <b>Ajustar leitura</b>, "
              "que aparece depois do envio. Depois, siga os passos 2 a 5.")
    t.sem_legenda()

    # --- Fechamento --------------------------------------------------------
    t.cartao(
        '<div class="olho">PANDEA · Como usar</div><h1>Resumo</h1><div class="regua"></div>'
        '<ol><li>Abrir o exemplo pronto, na página Início</li>'
        '<li>Dizer o que é cada coluna: input, output desejável ou indesejável</li>'
        '<li>Escolher o modelo: DDF, BCC ou CCR</li>'
        '<li>Calcular e ler o índice na página Resultados</li>'
        '<li>Baixar o Excel, o CSV ou o relatório em PDF</li>'
        '<li>Repetir com a sua planilha</li></ol>', 8.0)
    t.cartao(
        '<div class="olho">PANDEA · Como usar</div><h1>O roteiro escrito</h1>'
        '<div class="regua"></div>'
        '<p>Os mesmos passos estão escritos logo abaixo deste vídeo, com uma imagem de cada um.<br>'
        'O formato da planilha está no Manual de uso, no fim da página Início.</p>', 6.0)


def main():
    endereco, saida = sys.argv[1], Path(sys.argv[2])
    pasta = Path(tempfile.mkdtemp())
    with sync_playwright() as p:
        nav = p.chromium.launch()
        ctx = nav.new_context(viewport={"width": LARGURA, "height": ALTURA},
                              record_video_dir=str(pasta),
                              record_video_size={"width": LARGURA, "height": ALTURA},
                              accept_downloads=True, locale="pt-BR")
        inicio = time.monotonic()
        pg = ctx.new_page()
        pg.goto(endereco)
        pg.get_by_role("button", name="Abrir exemplo pronto").first.wait_for()
        pg.wait_for_timeout(1500)
        t = Tutorial(pg)
        t.camada()
        pg.evaluate("() => { const c = document.getElementById('tut-cartao');"
                    " c.style.transition = 'none'; c.classList.add('visivel'); }")
        pg.wait_for_timeout(300)
        corte = time.monotonic() - inicio + 0.6
        pg.evaluate("() => { document.getElementById('tut-cartao').style.transition = ''; }")
        try:
            roteiro(t)
        except Exception:
            pg.screenshot(path=str(saida.with_suffix('.erro.png')))
            raise
        video = pg.video.path()
        ctx.close()
        nav.close()

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    saida.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-ss", f"{corte:.2f}", "-i", str(video),
                    "-c:v", "libx264", "-preset", "slow", "-crf", "30", "-pix_fmt", "yuv420p",
                    "-r", "25", "-movflags", "+faststart", "-an", str(saida)], check=True)
    shutil.rmtree(pasta, ignore_errors=True)
    print(f"Pronto: {saida} ({saida.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
