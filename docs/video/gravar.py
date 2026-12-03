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

A gravação leva uns 4 minutos, porque o vídeo é gravado em tempo real.
O texto das legendas está na função `roteiro`, abaixo, e segue docs/como-usar.md.

A narração vem dos áudios de docs/video/narracao (01.mp3 a 26.mp3, feitos por
narrar.py). Cada legenda, cartão de passo e a capa dizem qual fala tocam, e a
tela fica parada até a fala acabar. No fim, os áudios entram no MP4 no momento
em que cada tela apareceu.
"""

import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg
import re
from playwright.sync_api import sync_playwright

LARGURA, ALTURA = 1280, 720
PASTA_DA_NARRACAO = Path(__file__).resolve().parent / "narracao"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def audio_da_fala(numero):
    """O arquivo da fala: o mp3 gerado ou uma gravação com o mesmo número."""
    achados = sorted(PASTA_DA_NARRACAO.glob(f"{numero}.*"))
    achados = [a for a in achados if a.suffix.lower() in (".mp3", ".m4a", ".wav", ".ogg", ".aac")]
    if not achados:
        raise FileNotFoundError(f"Falta o áudio da fala {numero} em {PASTA_DA_NARRACAO}")
    return achados[0]


def duracao(arquivo):
    saida = subprocess.run([FFMPEG, "-i", str(arquivo)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace").stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", saida).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)
CAMINHO_DO_SIMBOLO = Path(__file__).resolve().parents[2] / "app" / "marca" / "pandea-simbolo.svg"
PASSOS = ["Abrir os dados", "Dizer o que é cada coluna", "Escolher o modelo",
          "Calcular e ler o resultado", "Baixar o resultado"]


def tela_da_marca(com_passos):
    """
    A capa e o fecho: área escura terminada num arco largo, com o panda à esquerda,
    e o nome e o título à direita. Julia escolheu em 30/11/2026, primeiro a faixa
    escura (opção "D" de quatro) e depois, pedindo formas menos retas, a versão
    com o arco (opção 3 de três).
    """
    simbolo = CAMINHO_DO_SIMBOLO.read_text(encoding="utf-8")
    simbolo = simbolo[simbolo.index("<svg"):].replace(
        "<svg ", '<svg style="width:180px;height:auto;display:block" ', 1)
    passos = ""
    if com_passos:
        linhas = "<br>".join(f"{i}. {p}" for i, p in enumerate(PASSOS, 1))
        passos = ('<div style="font-size:27px;color:#46576C;margin-top:34px;line-height:1.65">'
                  f"{linhas}</div>")
    return (
        '<div style="position:fixed;inset:0;background:#fff;text-align:left;'
        "font-family:'Segoe UI',system-ui,sans-serif;color:#101E2B\">"
        '<svg style="position:absolute;left:0;top:0" width="620" height="720" '
        'viewBox="0 0 620 720"><path d="M0 0 H300 C560 120 600 560 330 720 H0 Z" '
        'fill="#101E2B"/></svg>'
        '<div style="position:absolute;left:80px;top:235px;width:250px;height:250px;'
        'border-radius:50%;background:#F4F6F9;display:flex;align-items:center;'
        f'justify-content:center">{simbolo}</div>'
        '<div style="position:absolute;left:600px;top:0;bottom:0;display:flex;'
        'flex-direction:column;justify-content:center">'
        '<div style="font-family:Georgia,serif;font-size:68px;font-weight:700;'
        'letter-spacing:.02em">PANDEA</div>'
        f'<div style="font-size:38px;margin-top:6px;color:#33415C">Como usar</div>{passos}'
        "</div></div>"
    )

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
      transition:left .6s cubic-bezier(.4,0,.2,1), top .6s cubic-bezier(.4,0,.2,1), opacity .3s; }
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
    def __init__(self, pagina, inicio):
        self.pg = pagina
        self.olho = ""
        self.inicio = inicio
        self.falas = []   # (segundos desde o início da gravação, arquivo)
        self.cortes = []  # (início, fim) dos trechos em que só se espera o site calcular
        self.fim_da_fala = 0.0  # quando a fala que está tocando acaba (relógio)

    def esperar_o_site(self, comeco):
        """Corta do vídeo o tempo de espera passado de 0,8 s desde `comeco`."""
        fim = time.monotonic()
        if fim - comeco > 1.2:
            self.cortes.append((comeco + 0.8 - self.inicio, fim - self.inicio))

    # -- a camada -----------------------------------------------------------
    def camada(self):
        self.pg.evaluate(CAMADA)

    def js(self, codigo, arg=None):
        self.camada()
        return self.pg.evaluate(codigo, arg)

    def espera(self, segundos):
        if segundos > 0:
            self.pg.wait_for_timeout(int(segundos * 1000))

    # -- narração ----------------------------------------------------------
    def falar(self, numero):
        """
        Começa a fala `numero` assim que a anterior acabar. A tela pode seguir mudando
        enquanto ela toca: quem precisa esperar a fala acabar chama `esperar_a_fala`.
        """
        self.esperar_a_fala()
        arquivo = audio_da_fala(numero)
        self.falas.append((time.monotonic() - self.inicio, arquivo))
        # Os áudios terminam com uns 0,3 s de silêncio, que já servem de pausa.
        self.fim_da_fala = time.monotonic() + duracao(arquivo)

    def esperar_a_fala(self):
        self.espera(self.fim_da_fala - time.monotonic())

    # -- legenda ------------------------------------------------------------
    def legenda(self, texto, segundos=None, olho=None, fala=None, durante=False):
        """
        Mostra a legenda e espera a fala dela acabar. Com `durante=True`, só espera um
        pouco e deixa o roteiro seguir com cliques que mostram o que a fala diz,
        enquanto ela toca.
        """
        self.esperar_a_fala()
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
            segundos = max(2.5, len(sem_marcas) / 21 + 0.8)
        if fala is None:
            self.espera(segundos)
            return
        self.espera(0.2)
        self.falar(fala)
        if durante:
            self.espera(1.2)
        else:
            self.esperar_a_fala()

    def sem_legenda(self):
        self.js("() => document.getElementById('tut-legenda').classList.remove('visivel')")

    # -- destaque -----------------------------------------------------------
    def ir_ate(self, alvo, bloco="center"):
        self.esperar_a_fala()
        alvo.evaluate("(e, b) => e.scrollIntoView({behavior:'smooth', block:b})", bloco)
        self.espera(0.7)

    def destacar(self, *alvos, folga=8):
        self.esperar_a_fala()
        caixas = [a.bounding_box() for a in alvos]
        x0 = min(c["x"] for c in caixas) - folga
        y0 = min(c["y"] for c in caixas) - folga
        x1 = max(c["x"] + c["width"] for c in caixas) + folga
        y1 = max(c["y"] + c["height"] for c in caixas) + folga
        self.js("""([x, y, w, h]) => {
            const d = document.getElementById('tut-destaque');
            Object.assign(d.style, {left:x+'px', top:y+'px', width:w+'px', height:h+'px', opacity:1});
        }""", [x0, y0, x1 - x0, y1 - y0])
        self.espera(0.5)

    def sem_destaque(self):
        self.js("() => { document.getElementById('tut-destaque').style.opacity = 0; }")
        self.espera(0.3)

    # -- cursor -------------------------------------------------------------
    def apontar(self, alvo):
        c = alvo.bounding_box()
        x, y = c["x"] + c["width"] / 2, c["y"] + c["height"] / 2
        self.js("""([x, y]) => {
            const c = document.getElementById('tut-cursor');
            c.style.opacity = 1; c.style.left = (x-4)+'px'; c.style.top = (y-3)+'px';
        }""", [x, y])
        self.espera(0.65)
        return x, y

    def clicar(self, alvo, depois=1.5):
        x, y = self.apontar(alvo)
        self.js("""([x, y]) => {
            const o = document.getElementById('tut-onda');
            o.style.left = x+'px'; o.style.top = y+'px';
            o.classList.remove('ativa'); void o.offsetWidth; o.classList.add('ativa');
        }""", [x, y])
        self.espera(0.25)
        alvo.click()
        self.espera(depois)

    def esconder_cursor(self):
        self.js("() => { document.getElementById('tut-cursor').style.opacity = 0; }")

    # -- cartões de título --------------------------------------------------
    def cartao(self, html, segundos, falas=()):
        self.js("""(h) => {
            const c = document.getElementById('tut-cartao');
            c.querySelector('.caixa').innerHTML = h;
            c.classList.add('visivel');
        }""", html)
        fim = time.monotonic() + segundos
        if falas:
            self.espera(0.3)
            for numero in falas:
                self.falar(numero)
            self.esperar_a_fala()
        self.espera(fim - time.monotonic())

    def sem_cartao(self):
        self.js("() => document.getElementById('tut-cartao').classList.remove('visivel')")
        self.espera(0.5)

    def capitulo(self, numero, titulo, fala):
        self.esperar_a_fala()
        self.sem_legenda()
        self.sem_destaque()
        self.esconder_cursor()
        self.cartao(f'<div class="olho">Passo {numero} de 5</div><h1>{titulo}</h1>'
                    f'<div class="regua"></div>', 0, falas=[fala])
        self.sem_cartao()
        self.olho = f"Passo {numero} de 5 · {titulo}"


# ---------------------------------------------------------------------------
# O roteiro
# ---------------------------------------------------------------------------
def roteiro(t: Tutorial):
    pg = t.pg
    titulo = lambda nome: pg.get_by_role("heading", name=nome, exact=True)
    botao = lambda nome: pg.get_by_role("button", name=nome, exact=True)
    tabela_com = lambda texto: pg.locator("[data-testid=stDataFrame], [data-testid=stTable]").filter(
        has_text=texto).first

    # --- Abertura ----------------------------------------------------------
    t.cartao(tela_da_marca(com_passos=True), 0, falas=["01"])

    # --- Passo 1 -----------------------------------------------------------
    t.capitulo(1, "Abrir os dados", fala="02")
    quadro = pg.locator(".st-key-faixa_convite").first
    abrir = botao("Abrir exemplo pronto").first
    carregar = botao("Carregar minha planilha").first
    t.ir_ate(quadro)
    t.destacar(quadro)
    t.legenda("Na página <b>Início</b>, há dois botões: um abre a base de exemplo do site, e o outro "
              "carrega a sua planilha.", fala="03")
    t.sem_destaque()
    t.destacar(carregar)
    t.legenda("<b>Carregar minha planilha</b> leva à área de envio. O site lê <b>CSV</b> e "
              "<b>Excel</b>, com uma linha por unidade, uma coluna por variável e os nomes das "
              "colunas na primeira linha.", fala="04")
    t.sem_destaque()
    t.destacar(abrir)
    t.legenda("Na primeira vez, use o exemplo: clique em <b>Abrir exemplo pronto</b>. Os passos "
              "seguintes são iguais para a sua planilha.", fala="05", durante=True)
    t.sem_destaque()
    t.clicar(abrir, depois=3.0)
    t.esconder_cursor()
    t.camada()

    lido = pg.locator("[data-testid=stAlert]").filter(has_text="Lido:").first
    t.ir_ate(lido, "start")
    pg.evaluate("() => document.querySelector('[data-testid=stMain]')?.scrollBy({top:-30})")
    t.destacar(lido, tabela_com("Navio"))
    t.legenda("O site vai para <b>Dados e modelo</b> e mostra a planilha lida: <b>23 linhas</b> e "
              "<b>7 colunas</b>. Cada linha é uma unidade avaliada, a <b>DMU</b>: aqui, um navio em "
              "um ano.", fala="06")
    t.sem_destaque()

    # --- Passo 2 -----------------------------------------------------------
    t.capitulo(2, "Dizer o que é cada coluna", fala="07")

    def linha(coluna):
        return pg.locator("[data-testid=stHorizontalBlock]").filter(
            has=pg.locator("code", has_text=coluna)).last

    def marcar(coluna, papel):
        t.clicar(pg.get_by_label(f"Papel de {coluna}").first, depois=0.6)
        t.clicar(pg.get_by_role("option", name=papel, exact=True), depois=1.0)

    t.ir_ate(linha("DMU"))
    t.destacar(linha("Navio"), linha("DMU"))
    t.legenda("Em <b>O que é cada coluna</b>, escolha o papel de cada coluna. O site já marca a "
              "<b>DMU</b> como identificador. <b>Navio</b> e <b>Ano</b> ficam como <b>Ignorada</b>.", fala="08")
    t.sem_destaque()

    t.destacar(linha("Custos operacionais"), linha("Tempo de parada"))
    t.legenda("<b>Input</b> é o que a unidade consome e se quer economizar: os custos e o tempo de "
              "parada.", fala="09", durante=True)
    t.sem_destaque()
    marcar("Custos operacionais ($)", "Input")
    marcar("Tempo de parada (dias)", "Input")
    t.esconder_cursor()

    t.destacar(linha("barris"))
    t.legenda("<b>Output desejável</b> é o que a unidade entrega e se quer aumentar: os barris.", 3.5, fala="10", durante=True)
    t.sem_destaque()
    marcar("Quantidade de barris produzidos", "Output desejável")
    t.esconder_cursor()

    t.destacar(linha("gás queimado"))
    t.legenda("<b>Output indesejável</b> é uma saída que se quer reduzir: o gás queimado.", 3.5, fala="11", durante=True)
    t.sem_destaque()
    marcar("Quantidade de gás queimado (mmscf)", "Output indesejável")
    t.esconder_cursor()

    # --- Passo 3 -----------------------------------------------------------
    t.capitulo(3, "Escolher o modelo", fala="12")
    h = titulo("Modelo")
    t.ir_ate(h, "start")
    pg.evaluate("() => document.querySelector('[data-testid=stMain]')?.scrollBy({top:-30})")
    t.espera(0.4)
    escolher = pg.get_by_role("button", name="Escolher", exact=True)
    t.destacar(h, botao("Escolhido"), escolher.last)
    t.legenda("Em <b>Modelo</b>, os três modelos aparecem lado a lado: <b>DDF</b>, <b>BCC</b> e "
              "<b>CCR</b>. A DDF já vem escolhida. Para trocar, clique em <b>Escolher</b>.", fala="13")
    t.sem_destaque()

    retorno = pg.locator("[data-testid=stSelectbox]").filter(has_text="Tipo de retorno").first
    orientacao = pg.locator("[data-testid=stMultiSelect]").first
    indesejavel = pg.locator("[data-testid=stSelectbox]").filter(has_text="Output indesejável").last
    t.ir_ate(retorno)
    t.destacar(retorno, orientacao, indesejavel)
    t.legenda("Abaixo ficam o <b>tipo de retorno</b> (VRS, variáveis de escala, ou CRS, constantes), "
              "a <b>orientação</b> e o tratamento do <b>output indesejável</b>. Na primeira vez, "
              "deixe o que já vem marcado.", fala="14")
    t.sem_destaque()

    # --- Passo 4 -----------------------------------------------------------
    t.capitulo(4, "Calcular e ler o resultado", fala="15")
    calcular = botao("Calcular")
    t.ir_ate(calcular)
    t.destacar(titulo("Calcular"), calcular)
    t.legenda("Clique em <b>Calcular</b>. Se o botão estiver cinza, a página diz o que falta, logo "
              "acima dele.", fala="16")
    t.sem_destaque()
    t.clicar(calcular, depois=0)
    comeco = time.monotonic()
    pg.wait_for_url("**/resultados", timeout=300000)
    t.esperar_o_site(comeco)
    t.esconder_cursor()
    t.espera(1.0)
    t.camada()

    resumo = titulo("Resumo")
    t.ir_ate(resumo, "start")
    pg.evaluate("() => document.querySelector('[data-testid=stMain]')?.scrollBy({top:-40})")
    t.espera(0.4)
    aviso = pg.locator("[data-testid=stAlert]").filter(has_text="índice de eficiência").first
    t.destacar(resumo, aviso)
    t.legenda("Na página <b>Resultados</b>: <b>23</b> unidades avaliadas e <b>8</b> na fronteira, "
              "ou seja, eficientes. Na DDF, o índice é o <b>Beta (β)</b>: 0 é eficiente, e quanto "
              "maior, mais longe da fronteira.", fala="17")
    t.sem_destaque()

    tab = tabela_com("situação")
    t.ir_ate(tab)
    t.destacar(tab)
    t.legenda("A tabela traz o índice de cada unidade. Na fronteira ficam A, D, E, I, R, S, T e W.", fala="18")
    t.sem_destaque()

    h = titulo("Uma DMU de cada vez")
    t.ir_ate(h, "start")
    unidade = pg.get_by_label("Unidade").first
    t.legenda("Em <b>Uma DMU de cada vez</b>, escolha uma unidade para ver os <b>alvos</b> dela e com "
              "quem ela é comparada, os <b>benchmarks</b>.", 2.5, fala="19", durante=True)
    t.clicar(unidade, depois=0.6)
    opcao = pg.get_by_role("option", name="C", exact=True)
    if opcao.count() == 0:
        opcao = pg.get_by_role("option").nth(2)
    t.clicar(opcao, depois=1.0)
    t.esconder_cursor()
    comparada = pg.get_by_text("Comparada com", exact=True).last
    t.ir_ate(comparada, "center")
    t.destacar(pg.get_by_text("Alvos", exact=True).last, comparada,
               tabela_com("Lambda"))
    t.espera(1.5)
    t.sem_destaque()

    # --- Passo 5 -----------------------------------------------------------
    t.capitulo(5, "Baixar o resultado", fala="20")
    excel = botao("Baixar Excel")
    montar = botao("Montar o relatório")
    t.ir_ate(montar)
    t.destacar(titulo("Exportar"), excel, montar)
    t.legenda("Em <b>Exportar</b>: <b>Baixar Excel</b> traz cinco abas com todos os resultados, "
              "<b>Baixar CSV</b> só os índices, e <b>Montar o relatório</b> leva ao PDF.", fala="21")
    t.sem_destaque()
    t.clicar(montar, depois=0)
    comeco = time.monotonic()
    pg.wait_for_url("**/relatorio", timeout=300000)
    t.esperar_o_site(comeco)
    t.esconder_cursor()
    t.espera(1.0)
    t.camada()

    publico = pg.locator("[data-testid=stRadio]").first
    tit = pg.locator('[aria-label="Título do relatório"]').first
    t.ir_ate(publico)
    t.destacar(publico, tit)
    t.legenda("Na página <b>Relatório</b>, escolha para quem ele é e, se quiser, dê um título.", fala="22", durante=True)
    t.clicar(publico.locator("label").filter(has_text="Quem não conhece DEA").first, depois=0.8)
    t.clicar(tit, depois=0.2)
    t.esconder_cursor()
    tit.press_sequentially("Eficiência dos navios-plataforma", delay=30)
    pg.keyboard.press("Tab")
    t.espera(0.8)
    t.sem_destaque()

    rascunho = botao("Sugerir um rascunho")
    leitura = pg.locator('[aria-label="Leitura dos resultados"]').first
    t.ir_ate(rascunho)
    t.destacar(leitura, rascunho)
    t.legenda("Marque o que entra e escreva a sua leitura dos resultados. <b>Sugerir um "
              "rascunho</b> monta um texto a partir dos números, para você revisar.", fala="23", durante=True)
    t.clicar(rascunho, depois=2.0)
    t.esconder_cursor()
    t.sem_destaque()

    pdf = botao("Baixar PDF")
    t.ir_ate(pdf)
    t.destacar(pdf)
    t.legenda("Por fim, clique em <b>Baixar PDF</b>.", 2.0, fala="24")
    with pg.expect_download(timeout=300000):
        t.clicar(pdf, depois=0)
        comeco = time.monotonic()
    t.esperar_o_site(comeco)
    t.esconder_cursor()
    t.sem_destaque()

    t.sem_legenda()

    # --- Fechamento: a mesma tela da capa, sem os passos --------------------
    t.cartao(tela_da_marca(com_passos=False), 3.5, falas=["25", "26"])
    t.espera(3.0)  # folga para a última fala não ser cortada no fim do vídeo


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
        t = Tutorial(pg, inicio)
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
        duracao_real = time.monotonic() - inicio
        ctx.close()
        nav.close()

    # O vídeo fica com os trechos entre os cortes: o começo, antes da capa, e as esperas pelo site.
    # O navegador grava o vídeo um pouco mais curto que o tempo de relógio, e a diferença
    # cresce ao longo da gravação. Sem esta correção, as últimas falas entram atrasadas e a
    # última é cortada no fim. Os instantes medidos no relógio são passados para o vídeo.
    escala = duracao(video) / duracao_real
    corte *= escala
    t.cortes = [(a * escala, b * escala) for a, b in t.cortes]
    t.falas = [(m * escala, arquivo) for m, arquivo in t.falas]
    print(f"Vídeo gravado: {duracao(video):.1f} s; relógio: {duracao_real:.1f} s")

    trechos, inicio_do_trecho = [], corte
    for a, b in sorted(t.cortes):
        trechos.append((inicio_do_trecho, a))
        inicio_do_trecho = b
    trechos.append((inicio_do_trecho, None))
    filtros = []
    for k, (a, b) in enumerate(trechos):
        fim = f":end={b:.3f}" if b is not None else ""
        filtros.append(f"[0:v]trim=start={a:.3f}{fim},setpts=PTS-STARTPTS[v{k}]")
    filtros.append("".join(f"[v{k}]" for k in range(len(trechos)))
                   + f"concat=n={len(trechos)}:v=1:a=0[imagem]")

    def no_video(momento):
        """Onde um instante da gravação cai no vídeo depois dos cortes."""
        return momento - corte - sum(b - a for a, b in t.cortes if b <= momento)

    # Cada fala entra no momento em que a tela dela apareceu.
    entradas = ["-i", str(video)]
    for i, (momento, arquivo) in enumerate(t.falas, 1):
        atraso = max(0, round(no_video(momento) * 1000))
        entradas += ["-i", str(arquivo)]
        filtros.append(f"[{i}:a]aresample=48000,adelay={atraso}:all=1[a{i}]")
    mistura = "".join(f"[a{i}]" for i in range(1, len(t.falas) + 1))
    filtros.append(f"{mistura}amix=inputs={len(t.falas)}:normalize=0:dropout_transition=0,apad[voz]")
    saida.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", *entradas,
                    "-filter_complex", ";".join(filtros), "-map", "[imagem]", "-map", "[voz]",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "30", "-pix_fmt", "yuv420p",
                    "-r", "25", "-c:a", "aac", "-b:a", "96k", "-shortest",
                    "-movflags", "+faststart", str(saida)], check=True)
    shutil.rmtree(pasta, ignore_errors=True)
    print(f"Pronto: {saida} ({saida.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
