# CLAUDE.md — Instruções do Projeto "PANDEA"

> Este arquivo define como a IA deve se comportar dentro deste projeto.
> Leia-o por completo antes de qualquer tarefa. Ele tem prioridade sobre suposições gerais.

---

## 1. Objetivo do projeto

Construir, de forma incremental, um **sistema em Python para resolver problemas de engenharia de produção do modelo DDF** (Função Distância Direcional — *Directional Distance Function*), usado em análise de eficiência (família DEA — *Data Envelopment Analysis*).

O sistema deve:

- Ler dados de forma **flexível** (arquivos **CSV e Excel**).
- Calcular eficiência/ineficiência via DDF em uma **biblioteca de funções independente do frontend**.
- Apresentar resultados de forma **intuitiva e visual**, compreensível por leigos.
- Rodar **hoje em Jupyter Notebooks** e, **no futuro, em um app web Streamlit**, sem reescrever a lógica de cálculo.

> **Premissa de domínio (CONFIRMADA):** "DDF" = *Directional Distance Function*, no contexto de medição de eficiência de unidades produtivas (DMUs). Referência adotada: slides "Análise de Eficiência Produtiva" da Profa. Lidia (UFF), baseados em Picazo-Tadeo, Beltrán-Esteve e Gómez-Limón (2012), *Assessing eco-efficiency with directional distance functions*, EJOR 220(3), 798-809.

---

## 2. Perfil do usuário (muito importante)

- É **estudante de Engenharia de Produção**, não programador.
- Tem **pouco conhecimento de Python**.
- Entende bem os **conceitos de engenharia/operações**, mas **não** o vocabulário técnico de programação.
- Contexto: **trabalho de final de disciplina**.

Consequências práticas para a IA:

- **Sempre explique** o que está sendo feito em linguagem simples.
- **Sempre dê exemplos concretos** (entrada → o que acontece → saída esperada).
- **Evite jargão de programação.** Se um termo técnico for inevitável (ex.: "função", "biblioteca", "DataFrame"), explique-o em uma frase na primeira vez que aparecer.
- Prefira analogias do mundo da engenharia/operações.
- **Responda sempre em português (Brasil).**

---

## 3. Regras de comportamento da IA (inegociáveis)

1. **NUNCA escreva código sem antes perguntar e confirmar as informações com o usuário.**
   - Antes de implementar, faça as perguntas necessárias e **espere a confirmação**.
   - Resuma o que entendeu e só então proponha a implementação.
2. **Avance em passos pequenos.** Uma função ou um trecho de cada vez, com explicação. Nada de despejar um sistema inteiro de uma vez.
3. **Mantenha a lógica de cálculo separada do frontend** (ver Seção 5).
4. **Documente tudo** — especialmente os notebooks (ver Seção 8).
5. **Garanta flexibilidade de entrada e saída** (CSV/Excel na entrada; notebook hoje, dashboard depois na saída).
6. Ao propor algo, ofereça **as opções e o trade-off em linguagem simples**, e deixe o usuário decidir.
7. Se uma instrução do usuário parecer ambígua, **pergunte** em vez de adivinhar.
8. Ofereça sempre alternativas para o usuário.
9. Identifique eventuais pontos cegos nas sugestões colocadas pelo usuário.

---

## 4. Domínio: o modelo DDF (glossário para uso consistente)

Use estes termos de forma consistente. Explique-os ao usuário sempre que útil.

| Termo | Significado em linguagem simples |
|---|---|
| **DMU** (Decision Making Unit) | Cada "unidade" sendo avaliada (ex.: uma fábrica, um porto, uma linha de produção). |
| **Inputs** | O que a unidade consome para produzir (ex.: mão de obra, energia, capital). |
| **Outputs (produtos)** | O que a unidade entrega (ex.: peças produzidas, toneladas movimentadas). |
| **Outputs indesejáveis** | Saídas ruins que se quer reduzir (ex.: refugo, poluição, produtos defeituosos). A DDF trata bem este caso. |
| **Fronteira de eficiência** | A "régua" formada pelas melhores unidades; quem está na fronteira é eficiente. |
| **Vetor direcional `g`** | A direção em que se busca melhorar (ex.: aumentar outputs e reduzir inputs ao mesmo tempo). É o que diferencia a DDF dos modelos DEA clássicos. |
| **Distância direcional / β (beta)** | O "quanto" a unidade pode melhorar naquela direção. β = 0 significa eficiente; β > 0 indica o grau de ineficiência. |

> Cada DMU é avaliada resolvendo **um problema de programação linear (PL)**, um por unidade.

---

## 5. Princípios de arquitetura (camadas)

O sistema é dividido em camadas com responsabilidades claras. **A camada de cálculo não conhece o frontend.**

```
┌─────────────────────────────────────────────┐
│  FRONTEND (intercambiável)                    │
│  • Hoje: Jupyter Notebooks                    │
│  • Depois: app Streamlit                       │
│  → Apenas CHAMA as funções da biblioteca       │
└───────────────┬───────────────────────────────┘
                │
┌───────────────▼───────────────────────────────┐
│  BIBLIOTECA (núcleo, em arquivos .py)          │
│  • io     → ler CSV/Excel, salvar resultados   │
│  • core   → cálculos DDF/DEA                     │
│  • viz    → gráficos reutilizáveis              │
│  • utils  → validações e preparação dos dados   │
└────────────────────────────────────────────────┘
```

Regra de ouro: **se eu quiser trocar o notebook por um app web amanhã, nenhuma fórmula de cálculo deve precisar mudar.** A biblioteca é o coração; os frontends são "casca".

---

## 6. Estrutura de pastas (proposta — confirmar antes de criar)

```
pandea/
├── CLAUDE.md                 # este arquivo
├── pyproject.toml            # dependências, e o grupo "trabalho" fora do servidor (ver Seção 29)
├── uv.lock                   # as versões exatas, escritas pelo uv
├── .python-version           # 3.14
├── README.md                 # como usar, em linguagem leiga
│
├── src/
│   └── pandea/                # a BIBLIOTECA (núcleo)
│       ├── __init__.py
│       ├── io.py             # leitura flexível (CSV/Excel) e gravação
│       ├── core.py           # cálculo do modelo DDF
│       ├── viz.py            # funções de visualização reutilizáveis
│       └── utils.py          # apoio (validações, mensagens amigáveis)
│
├── data/                     # dados de exemplo (CSV/Excel)
├── notebooks/
│   ├── 01_entrada_dados.ipynb     # carregar e conferir dados
│   └── 02_analise_resultados.ipynb # rodar DDF e visualizar
├── outputs/                  # resultados gerados (planilhas, gráficos)
└── app/                      # FUTURO: frontend Streamlit
    └── app.py
```

> **STATUS:** o usuário criará as pastas pessoalmente. Os arquivos `.py` estão sendo entregues soltos e devem ser movidos para `src/pandea/` conforme indicado no cabeçalho de cada um.

---

## 7. Stack tecnológica recomendada

| Ferramenta | Para quê (em linguagem simples) | Status |
|---|---|---|
| **pandas** | Trabalhar com tabelas de dados (como um Excel dentro do Python). | Em uso |
| **numpy** | Cálculos numéricos por trás dos panos. | Em uso (via pandas) |
| **PuLP** | Resolver a programação linear da DDF. **ESCOLHIDO** (em vez de scipy) pela legibilidade — o código fica parecido com as fórmulas dos slides, o que facilita conferir. | Em uso |
| **plotly** | Gráficos **interativos** que funcionam igual em notebook e em Streamlit. | Em uso (viz.py) |
| **matplotlib** | Alternativa para gráficos estáticos mais simples, quando necessário. | Usado só para prévias de imagem fora do notebook; não faz parte da biblioteca |
| **jupyter / nbformat / nbconvert** | Rodar e gerar os notebooks. | Em uso |
| **streamlit** | Frontend web — **só na fase futura**. | Etapa futura |
| **uv** | Gerenciar o ambiente e as dependências. | Do usuário |
| **openpyxl** | Permite ao pandas ler/escrever arquivos Excel (.xlsx). | Em uso (via pandas) |

> Não instalar tudo de uma vez. Adicionar dependências **conforme a necessidade**, explicando para que serve cada uma.

---

## 8. Padrão de notebooks (entrada e saída)

Todo notebook deve ser **autoexplicativo**, de modo que um leigo consiga operá-lo sozinho. Estrutura mínima:

1. **Célula Markdown de título e objetivo** — o que este notebook faz, em 2–3 frases.
2. **Markdown "O que você precisa"** — quais arquivos/dados são necessários e em que formato.
3. **Célula de configuração** — caminho do arquivo de entrada (CSV ou Excel), bem sinalizado para o usuário trocar.
4. **Markdown antes de cada bloco de código** explicando, em português simples, o que aquele bloco faz e o que esperar como resultado.
5. **Conferência dos dados** — mostrar as primeiras linhas e validar colunas, com mensagens amigáveis se algo estiver errado.
6. **Execução** — chamar as funções da biblioteca `pandea` (o notebook **não** contém fórmulas de cálculo; apenas chama a biblioteca).
7. **Visualização** — gráficos intuitivos com legenda e interpretação em texto ("este gráfico mostra que...").
8. **Markdown de conclusão** — como ler os resultados e onde os arquivos foram salvos.

Comentários no código também em português e em linguagem acessível.

---

## 9. Padrões de código

- **Funções pequenas, com nomes claros em português** quando possível (ex.: `ler_dados`, `calcular_ddf`, `plotar_eficiencia`).
- **Docstring em cada função** explicando, em linguagem simples: o que faz, o que recebe, o que devolve, e um exemplo.
- **Mensagens de erro amigáveis** (ex.: "A coluna 'output' não foi encontrada na planilha. Verifique o nome das colunas.").
- Validar a entrada antes de calcular (arquivo existe? colunas certas? números válidos?).
- Evitar "esperteza" desnecessária: **clareza > concisão**.
- A função de leitura deve **detectar automaticamente** se o arquivo é `.csv` ou `.xlsx` e tratar os dois.
- As funções de visualização devem **retornar a figura** (para o notebook exibir e o Streamlit também conseguir usar), em vez de só desenhar na tela.

---

## 10. Fluxo de trabalho com a IA (passo a passo)

Para cada nova tarefa, a IA segue este ciclo:

1. **Entender** — reformula o pedido com suas próprias palavras e lista o que entendeu.
2. **Perguntar** — faz as perguntas necessárias (formato dos dados, colunas, direção `g`, etc.).
3. **Confirmar** — espera o "ok" do usuário. *(Não pula esta etapa.)*
4. **Propor** — descreve a solução em linguagem simples, com exemplo do resultado esperado.
5. **Implementar** — apenas depois de confirmado, e em passos pequenos.
6. **Explicar** — comenta o que o código faz e como rodá-lo.
7. **Documentar** — atualiza notebook/README conforme necessário.

---

## 11. Definição de "pronto" (checklist de qualidade)

Um entregável só está pronto quando:

- [ ] A lógica de cálculo está na biblioteca `.py`, **não** no notebook/frontend.
- [ ] Lê CSV **e** Excel sem o usuário precisar mudar código.
- [ ] Tem documentação Markdown suficiente para um leigo operar sozinho.
- [ ] Os gráficos têm título, legenda e uma frase de interpretação.
- [ ] Foi explicado ao usuário em linguagem simples, com exemplo.
- [ ] Funciona em notebook hoje e é reaproveitável no Streamlit amanhã.

---

## 12. Idioma e tom

- Todas as respostas, comentários, docstrings e textos de notebook **em português (Brasil)**.
- Tom **didático, paciente e direto**. Tratar o usuário como um engenheiro inteligente que está aprendendo a ferramenta — não como um programador experiente.

---

# ===========================================================================
# REGISTRO DE DECISÕES E PROGRESSO  (atualizado em 27/06/2026)
# ===========================================================================

Esta seção registra o que já foi decidido e construído, para permitir retomar
o trabalho sem refazer o raciocínio. As seções acima foram ajustadas onde uma
premissa deixou de ser "a confirmar" e passou a ser "confirmada".

## 13. Decisões de premissa já fechadas

| Tema | Decisão | Observação |
|---|---|---|
| **Definição de DDF** | Directional Distance Function (eco-eficiência) | Conforme slides da Profa. Lidia / artigo Picazo-Tadeo et al. (2012). |
| **Abrangência do modelo** | **Caso GERAL** | Aceita inputs + outputs desejáveis + outputs indesejáveis em qualquer combinação. O modelo dos slides (só valor agregado + pressões) vira um caso particular. |
| **Retornos de escala** | **Configurável: CRS ⇄ VRS** | Parâmetro `retornos` na função de cálculo. VRS acrescenta a restrição de que os lambdas somam 1. |
| **Vetor `g`** | **Configurável** | Modos previstos: própria DMU (β em %), vetor de uns (β em unidades), média, ou customizado. (Implementado até agora: o equivalente à própria DMU, embutido na formulação dos slides.) |
| **Orientação inicial** | **Orientação C** (slides) | Melhorar outputs desejáveis (aumentar) E indesejáveis (reduzir) ao mesmo tempo. Outras orientações (A, B, etc.) ficam para depois, reaproveitando a mesma estrutura. |
| **Tratamento dos inputs** | **Opção (ii): caso geral COM restrição de inputs** | A unidade-modelo não pode gastar mais input que a avaliada: `Σ zₖ·xₖ ≤ x_o`. (Os slides, na orientação C, não trazem inputs; aqui incluímos porque os dados reais os têm.) |
| **Disponibilidade dos indesejáveis** | **Forte** (para começar) | A "fraca" (*weak disposability*) entra depois como opção, sem retrabalho — é a troca de uma desigualdade por igualdade no PL. |
| **Solver** | **PuLP** | Escolhido sobre scipy pela legibilidade e rastreabilidade contra as fórmulas. |
| **Identificação das colunas** | **Configuração explícita** | O usuário lista quais colunas são id/input/output bom/indesejável, em vez de o sistema adivinhar por prefixo no nome. |
| **Formato de saída da preparação** | **Pacote único organizado** (`DadosDDF`) | "Gavetas" etiquetadas: `nomes_dmus`, `inputs`, `outputs_bons`, `outputs_indesejaveis`. |
| **Estrutura de pastas** | Usuário cria depois | Arquivos `.py` entregues soltos, com o destino indicado no cabeçalho. |
| **Gráfico de barras (β)** | **Ordenado, com foco nas "piores N"** | Barras da mais ineficiente para a menos; parâmetro `piores_n` para focar em bases grandes. Cores: verde = eficiente, amarelo = fracamente eficiente, vermelho = ineficiente, com legenda em cima. |
| **β no rótulo do gráfico** | **Porcentagem** | Ex.: 0,70 → "70%". Válido nesta orientação (g proporcional à própria DMU). Quando entrarem outros modos de g, essa leitura precisará ser revista. |
| **Organização dos notebooks** | **Independentes** | Cada notebook lê e prepara os dados sozinho (não dependem de rodar um antes do outro). A configuração de colunas se repete, o que também é didático. |
| **Gráfico da fronteira** | **Eixos configuráveis; cor real + linha da fatia; pontos rotulados** | Padrão Produção × Emissões. Pontos coloridos pela eficiência real (β) + linha da fronteira da fatia 2D + aviso visível da limitação de 2 dimensões. |
| **Gravação de resultados** | **Relatório completo (dados + β); Excel e CSV; β cru + %** | Função `salvar_resultados`. Excel é o formato sugerido. Cria a pasta `outputs/` sozinha. |
| **Zeros e negativos** | **Zero: aceito (sem aviso). Negativo: TRANSLAÇÃO** | Resposta da Profa. Lidia por e-mail (27/06): zeros não têm problema; negativos NÃO bloqueiam — fazer translação de eixos (somar constante a toda a variável), o que **obriga VRS** e **tira aquela variável do vetor direcional** (não recebe β). Constante adotada = \|mínimo\|+1 (menor valor vira 1). |

## 14. O que já foi construído e testado

Todas as funções abaixo foram testadas com a planilha real `Dados_DDF_primeiro_teste.xlsx`
(12 produtores A–L; inputs: Fertilizantes, Pesticidas; outputs bons: Produção, Vendas;
output indesejável: Emissões).

> ⚠️ **HISTÓRICO (01/08/2026):** essa planilha agrícola **não está mais no repositório**
> e os dados do projeto passaram a ser os dados de navios. A descrição das funções abaixo
> continua correta — só os dados de exemplo mudaram. Ver Seções 22 e 23.

**`io.py`**
- `ler_dados(caminho, linhas_a_pular=0, aba=0)` — lê CSV ou Excel (detecção automática
  pela extensão), permite pular linhas de lixo no topo, escolher aba do Excel.
  Mensagens amigáveis para arquivo inexistente, extensão desconhecida e aba inexistente
  (esta lista as abas disponíveis).
- `salvar_resultados(resultado, caminho, dados=None)` — grava a tabela de β em Excel ou CSV
  (detecção pela extensão); cria a pasta de destino se não existir; acrescenta coluna
  `beta_percentual`; se `dados` for informado, junta os dados originais ao resultado (relatório
  completo). Confirma o caminho salvo. CSV usa utf-8-sig (acentos corretos no Excel).

**`utils.py`**
- `limpar_nomes_colunas(tabela)` — remove espaços sobrando dos nomes de coluna,
  inclusive o espaço "invisível" `\xa0` (encontrado em "Produção" na planilha real).
- `DadosDDF` (dataclass) — o "pacote" com gavetas `nomes_dmus`, `inputs`,
  `outputs_bons`, `outputs_indesejaveis` e `variaveis_transladadas` (dict: variável → constante
  somada; vazio se não houve translação).
- `classificar_variaveis(tabela, coluna_id, inputs, outputs_bons, outputs_indesejaveis)`
  — confere e organiza as colunas por papel. ERROS (interrompem): coluna citada que não
  existe; coluna em papel duplo; coluna numérica com texto. TRATAMENTO de **negativos**:
  aplica TRANSLAÇÃO (soma \|mínimo\|+1 à variável, registra em `variaveis_transladadas`, avisa).
  **Zeros** são aceitos sem aviso. AVISO: poucas unidades para o nº de variáveis (regra 3× de DEA).

**`core.py`**
- `calcular_ddf(dados, retornos="VRS")` — calcula o β de cada DMU pela DDF, orientação C,
  caso geral com inputs, usando PuLP. Devolve tabela: `DMU | beta | situacao`.
  Resolve um problema de PL por unidade. Trata também o caso de solução não-ótima.
  TRANSLAÇÃO: se `dados.variaveis_transladadas` não estiver vazio, força VRS (avisa se o
  usuário pediu CRS) e remove as variáveis transladadas do vetor direcional — o fator (1±β)
  delas vira 1 fixo (entram como referência, não recebem melhoria).

**`viz.py`**
- `plotar_betas(resultado, piores_n=None, titulo=None)` — gráfico de barras (Plotly) do β
  de cada DMU, ordenado da mais ineficiente para a menos. Verde = eficiente, amarelo = fracamente eficiente, vermelho =
  ineficiente; β no rótulo em %, valor cru no hover. `piores_n` foca nas N piores.
  RETORNA a figura (serve a notebook e a Streamlit). Valida se a tabela tem as colunas certas.
- `plotar_fronteira(dados, resultado, eixo_x="Emissões", eixo_y="Produção", titulo=None)` —
  gráfico de dispersão (Plotly) estilo slides: cada DMU é um ponto em 2 variáveis (eixos
  configuráveis), colorido pela situação REAL (β); traça a linha da "fronteira da fatia 2D" e
  inclui aviso visível de que mostra só 2 das variáveis (a eficiência vem do cálculo completo).
  RETORNA a figura. Mensagem amigável se o nome do eixo não existir.

**Notebooks (pasta `notebooks/`), todos executados de ponta a ponta sem erro:**
- `01_entrada_dados.ipynb` — versão didática, parte 1: ler → limpar → classificar/conferir.
- `02_analise_resultados.ipynb` — versão didática, parte 2: calcular → tabela → gráfico de
  barras → gráfico da fronteira → salvar resultados → interpretação. Independente.
- `00_analise_completa.ipynb` — versão condensada "tudo em um", com uma única célula de
  configuração no topo (inclui eixos da fronteira e nome do arquivo de saída). Mesmo
  resultado das versões didáticas. Prefixo `00` para ficar no topo.

**Fluxo completo já funcional:**
```
ler_dados → limpar_nomes_colunas → classificar_variaveis → calcular_ddf → plotar_betas
  io.py          utils.py               utils.py              core.py      + plotar_fronteira (viz.py)
                                                                          → salvar_resultados (io.py)
```

## 15. Resultados de referência (planilha agrícola — HISTÓRICO)

> ⚠️ Estes números são da planilha agrícola de teste, que **saiu do projeto**.
> Servem só como registro do primeiro cálculo. Os valores de referência **vigentes**
> estão na Seção 23.

Primeiro cálculo registrado (orientação C, com inputs), para comparação futura:

- **VRS** — eficientes (β=0): A, B, C, E, G, J, L. Ineficientes: D (0,36), F (0,54),
  H (0,25), I (0,70), K (0,02).
- **CRS** — eficientes (β=0): A, B, C, G. Demais ineficientes; destaque para I (0,77)
  como a mais distante da fronteira.

> Nota: 7 de 12 eficientes no VRS é coerente com o aviso da regra 3× (base de teste pequena).
> Espera-se melhor discriminação nos dados reais, que terão mais DMUs.

## 16. Pendências e próximos passos

**A visualização está COMPLETA** (barras + fronteira) e a **gravação de resultados** também.
O sistema roda de ponta a ponta pelos notebooks (lê → prepara → calcula → 2 gráficos → salva).

**Validação recomendada (importante para o trabalho):**
- Conferir um ou dois β contra um resultado-gabarito da Profa. Lidia (software/exemplo de aula),
  para garantir que a formulação adotada bate com a esperada na disciplina.
- ✅ RESOLVIDO (e-mail de 27/06): a professora confirmou que zeros não têm problema e que
  negativos devem ser tratados por TRANSLAÇÃO de eixos (com VRS, e a variável fora da direção).
  Já implementado em utils.py + core.py.

**Frentes ainda abertas (todas opcionais):**
- **Acabamento dos gráficos quando há translação:** os gráficos não avisam que uma variável foi
  transladada (e que o β passou a se referir só às outras). Vale adicionar uma nota quando
  `variaveis_transladadas` não estiver vazio — útil se for usar dados negativos de verdade.
- **README.md** em linguagem leiga (o "manual" do projeto) — bom candidato a próximo passo
  para deixar o projeto apresentável para entrega.
- `.gitignore` incluindo `outputs/` (resultados gerados não devem ir ao repositório público;
  podem conter dados sensíveis).
- **Ajuste opcional na `salvar_resultados`:** transformar o `PermissionError` (arquivo aberto
  no Excel) numa mensagem amigável. (Erro encontrado em uso real e contornado fechando o Excel.)
- Outras orientações além da C (a inputs, a outputs bons, a um indesejável específico, etc.).
- Modos alternativos do vetor `g` (uns, média, customizado) — lembrar de revisar a leitura
  do β em % nos gráficos quando isso for feito.
- Disponibilidade fraca dos indesejáveis.
- Frontend Streamlit (fase futura).

## 17. O que foi concluído na sessão de 25/06/2026

- **`viz.py`** com `plotar_betas` (gráfico de barras dos β), testado na planilha real.
  Plotly e (para prévias) matplotlib instalados nesta sessão.
- **Três notebooks** criados e executados de ponta a ponta sem erro: `01_entrada_dados`,
  `02_analise_resultados` (versão didática em duas partes) e `00_analise_completa`
  (versão condensada "tudo em um").
- Confirmado que a estrutura de pastas sugerida (`src/pandea/`, `data/`, `notebooks/`)
  funciona: os notebooks importam a biblioteca e rodam o fluxo inteiro.
- Decisões registradas na Seção 13: gráfico ordenado com `piores_n`, β em % no rótulo,
  notebooks independentes.

## 18. O que foi concluído na sessão de 26/06/2026

- **`plotar_fronteira`** adicionada ao `viz.py` — gráfico conceitual estilo slides (fatia 2D),
  eixos configuráveis, pontos coloridos pela eficiência real + linha da fronteira da fatia +
  aviso da limitação 2D. Testado na planilha real. (Bug corrigido no caminho: faltava
  `import pandas` no topo do viz.py — resolvido.)
- **`salvar_resultados`** adicionada ao `io.py` — grava relatório completo (dados + β) em
  Excel/CSV, cria `outputs/` sozinha, inclui β em %. Testada nos dois formatos.
- **Notebooks 02 e 00 atualizados** com as células de gráfico da fronteira e de gravação;
  o 00 ganhou `EIXO_X`/`EIXO_Y`/`ARQUIVO_SAIDA` na configuração do topo. Os três notebooks
  foram reexecutados de ponta a ponta sem erro (2 gráficos Plotly cada, arquivo salvo OK).
- Observado, ao construir o gráfico da fronteira, um bom material para o relatório: algumas
  DMUs eficientes (ex.: G) aparecem longe da fronteira da fatia Produção×Emissões porque são
  eficientes por outras variáveis — ilustra por que a DDF multidimensional não se reduz a 2D.

## 19. O que foi concluído na sessão de 27/06/2026

- **Verificação na fonte:** o "PDF" dos slides no projeto era, na verdade, um arquivo ZIP
  com 13 imagens (.jpeg) + textos (.txt). Lido e conferido. A formulação da orientação C
  (slide 13) bate com a implementação; o gráfico (slide 8) confirma domínio positivo;
  os slides NÃO tratam explicitamente de zeros/negativos.
- **`classificar_variaveis` ajustada** (utils.py): separou o antigo aviso genérico em dois
  comportamentos — **negativos agora BLOQUEIAM** (erro com coluna + unidades afetadas, pois
  são inválidos nesta formulação proporcional) e **zeros AVISAM** de forma específica
  (coluna + unidades, explicando a possível distorção do β). Testado com casos propositais
  de zero e de negativo; planilha real segue passando normalmente.
- Docstring e numeração de passos da função atualizadas.
- Registrada (Seção 16) a pergunta a fazer à professora sobre o domínio dos dados.

> ATENÇÃO p/ retomada: o `utils.py` foi alterado nesta sessão — garantir que a versão em
> `src/pandea/utils.py` seja a nova. Os notebooks não mudaram (chamam a função do mesmo jeito).

## 20. O que foi concluído na sessão de 27/06/2026 (parte 2 — translação)

Contexto: a Profa. Lidia respondeu por e-mail à pergunta sobre zeros/negativos.
Decisão dela: zeros OK; negativos → translação de eixos, com VRS e a variável fora
da direção. O bloqueio de negativos da parte 1 desta data foi SUBSTITUÍDO por isto.

- **`utils.py`:** negativos agora geram TRANSLAÇÃO (soma \|mínimo\|+1 à variável inteira,
  menor valor vira 1), registrada em `DadosDDF.variaveis_transladadas`. Aviso explica o
  que foi feito e as consequências. Aviso de zeros REMOVIDO (professora disse que zero é OK).
  `DadosDDF` ganhou a gaveta `variaveis_transladadas` (dict).
- **`core.py`:** se há translação, força VRS (avisa se o usuário pediu CRS) e remove a(s)
  variável(is) transladada(s) do vetor direcional — o fator (1±β) delas vira 1 fixo.
- **Testado:** com negativos propositais em Emissões (D, H), a translação some +6, o CRS é
  trocado por VRS com aviso, e o cálculo roda. Efeito teórico correto: D e H, que tinham
  folga via emissões, viram eficientes quando Emissões sai da direção (β passa a medir só
  as outras variáveis). Planilha real (sem negativos) segue idêntica ao histórico.
- Constante de translação adotada: \|mínimo\|+1 (decisão registrada na Seção 13).

> ATENÇÃO p/ retomada: `utils.py` E `core.py` mudaram nesta parte. O `DadosDDF` tem campo
> novo — qualquer código que monte um DadosDDF "na mão" precisa passar `variaveis_transladadas`.
> Os notebooks não mudaram (chamam as funções do mesmo jeito).

## 21. Sessão de 01/08/2026 — desenvolvimento passa a ser local

Até aqui o projeto era desenvolvido no Claude web. A partir desta data o repositório é
clonado do GitHub e trabalhado na máquina, com ambiente virtual próprio.

**Ambiente verificado — o fluxo completo roda de ponta a ponta:**

| Item | Versão |
|---|---|
| Python | 3.14.0 |
| pandas | 3.0.5 |
| PuLP | 3.3.2 |
| plotly | 6.9.0 |
| openpyxl | 3.1.5 |
| jupyter | 1.1.1 |

> **Sobre o pandas 3:** o projeto nasceu na linha 2.x do pandas e o ambiente local subiu
> para a 3.0.5, que traz mudanças incompatíveis conhecidas. **Nada quebrou.** Foi testado
> o caminho inteiro — `ler_dados` → `limpar_nomes_colunas` → `classificar_variaveis` →
> `calcular_ddf` (VRS e CRS) → `plotar_betas` + `plotar_fronteira` → `salvar_resultados` —
> nas duas planilhas, sem erro nem aviso de depreciação.

Para recriar o ambiente:

```
python -m venv .venv
.venv\Scripts\activate
pip install pandas pulp plotly openpyxl jupyter
```

> Desde 03/10/2026 o ambiente é montado pelo uv, com `uv sync --group trabalho`. Ver Seção 29.

## 22. Dados reais (navios) — substituem a planilha agrícola

Os arquivos em `data/` **não são** os dados agrícolas das Seções 14 e 15. São dados de
operação de navios:

| Coluna | Papel adotado |
|---|---|
| `Navio` | identificação do navio (só em `DMUs_Inputs_Outputs.xlsx`) |
| `Ano` | ano da observação (idem) |
| `DMU` | rótulo da unidade avaliada (A–W) |
| `Custos operacionais ($)` | input |
| `Tempo de parada (dias)` | input |
| `Quantidade de gás queimado (mmscf)` | output **indesejável** |
| `Quantidade de barris produzidos` | output **desejável** |

- **`DMUs_Inputs_Outputs.xlsx`** — 23 DMUs. É um painel de **6 navios × 4 anos (2020–2023)**,
  com uma combinação ausente. Cada linha navio-ano é tratada como uma DMU distinta.
- **`DMUs_Inputs_Outputs_Teste_Inicial.xlsx`** — 20 DMUs, sem as colunas `Navio`/`Ano`.

> ⚠️ **A CONFIRMAR com a usuária:** a classificação da tabela acima foi **inferida pelos
> nomes das colunas**, não confirmada. Os resultados da Seção 23 dependem dela. Se algum
> papel estiver trocado, os β mudam.

> ⚠️ **Ponto cego a discutir no relatório:** tratar cada par navio-ano como DMU independente
> supõe que o mesmo navio em 2020 e em 2023 são unidades comparáveis entre si (DEA em painel
> *pooled*). É uma escolha legítima, mas precisa ser justificada — e existem alternativas:
> rodar a DDF ano a ano, ou usar índice de Malmquist para separar mudança de eficiência
> (a unidade melhorou) de mudança de fronteira (a tecnologia do setor melhorou).

> **Regra 3× de DEA:** com 4 variáveis, o mínimo confortável seria ~12 DMUs. As duas
> planilhas passam (23 e 20), mas com folga pequena — a proporção alta de eficientes
> (8 de 23 no VRS) é o sintoma esperado disso.

## 23. Resultados de referência — dados reais (PROVISÓRIO)

Orientação C, caso geral com inputs, sem translação (não há negativos nos dados).
Gerados em 01/08/2026 no ambiente da Seção 21.

> ⚠️ **PROVISÓRIOS.** Dependem da classificação de colunas da Seção 22, que foi inferida
> e **ainda não foi confirmada com a Profa. Lidia** (pendência aberta em 01/08/2026).
> Enquanto isso: servem para detectar regressão (se um ajuste no cálculo mudar estes
> números sem motivo, algo quebrou), mas **não devem ser citados no relatório** nem
> tratados como resultado final. Assim que a classificação for confirmada, regerar esta
> seção e trocar o título para VIGENTE.

**`DMUs_Inputs_Outputs.xlsx` (23 DMUs)**

| DMU | β VRS | β CRS | | DMU | β VRS | β CRS |
|---|---|---|---|---|---|---|
| A | 0,0000 | 0,0611 | | M | 0,1489 | 0,2494 |
| B | 0,3579 | 0,4855 | | N | 0,0055 | 0,1734 |
| C | 0,0234 | 0,1162 | | O | 0,2356 | 0,2862 |
| D | 0,0000 | 0,0000 | | P | 0,1646 | 0,2200 |
| E | 0,0000 | 0,0000 | | Q | 0,1433 | 0,1438 |
| F | 0,2373 | 0,2467 | | R | 0,0000 | 0,0000 |
| G | 0,4536 | 0,4932 | | S | 0,0000 | 0,0000 |
| H | 0,1748 | 0,3985 | | T | 0,0000 | 0,0000 |
| I | 0,0000 | 0,0374 | | U | 0,3805 | 0,4336 |
| J | 0,0551 | 0,0743 | | V | 0,1973 | 0,2824 |
| K | 0,0284 | 0,0359 | | W | 0,0000 | 0,0000 |
| L | 0,1358 | 0,1470 | | | | |

- **VRS:** 8 eficientes — A, D, E, I, R, S, T, W. Mais distante da fronteira: **G (0,4536)**.
- **CRS:** 6 eficientes — D, E, R, S, T, W. Mais distante da fronteira: **G (0,4932)**.

**`DMUs_Inputs_Outputs_Teste_Inicial.xlsx` (20 DMUs)**

- **VRS:** 9 eficientes — B, C, D, H, I, R, S, T, W. Pior: **G (0,4338)**.
- **CRS:** 6 eficientes — C, D, R, S, T, W. Pior: **G (0,4932)**.

> Leitura: como esperado, o CRS é mais exigente que o VRS (menos unidades eficientes),
> e **G é a unidade mais ineficiente nas duas planilhas e nos dois modelos** — bom
> candidato a caso de estudo no relatório.

## 24. Pendências abertas nesta migração (01/08/2026)

Encontradas ao montar o ambiente local, **ainda não resolvidas**:

1. **Os notebooks não rodam como estão.** Os três apontam para
   `../data/Dados_DDF_primeiro_teste.xlsx`, que não existe mais, e trazem a configuração
   de colunas agrícola. Precisam apontar para os dados de navios e usar a classificação
   da Seção 22.
   ✅ Resolvido em 08/08/2026 — ver Seção 26. (Correção do registro: o `00` **já** tinha
   sido atualizado para os navios; só o `01` e o `02` estavam presos na planilha agrícola.)
2. **Não existe `.gitignore`.** Por isso entraram no repositório: `__pycache__/*.pyc`,
   três pastas `.ipynb_checkpoints/` e o arquivo de trava do Excel
   `~$DMUs_Inputs_Outputs_Teste_Inicial.xlsx`. Nada disso deveria ser versionado.
   ✅ Resolvido em 08/08/2026 — ver Seção 25.
3. **`outputs/resultados_ddf.xlsx` está versionado** — a Seção 16 já previa que resultados
   gerados não devem ir para o repositório.
   ✅ Resolvido em 08/08/2026 — ver Seção 25.
4. **Falta `requirements.txt`** (ou o `pyproject.toml` previsto na Seção 6). Hoje não há
   como outra pessoa reproduzir o ambiente sem adivinhar as dependências.
   ✅ Resolvido em 08/08/2026 — ver Seção 26.
5. **Falta `src/pandea/__init__.py`.** Os imports funcionam por *namespace package*, mas é
   frágil — basta uma mudança de caminho para quebrar.
   ✅ Resolvido em 08/08/2026 — ver Seção 26.
6. **`README.md` está praticamente vazio** (39 bytes). A Seção 16 já listava o README
   em linguagem leiga como próximo passo para deixar o projeto apresentável.
   ✅ Resolvido em 01/08/2026 — o README em linguagem leiga foi escrito.

## 25. Sessão de 08/08/2026 — o projeto vira PANDEA

O projeto mudou de nome: **`sistema-ddf` → `PANDEA`**. A troca foi feita em todas as camadas,
não só no título:

| Camada | Antes | Agora |
|---|---|---|
| Repositório GitHub | `sistema-ddf` | `pandea` (o GitHub mantém redirect do nome antigo) |
| Pasta local | `C:\Users\julia\dev\sistema-ddf` | `C:\Users\julia\dev\pandea` |
| Biblioteca | `src/ddf/` | `src/pandea/` |
| Import nos notebooks | `from ddf.core import ...` | `from pandea.core import ...` |

- **Nenhuma fórmula foi tocada.** A mudança é de nome e de caminho; `core.py`, `io.py`,
  `utils.py` e `viz.py` mantêm o mesmo comportamento. Os nomes das funções não mudaram
  (`calcular_ddf` continua `calcular_ddf` — DDF é o nome do *modelo*, não do projeto).
- **O `.venv` foi recriado.** Um ambiente virtual guarda o caminho absoluto da pasta onde
  foi criado; renomear a pasta o quebra. Se em algum momento a pasta mudar de lugar de novo,
  apagar `.venv` e refazer pelo passo da Seção 21 é o caminho.
**Limpeza do versionamento, feita na mesma sessão** (pendências 2 e 3 da Seção 24):

Criado o `.gitignore` e tirados do versionamento — **sem apagar nada do disco**, via
`git rm --cached`: as três pastas `.ipynb_checkpoints/`, `src/pandea/__pycache__/`,
`outputs/resultados_ddf.xlsx` e o arquivo de trava do Excel. Os autosaves do Jupyter eram
a última coisa no repositório ainda dizendo `from ddf.…` — foram removidos em vez de
editados, porque nunca deveriam ter sido versionados.

O repositório passou a versionar **13 arquivos**: os quatro `.py` da biblioteca, os três
notebooks, as duas planilhas de dados, `README.md`, `CLAUDE.md`, `.gitignore` e
`.gitattributes`.

**Verificação do rename** (rodada antes do commit, no ambiente novo): o fluxo completo
`ler_dados → limpar_nomes_colunas → classificar_variaveis → calcular_ddf (VRS) →
plotar_betas + plotar_fronteira` foi executado sobre `DMUs_Inputs_Outputs.xlsx` importando
pelo pacote `pandea`. Os **23 β bateram com a referência da Seção 23** (tolerância 5e-4),
com os mesmos 8 eficientes (A, D, E, I, R, S, T, W). A troca de nome não moveu nenhum número.

> Continuam abertas, da Seção 24: os notebooks apontando para a planilha antiga (1),
> a falta de `requirements.txt` (4) e de `src/pandea/__init__.py` (5).

## 26. Sessão de 08/08/2026 (parte 2) — o projeto passa a rodar por clique

Fechadas as pendências 1, 4 e 5 da Seção 24. Com isso a Seção 24 não tem mais nada em aberto.

**Notebooks apontando para os dados certos.** Só as células de configuração foram editadas —
nenhuma fórmula, nenhuma chamada de função.

| Notebook | O que estava | O que ficou |
|---|---|---|
| `00_analise_completa` | `DMUs_Inputs_Outputs_Teste_Inicial.xlsx` (20 DMUs) | `DMUs_Inputs_Outputs.xlsx` (23 DMUs) |
| `01_entrada_dados` | planilha agrícola + colunas agrícolas | navios + classificação da Seção 22 |
| `02_analise_resultados` | idem, mais os eixos da fronteira em `Emissões`/`Produção` | idem, eixos em gás queimado × barris produzidos |

> Correção do registro: a pendência 1 dizia que **os três** notebooks apontavam para a
> planilha agrícola. O `00` já tinha sido atualizado; o problema era no `01` e no `02`.
> Os três foram padronizados na base principal de 23 DMUs — antes o `00` usava a menor,
> o que fazia os notebooks darem resultados diferentes entre si sem motivo aparente.

**`src/pandea/__init__.py`** criado. Antes os imports funcionavam por *namespace package*
(o Python aceita pasta sem `__init__`), o que era frágil. O arquivo só tem docstring e
`__version__` — nenhum import, para não mudar o comportamento de quem faz
`from pandea.core import ...`.

**`requirements.txt`** criado com as cinco dependências diretas, em versão **mínima**
(`>=`) e não travada, com a versão testada anotada em comentário ao lado. O README passou
a mandar `pip install -r requirements.txt`.

**Verificação:** os três notebooks foram executados de ponta a ponta com
`jupyter nbconvert --execute` — **zero células com erro**, 23 unidades lidas, e os mesmos
8 eficientes (A, D, E, I, R, S, T, W) nos dois notebooks que calculam. O fluxo também foi
rodado direto pelo interpretador do `.venv`, com os 23 β conferidos contra a Seção 23.

> Fica de pé o aviso da Seção 23: esses β continuam **provisórios** enquanto a
> classificação das colunas não for confirmada com a Profa. Lidia. O projeto rodar não
> quer dizer que o resultado esteja pronto para o relatório.

---

## 27. Sessão de 16/09/2026: nasce a conferência automática, e a porta dos outros modelos

**T1 e T2 da quinzena 3.** Um comando, `pytest`, responde se o motor continua devolvendo os
mesmos números. São dez conferências em uns seis segundos, e elas provam duas coisas
diferentes:

- **`tests/test_gabaritos_ddf.py`**: os 23 índices da base de navios, em CRS e em VRS,
  contra os arquivos de `gabaritos/`, pelas duas portas do cálculo (`calcular_ddf`, que os
  notebooks usam, e `calcular`, que a tela usa). Exigência de diferença zero.
- **`tests/test_instantaneo_ddf.py`**: folgas, alvos e benchmarks contra a pasta nova
  `instantaneos/`, gravada hoje.

**O que estes dois testes provam, escrito com cuidado:** ausência de mudança. Eles comparam
o motor de hoje com o motor de 24/08 e de hoje de manhã. Quem prova correção é a conferência
contra fonte externa, que é outra coisa e está registrada logo abaixo.

**A DDF ganhou gabarito de fonte externa em 16/09/2026.** A base de navios saiu do Projeto
Final de João Pedro de Sousa Soares Castanhola Ferreira (UFF, 2024, orientado pela Profa.
Lidia), e a Tabela 8 dele é exatamente o `data/DMUs_Inputs_Outputs.xlsx`, com os dados já
normalizados. Ele roda três modelos, e o que ele chama de **DDF 2**, com direção de aumentar
os barris e reduzir o gás, é a mesma formulação do PANDEA. Em VRS, **os 23 índices batem nas
duas casas publicadas** e 22 dos 23 conjuntos de benchmarks são idênticos.

**A conversão de escala é o que escondia isso.** O trabalho publica eficiência entre 0 e 1,
e não o β. A relação é `eficiência = (1 - β) / (1 + β)`. Sem ela as duas tabelas parecem
discordar em quase todas as linhas.

A única diferença de benchmark está na DMU O: o motor lista E, T e W, e o trabalho lista E e
W. O λ de T vale 0,000046, um valor que o SIAD corta e que o PANDEA mantém, porque a
tolerância daqui é 1e-6. É diferença de corte, e não de solução, e o teste trata disso com um
corte declarado de 1e-4, em vez de uma exceção para a DMU O.

Essa conferência virou `tests/test_fonte_ddf_navios.py`, com os números publicados em
`gabaritos/ddf_navios_VRS_ferreira2024.csv`. São três dos treze testes, e os únicos que
provam correção. A nota de leitura da fonte, com as três tabelas transcritas, está no
repositório de trabalho, em `areas/dea/gabarito-ddf-navios.md`.

O instantâneo foi gravado **antes da T4**, que é a tarefa que tira as 700 linhas da DDF de
`core.py`. Gravado depois, ele concordaria com o código por construção e não vigiaria nada.

**O teste falha quando deve.** Trocando `(1 - beta)` por `(1 + beta)` na restrição dos
outputs indesejáveis, 17 das 23 unidades foram acusadas, cada uma com nome, valor guardado,
valor novo e diferença. O `core.py` foi restaurado em seguida.

**Duas linhas de precisão, que não são detalhe.** O CSV perdia casas decimais nos dois
sentidos: o pandas grava `9.704618552` para um valor `9.704618552000001`, e o leitor
rápido dele corta casas mesmo quando o arquivo as tem. Resolvido com `float_format` na
gravação e `float_precision="round_trip"` na leitura. Sem isso, a conferência acusa
diferença que o cálculo não tem, e quem investigar vai procurar no motor um erro que está no
arquivo.

**Teto no PuLP:** `pulp>=2.7,<4` no `requirements.txt`. A versão 4 descontinua a criação
direta de `LpVariable` e o solver `PULP_CBC_CMD`, e o `core.py` usa os dois. Sem teto, o
servidor que publica a tela instalaria a versão 4 no dia do lançamento e a tela pararia de
calcular sem ninguém ter mexido em nada. O teto sai quando a migração for feita, com o teste
vigiando.

**T3, no papel antes do código:** [docs/modelo-novo.md](docs/modelo-novo.md) descreve o que
um modelo novo precisa entregar para entrar no motor, o que ele não precisa fazer porque já
existe, e três coisas por resolver antes do BCC. A mais concreta: o passo 3 de `calcular`
troca CRS por VRS quando há variável transladada, e o CCR só existe em CRS, então essa troca
vai montar uma configuração que o próprio contrato recusa. Hoje não acontece porque só a DDF
calcula.

**Fora do código, no repositório de trabalho:** os gabaritos do BCC e do CCR ficaram
resolvidos em 15/09/2026, com os índices publicados reproduzidos em PuLP. Notas de leitura
em `areas/dea/gabarito-bcc-varejo.md` e `areas/dea/gabarito-ccr-ies.md`, no `JuliaOS`.

## 28. Sessões de 24 e 25/09/2026: o BCC entra, a quinzena 4 fecha

A quinzena 4 do cronograma ia de 28/09 a 11/10, e fechou antes de começar. É o Marco 3:
dois modelos na plataforma, e a estrutura comum provada na prática. O plano e o registro
tarefa por tarefa estão no repositório de trabalho, em `projetos/dea-ic/quinzena-4-plano.md`.

**O BCC entrou pela porta da quinzena 3.** `bcc.py` resolve as duas orientações com um
fator radial (φ a outputs, θ a inputs), em duas fases, e guarda o índice entre 0 e 1: 1/φ a
outputs, na convenção do SIAD, e θ a inputs. Entrou com uma linha em `core.RESOLVEDORES` e
outra em `MODELOS_IMPLEMENTADOS`; `calcular` não foi reescrito.

**Os gabaritos entraram antes do código** (T2): quatro casos publicados, calculados no SIAD,
em `gabaritos/`, com as bases em `data/`. Orientado a outputs, o BCC reproduz 171 índices,
os eficientes, as referências, os λ das IES e os 125 alvos do agrupamento 2 do varejo.
Orientado a inputs não há número publicado, e a conferência é por propriedade. A ressalva
está na `gabaritos/README.md`, e não pode sumir do relatório.

**A chave do registro virou `indice_eficiencia`** (T1), o mesmo nome da coluna do resultado.
A coluna `beta` de `calcular_ddf` e as variáveis da PL da DDF continuam com beta.

**A segunda fase do BCC recua o fator aos poucos**, de 1e-9 até 1e-6. Cravado, ele deixava a
PL sem saída em até um terço das unidades; o recuo de 1e-6 de uma vez, que a DDF usa, criava
referências de λ perto de 0,0006 que o SIAD não lista. A DDF não foi mexida.

**A tela aprendeu a leitura dos radiais** (T5): o nome do índice mora em
`contrato.NOME_DO_INDICE`, o gráfico é `viz.plotar_indices_radiais`, com o eixo cortado, e
os alvos mostram as variáveis que o índice move. `plotar_betas` ficou intacto.

**BCC com coluna indesejável é recusado com mensagem** (T6), escrita em
`utils.motivo_sem_tratamento_do_indesejavel` e mostrada pela tela antes de calcular. O
tratamento é a quinzena 5.

**Um defeito da tela, anterior ao BCC, corrigido de passagem:** voltar para a DDF depois de
escolher outro modelo deixava a orientação vazia, porque o Streamlit apaga o valor de um
campo que deixa de ser desenhado. A escolha agora fica guardada fora do campo.

**Três coisas que ficaram anotadas, sem mexer:** a eficiência fraca (a coluna `eficiente`
olha só o índice, e no varejo a inputs três filiais saem 1 com folga; pergunta para a
orientadora); o recuo de uma vez na segunda fase da DDF; e o `ler_dados`, que transforma o
código "001" em 1.

São 56 testes. O que a entrada do BCC ensinou para o CCR está no fim de
`docs/modelo-novo.md`.

## 29. Sessão de 03/10/2026: o pip sai, entra o uv

**O ambiente é montado pelo uv.** As dependências moram em `pyproject.toml`, e as versões
exatas, inclusive as das dependências das dependências, em `uv.lock`, que o uv escreve
sozinho. O `requirements.txt` e o `requirements-dev.txt` saíram. Na máquina de trabalho:

```
uv sync --group trabalho
uv run pytest
uv run streamlit run streamlit_app.py
```

**Por que:** as versões eram mínimas, não travadas, e cada instalação pegava a mais nova do
dia. A máquina de trabalho e o servidor podiam estar em versões diferentes sem ninguém saber.
Com o `uv.lock`, os dois instalam as mesmas, e uma versão nova só entra com
`uv lock --upgrade` seguido do `pytest`.

**O servidor lê o `uv.lock`.** A documentação do Streamlit Community Cloud diz que ele
procura primeiro o `uv.lock`, antes do `requirements.txt`. Por isso as duas listas antigas
saíram, em vez de ficarem como cópia: só a primeira encontrada é lida, e uma cópia
esquecida divergiria em silêncio.

**As ferramentas de trabalho ficam no grupo `trabalho`, e não no `dev`.** O uv instala o
grupo `dev` sem ninguém pedir, e não está documentado se o servidor o pula. Com outro nome, o
Jupyter só entra com `--group trabalho`, e o servidor continua sem ele, que é a decisão de
05/09. Cuidado: `uv sync` sem `--group trabalho` tira o Jupyter e o pytest do ambiente. O
`uv run` não tira.

**O projeto continua sem ser instalado como pacote.** O `pyproject.toml` não tem
`[build-system]`, então o uv não instala o PANDEA no ambiente, e a tela, os notebooks e o
`conftest.py` continuam achando `src/` pelo `sys.path`.

**O teto do PuLP mudou de arquivo**, com o comentário que explica por que existe: está em
`pyproject.toml`. O `uv.lock` já impediria a versão 4 de entrar sozinha, mas o teto continua
para que um `uv lock --upgrade` também não a traga.

**As versões subiram na troca**, porque o `uv lock` resolve para a mais nova permitida:
pandas 3.0.6, plotly 7.1.0, streamlit 1.65.0, numpy 2.5.3; PuLP 3.3.2 e openpyxl 3.1.5 não
mudaram. São as mesmas que o servidor instalaria no próximo envio de qualquer jeito. Com
elas: os 56 testes passam, o notebook `00_analise_completa` roda sem erro, o gráfico do BCC
sai nas duas orientações e a tela abre sem exceção.

**O `.devcontainer`** passou a instalar com o uv também, para não depender do
`requirements.txt` que saiu.

## 30. Sessão de 09/10/2026: o CCR e o output indesejável nos radiais, a quinzena 5 fecha

A quinzena 5 do cronograma ia de 12/10 a 25/10, e fechou antes de começar. É o Marco 4: os
três modelos na tela. O plano e o registro tarefa por tarefa estão no repositório de
trabalho, em `projetos/dea-ic/quinzena-5-plano.md`.

**O `bcc.py` virou `radial.py`** (T2), por decisão de Julia. O BCC e o CCR são a mesma PL, e
a linha soma λ = 1 é o parâmetro `convexo` de `_resolver_radial`. `resolver_bcc` e
`resolver_ccr` são as duas portas.

**O gabarito do CCR entrou antes do código** (T1): os 69 índices de Freitas Alves (2016),
Tabela 7, em `gabaritos/ccr_ies_CRS_freitasalves2016.csv`. Em CRS o índice não muda com a
orientação, então o mesmo número confere as duas. A ANHANGUERA-Campinas fica no meio da
última casa e é exceção nomeada em `tests/test_fonte_ccr.py`. O mesmo teste confere, nas
quatro bases, que o BCC nunca fica abaixo do CCR.

**A tela recebeu o CCR** (T3): o cartão ligou sozinho; `QUINZENA_DO_MODELO` ficou vazio.

**O output indesejável calcula nos radiais** (T4 e T5), com o tratamento "input" ou
"inverso", escolhido por quem calcula e nunca por padrão. O que está pronto mora em
`contrato.TRATAMENTOS_IMPLEMENTADOS`. O "inverso" usa média(b)/b, e não 1/b, porque com 1/b
o solver perdia precisão; coluna com zero ou negativo é recusada no passo 3 do `calcular`
(`utils.conferir_inverso_possivel`). A filial 005 do varejo é exceção nomeada em
`tests/test_tratamento_indesejavel.py`. O detalhe está em `docs/modelo-novo.md`, item 3, e
na `gabaritos/README.md`.

**A tela oferece a escolha** (T6): em `app/conferir.py`, o campo "Output indesejável"
começa vazio, e as duas alternativas aparecem abaixo, cada uma com o que faz e os seus
problemas (`PROBLEMAS_DO_TRATAMENTO`, resumidos de `areas/dea/outputs-indesejaveis.md` no
repositório de trabalho). Sem escolha, é pendência. "Escolha um tratamento" é o texto do
campo vazio, e não uma opção, por observação de Julia.

**Uma rodada da suíte travou** uma vez, parada com 35 segundos de CPU em mais de 10
minutos. Cada arquivo rodou sozinho no tempo normal, e a suíte inteira rodou de novo em 5
minutos. Não se repetiu. Se voltar, `timeout 580 uv run pytest` evita esperar sem fim.

**Ficou anotado, sem mexer:** o CSV exportado leva só os índices, e por isso não diz nem o
modelo nem o tratamento; a regra de 21/08 pede que o tratamento viaje com o resultado, e no
Excel ele viaja. Fica para a quinzena 6, que é a da exportação.

São 131 testes. O que a entrada do CCR mostrou está no fim de `docs/modelo-novo.md`.


## 31. Sessões de 22 e 23/10/2026: o acabamento e o relatório em PDF, a quinzena 6

A quinzena 6 do cronograma vai de 26/10 a 08/11. As T1 a T7 saíram antes de ela começar,
em 22/10. O plano e o registro tarefa por tarefa estão no repositório de trabalho, em
`projetos/dea-ic/quinzena-6-plano.md`.

**A tela tem teste** (T1, `tests/test_tela.py`): o `AppTest` dirige a página de dados nos
três modelos e compara os índices com o motor chamado direto, com diferença zero. Confere
também as recusas e a volta do BCC para a DDF. O `AppTest` não atravessa a navegação, então
a página de resultados é rodada à parte, com o resultado posto no estado da sessão, e
conferida por abrir sem erro. O CCR nas 69 IES leva 40 dos 60 segundos do arquivo.

**A conferência roda sozinha** (T2, `.github/workflows/conferencia.yml`): a cada envio ao
`main`, `uv sync --group trabalho --locked` e `uv run pytest`, com limite de 20 minutos. No
GitHub a suíte leva cerca de 1 minuto, contra 7 na máquina: no Linux chamar o CBC custa bem
menos. O site publica com teste passando ou não; o `pytest` na máquina continua vindo antes
do envio.

**A leitura tolera planilhas de terceiros** (T3, `tests/test_leitura.py`): linha e coluna
vazias descartadas, CSV do Excel em português, código "001" mantido como texto. O que foi
ajustado vai em `tabela.attrs["leitura"]`, e a tela mostra no quadro "Ajustei a leitura".
As filiais do varejo passaram a chegar como "001", e três testes da eficiência fraca foram
ajustados por isso.

**Toda mensagem diz o que fazer** (T4): o inventário está em `docs/mensagens.md`. Quando
alguém travar, conferir ali se a trava tinha mensagem.

**"Usar a DDF"** (T5): botão no quadro dos tratamentos (`app/conferir.py`), que troca o
modelo sem perder a classificação das colunas.

**A exportação diz como foi calculada** (T6, `tests/test_exportacao.py`): o CSV leva modelo,
tipo de retorno, orientação e tratamento em quatro colunas repetidas no começo, e o nome do
arquivo distingue os tratamentos (`io.nome_de_arquivo`).

**O relatório em PDF** (T7, `src/pandea/relatorio.py`, com a `fpdf2`; página em
`app/relatorio.py`). O tratamento do indesejável entra com os problemas declarados, os
mesmos de `PROBLEMAS_DO_TRATAMENTO`. Depois, a pedido de Julia: a versão para quem não
conhece DEA (`src/pandea/explicacao.py`, com teste próprio), com uma frase por unidade
tirada dos alvos que o motor já calculou, e as tabelas num anexo; o título e o "Sobre os
dados" no cabeçalho; o botão "Sugerir um rascunho", que descreve padrões sem dizer causa.

**Ajustes da tela no mesmo período:** na DDF as eficientes aparecem como losango na linha
do zero, com "eficiente" no rótulo, na tela e no PDF; saiu o cartão "Comparar os três
modelos lado a lado", que anunciava uma função inexistente; a página de resultados ganhou o
botão "Montar o relatório". Em 23/10, a pedido da Profa. Lidia na reunião, a DDF ganhou a
coluna de eficiência ao lado do β, conforme a direção (1/(1+β), 1−β ou (1−β)/(1+β)); na
direção padrão os 23 valores batem com Ferreira (2024).

**Ficou de fora, de propósito:** o `xlrd` para `.xls` (a mensagem pede `.xlsx`), o PuLP 4,
a base de navios nos três modelos (quinzena 7) e o repositório público (quinzena 8).
**A licença MIT** (`LICENSE`, `CITATION.cff` e a seção do README) tem como titulares Julia e a
Profa. Lidia, as mesmas do registro no INPI (BR 51 2026 013520-6, RPI 2921 de 29/12/2026).

**O que falta para fechar o Marco 5:** o teste de uso com a Profa. Lidia, usando o site
sozinha, e a correção do que travar.

São 201 testes, todos passando em 27/10, em 13 minutos na máquina.


## 32. De 27/10 a 09/11/2026: a base dos navios nos três modelos, a quinzena 7

A quinzena 7 do cronograma vai de 09/11 a 22/11. As T1, T2, T4 e parte da T5 saíram antes,
em 27 e 28/10; o resto veio da reunião de 09/11. O plano e o registro tarefa por tarefa
estão no repositório de trabalho, em `projetos/dea-ic/quinzena-7-plano.md`.

**A DDF 1 tem gabarito de fonte** (T1, `dcfd4f7`): a direção só no gás, que existe desde
21/09, é conferida contra Ferreira (2024), Tabela 15, em
`gabaritos/ddf1_navios_VRS_ferreira2024.csv`. O `test_fonte_ddf_navios.py` roda a DDF 2 e a
DDF 1. Os 23 índices e as 8 eficientes batem; das referências, 22 de 23. A unidade J é
exceção nomeada: a tabela lista E e W, o motor dá E, T e W, e só com E e W o melhor β da J
daria 0,87, contra 0,72 publicado.

**A conversão da eficiência na DDF 1:** o Ferreira usa (1−β)/(1+β), a equação 16 dele, nas
duas DDF; a tela usa 1−β na direção que só reduz. A Profa. Lidia decidiu em 30/10/2026 que
fica 1−β. **Falta o aviso** na tela e no PDF dizendo de que referência sai o 1−β: ela vai
mandar as referências, e o aviso só entra quando chegarem. Não escrever esse aviso antes.

**O BCC não se orienta ao lado da variável transladada** (T2, `02e3251`): regra da Profa.
Lidia de 27/10/2026, a terceira da translação, ao lado das duas de 21/09. Input
transladado pede orientação a outputs; output transladado, a inputs; o indesejável com o
tratamento "input" conta como input; transladadas dos dois lados mandam para a DDF. Em
`utils.py`: `lados_transladados`, `motivo_da_orientacao_diante_da_translacao` e
`conferir_orientacao_diante_da_translacao`, chamada no passo 3 do `calcular`. Na tela, a
orientação proibida vira pendência com a mesma frase. A mensagem está em
`docs/mensagens.md`.

**A base rodou pelo site** (T3, por Julia) em oito configurações, e a comparação (T4) está
no repositório de trabalho, em `projetos/dea-ic/navios-tres-modelos.md`. D, E e S ficam na
fronteira nas oito. A DDF e o radial com o gás como input dão os mesmos eficientes (8 em
VRS, 6 em CRS). A orientação do BCC muda a ordem e não a fronteira. O inverso no BCC segue
o Scheel; no CCR não segue: A entra na fronteira, e R, T e W saem.

**O que a rodada apontou e foi corrigido** (T5, `5b2886f` e `3d8c4b6`): fora da direção
padrão, o nome do arquivo da DDF leva os papéis que a direção move (`io.nome_de_arquivo`),
e a DDF 1 deixou de sobrescrever a DDF 2 na pasta de downloads. A tabela da DDF no PDF traz
o β e a eficiência; a frase da conversão mora em `ddf.CONVERSAO_DA_EFICIENCIA`, usada pela
tela e pelo PDF. O CSV fica no formato americano (decisão de Julia em 28/10), e a tela diz
que, para abrir no Excel, o caminho é o botão Excel.

**Pedidos da Profa. Lidia na reunião de 09/11** (`1a2b010`): no Excel, benchmarks numa
linha por DMU, com os λ do maior para o menor, e as colunas dos índices com o nome da
tela; o cabeçalho da eficiência da DDF mostra a conta usada, na tela, no Excel e no PDF
(`tests/test_formula_da_eficiencia.py`, nas três direções); o PDF passou às fontes
Liberation (`src/pandea/fontes/`), que escrevem o sinal de menos. A licença MIT
(`LICENSE`, `CITATION.cff`) entrou nesse commit. O registro no INPI continua esperando a
orientação da AGIR.

**A página Referências** (`238c111`, sugestão dela no mesmo dia): fica em "Saiba mais", é
montada em `app/referencias.py` a partir de `docs/referencias.md`, e
`tests/test_referencias.py` confere que toda obra citada na página de dados está na lista.
Sem DOI ainda: Picazo-Tadeo et al. (2012) e os três trabalhos de conclusão; Julia vai pedir
à Profa. Lidia.

**O Excel sai formatado** (`415477c`): cabeçalho em negrito e cinza escuro, primeira coluna
em cinza claro, tudo centralizado e com borda, colunas na largura do texto. A formatação
foi tirada de uma planilha que Julia formatou à mão.

**Sugestões por e-mail** (`4a957e7`, `96689aa`, `0c76d6d`, `444d57f`): link com contorno
abaixo do menu, e caixa cor de bambu com botão no fim de "Sobre o projeto" e do Relatório,
para `juliatraiano@id.uff.br` (`EMAIL_DE_SUGESTOES` em `app/estilo.py`). No computador o
botão abre o Gmail numa janela pequena; no celular, o aplicativo de e-mail, porque o
`mailto:` puro abria aba em branco no Chrome sem programa de e-mail. Link de e-mail, e não
formulário, enquanto o público for pequeno; o formulário volta se aparecer spam, se quase
ninguém escrever ou quando o repositório abrir.

**Folgas e benchmarks** (`7927bf6`, `410cb9c`, `3e391ba`): a seção "Quanto ainda dá para
melhorar pelas folgas" foi do PDF também para a tela de Resultados. No PDF, cada DMU ganhou
faixa e fio, e cada variável, uma cor. Os benchmarks do PDF saem numa linha por DMU pela
mesma função do Excel, `io.benchmarks_numa_linha`.

**A página inicial** (`7be2207`, `216b3d6`, `2055092`): abertura menor, tarja de ferramenta
em construção mais perto do topo, e o quadro "Realização e apoio" com a UFF e o CNPq lado a
lado e a orientação e a aluna numa faixa com rótulo.

**Ficou de fora, de propósito:** o aviso do 1−β, que espera as referências da Profa.
Lidia; o teste de uso dela, ainda sem data, cujas travas entram na T5; a página "Como usar"
e o repositório público, que são da quinzena 8.

São 225 testes, todos passando em 15/11, em 17 minutos na máquina.
