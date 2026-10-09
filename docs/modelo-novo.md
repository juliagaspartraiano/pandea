# Como um modelo novo entra no motor

**O que é isto.** A porta por onde o BCC e o CCR entram. Foi desenhada antes de existir
código (T3 da quinzena 3, 16/09/2026) e construída no mesmo dia (T4), com a DDF ainda sendo o
único modelo que calcula.

**O BCC entrou por ela em 25/09/2026**, na quinzena 4, com uma linha no registro e outra em
`MODELOS_IMPLEMENTADOS`, sem que `calcular` fosse reescrito. O que essa entrada ensinou para
o CCR está na seção "O que a entrada do BCC mostrou", no fim.

**Para que serve.** Quem for escrever o próximo modelo precisa saber exatamente o que
entregar, e o que já vem pronto. Sem isto, o segundo modelo entra empurrando o primeiro de
lado, e o terceiro empurra os dois.

---

## O caminho comum, em cinco passos

É o que `core.calcular(tabela, config)` faz hoje, e quatro dos cinco passos valem para
qualquer modelo:

| Passo | O que faz | Comum aos três? |
|---|---|---|
| 1 | o motor sabe calcular o modelo pedido? | sim |
| 2 | organiza as colunas por papel (`classificar_variaveis`) | sim |
| 3 | decide o tipo de retorno que vai ser usado de verdade | sim |
| 4 | **calcula** | **não: é aqui que o modelo entra** |
| 5 | monta o `ResultadoDEA`, no formato do contrato | sim |

**Só o passo 4 é costura.** Ele pergunta ao registro quem resolve o modelo pedido.

## A costura: um registro de funções

Decisão de 05/09/2026, construída em 16/09/2026, no alto do `core.py`:

```python
RESOLVEDORES = {
    "ddf": resolver_ddf,
    "bcc": resolver_bcc,       # 25/09/2026
    "ccr": resolver_ccr,       # 09/10/2026
}
```

Um dicionário, e não uma classe: os três modelos não compartilham estado, então classe aqui
seria estrutura sem conteúdo. O passo 4 é uma linha só,
`RESOLVEDORES[config.modelo](dados, retorno_usado, config)`.

**As duas listas não podem discordar em silêncio.** `MODELOS_IMPLEMENTADOS`, no `contrato.py`,
continua sendo escrito à mão, porque é vocabulário e o contrato não deve importar quem
calcula. O que existe é uma conferência ao lado do registro: se as duas listas divergirem, o
programa não chega a rodar, e a mensagem diz quais modelos estão de cada lado. Acrescentar um
modelo é mexer nos dois lugares, e esquecer um deles falha alto.

## O que o resolvedor recebe

Assinatura: `resolver(dados, retornos, config)`. O pacote `DadosDDF` que o passo 2 montou,
o tipo de retorno que o passo 3 decidiu, e a configuração inteira.

**A configuração entrou em 21/09/2026**, e antes disso a assinatura tinha dois argumentos.
O motivo imediato foi a DDF, que passou a ser orientada a um conjunto de variáveis
escolhido pelo usuário, e esse conjunto mora em `config.variaveis_orientadas`. O motivo
que vale para os próximos é outro: um modelo radial precisa saber a orientação e o
tratamento do output indesejável, que também moram lá, e com dois argumentos ele não teria
como saber nenhum dos dois. A mudança aconteceu antes do BCC de propósito, para não
acontecer no meio dele.

O que o resolvedor recebe no pacote de dados:

| Gaveta | O que é |
|---|---|
| `nomes_dmus` | os nomes das unidades, na ordem |
| `inputs` | tabela, uma linha por unidade e uma coluna por input |
| `outputs_bons` | idem, outputs desejáveis |
| `outputs_indesejaveis` | idem, outputs indesejáveis (pode vir vazia) |
| `variaveis_transladadas` | quais colunas foram deslocadas por terem valor negativo |
| `avisos` | o que o caminho até aqui já tem a dizer |

## O que o resolvedor devolve

Uma lista de registros, um por unidade e **na ordem delas**. É o formato que o
`ddf.resolver_ddf` já usa, e o passo 5 sabe vestir:

```python
{
    "dmu":      nome da unidade,
    "indice_eficiencia": o índice, na escala do próprio modelo,
    "situacao": "eficiente", "ineficiente" ou o recado do solver,
    "lambdas":  {nome da referência: peso},   só os maiores que zero
    "folgas":   {"inputs": [...], "bons": [...], "ruins": [...]},
    "alvos":    {"inputs": [...], "bons": [...], "ruins": [...]},
}
```

Obrigatórios são `dmu`, `indice_eficiencia` e `situacao`: sem eles não há índice de eficiência. Os outros
três são o que a tela mostra na página de resultados, então na prática também são esperados.

## O que o modelo **não** precisa fazer

Tudo isto já existe, e refazer é que seria erro:

- **Conferir a configuração.** `ConfiguracaoDEA.__post_init__` recusa tipo de retorno,
  orientação e tratamento que o modelo não admite, lendo `REGRAS_DO_MODELO`.
- **Decidir o tipo de retorno.** O passo 3 resolve, inclusive a regra de que translação
  exige VRS. Ela mora em `utils.tipo_de_retorno_efetivo`, para que o resolvedor possa
  chamá-la sozinho quando for usado direto, sem passar pelo `calcular`.
- **Montar o resultado.** O passo 5 monta as quatro gavetas do `ResultadoDEA`.
- **Saber para que lado corre o índice.** `INDICE_MENOR_E_MELHOR` já diz: na DDF menor é
  melhor, nos radiais maior é melhor. A coluna `eficiente` do resultado sai daí.
- **Escolher como se chamar.** `NOME_DO_MODELO` já tem o nome que a tela e a exportação usam.

## Três coisas que estavam por resolver antes do BCC

Estão aqui porque, quando aparecessem, iam parecer bug e não decisão. As três fecharam: as
duas primeiras antes do BCC, e a terceira na quinzena 5, em 09/10/2026.

**1. A chave `beta` tinha nome de DDF: resolvido em 25/09/2026, na T1 da quinzena 4.** No
registro ela guardava o índice, e na DDF o índice é o beta. Num modelo radial esse campo
guardaria theta, e um campo chamado `beta` guardando theta engana quem lê. Virou
`indice_eficiencia`, que é o nome que a coluna do `ResultadoDEA.indices` já usava: o mesmo
número tem agora um nome só, do resolvedor à tela.

A troca foi só na chave do registro. Continuam com `beta` a coluna da tabela de
`calcular_ddf`, que os notebooks, o `viz.plotar_betas` e o `io.salvar_resultados` consomem,
os CSVs de `gabaritos/` e as variáveis da PL dentro do `ddf.py`: nesses lugares o assunto é
a DDF, e beta é a palavra certa.

**2. O CCR com variável negativa: resolvido em 21/09/2026.** Ficou como estava previsto
aqui: recusar na entrada. A Profa. Lidia confirmou que o CCR não deve ser oferecido quando
houver variável negativa, e que a recusa precisa dizer o motivo e indicar outro modelo.

Quem aplica é `utils.conferir_modelo_diante_da_translacao`, chamada no passo 3 do
`calcular`, **antes** da troca automática de CRS para VRS. A ordem importa: fosse depois,
o passo 3 montaria um CCR em VRS, que o próprio contrato recusa, e o erro sairia falando de
tipo de retorno em vez de falar de valor negativo.

A regra é lida de `REGRAS_DO_MODELO`, e não escrita com o nome "ccr": o que a torna
verdadeira é o modelo não admitir VRS. O texto da recusa mora em
`utils.motivo_do_bloqueio_por_negativos`, separado, porque a tela precisa da mesma frase
antes do cálculo, para desligar o cartão do modelo e dizer ali por que ele está desligado.

**Quando o CCR entrar, na quinzena 5, não há nada a fazer por conta disso.** A conferência
já está no caminho comum e os testes já estão em `tests/test_orientacao_e_negativos.py`.

**3. O tratamento do output indesejável é do modelo, e não do caminho comum: resolvido em
09/10/2026, nas T4 a T6 da quinzena 5.** A DDF trata dentro da própria formulação. Os
radiais recebem `tratamento_indesejavel`, "input" ou "inverso", e quem faz a transformação
é `radial._resolver_radial`, porque é ele que sabe o que ela significa. O caminho comum só
conhece translação, que é outra coisa.

- **"input"** (T4): a coluna indesejável entra na matriz dos inputs. Folga e alvo dela
  voltam na gaveta "ruins", com o nome dela e o sinal de folga de input.
- **"inverso"** (T5): a coluna entra como média(b)/b, depois dos outputs bons, e o alvo
  volta desinvertido. A constante não muda o índice e mantém a coluna perto de 1, onde o
  solver é preciso; com 1/b saíam folgas negativas no varejo. Coluna com zero ou negativo é
  recusada no passo 3 do `calcular`, por `utils.conferir_inverso_possivel`, com a frase de
  `utils.motivo_do_bloqueio_do_inverso`.
- **O que está pronto** mora em `contrato.TRATAMENTOS_IMPLEMENTADOS`, ao lado de
  `TRATAMENTOS_INDESEJAVEL`, como `MODELOS_IMPLEMENTADOS` ao lado de `MODELOS`. A tela
  oferece o que está ali.
- **Sem tratamento escolhido**, o contrato recusa, e a tela mostra a falta como pendência,
  com a frase de `utils.motivo_sem_tratamento_do_indesejavel` (T6). O campo de escolha, em
  `app/conferir.py`, começa vazio, e as duas alternativas aparecem abaixo dele, cada uma com
  os seus problemas.

**A conferência** está em `tests/test_tratamento_indesejavel.py`. O "input" reproduz a
Tabela 11 de Ferreira (2024) com o gás marcado como indesejável, e dá o mesmo número que
marcar o gás como input, nos dois modelos e nas duas orientações. O "inverso" reproduz os 79
índices de Saboia Junior (2020), com a filial 005 como exceção nomeada. Ver
`gabaritos/README.md`.

## O que fecha a entrada de um modelo novo

1. O resolvedor devolve a lista de registros descrita acima.
2. Ele está registrado no dicionário, e `MODELOS_IMPLEMENTADOS` passou a enxergá-lo.
3. `pytest` continua passando: a DDF não pode ter mudado de número por causa dele.
4. Existe gabarito para o modelo novo, e ele vira mais um caso da conferência. Os do BCC
   estão em `gabaritos/` desde 24/09/2026, e o teste é `tests/test_fonte_bcc.py`. O do CCR
   entrou em 09/10/2026, e o teste é `tests/test_fonte_ccr.py`. A tolerância é de
   arredondamento, e não diferença zero. A `gabaritos/README.md` explica por quê.

## O que a entrada do BCC mostrou

Escrito em 25/09/2026, no fechamento da quinzena 4, para quem for escrever o CCR.

**A porta funcionou como desenhada.** O BCC entrou com uma linha no registro e outra em
`MODELOS_IMPLEMENTADOS`. No `core.py`, só a mensagem do passo 1 mudou, porque dizia "só a
DDF calcula". Na tela, o cartão do modelo e o campo de orientação ligaram sozinhos, como
previsto.

**O CCR é o BCC sem uma linha.** A formulação do `bcc.py` é a do envelope, com um fator
radial que vale para as duas orientações; tirando a restrição de que os λ somam 1, é o CCR.
Na quinzena 5 a escolha é entre um parâmetro no `bcc.py`, que passaria a se chamar de outro
jeito, e um `ccr.py` que chame as mesmas funções. O primeiro evita duas cópias da segunda
fase, que é a parte difícil.

**Decidido em 09/10/2026, por Julia: o primeiro.** O `bcc.py` virou `radial.py`, com
`resolver_bcc` e `resolver_ccr` como duas funções curtas sobre `_resolver_radial`, que
recebe a convexidade como parâmetro. O tratamento do output indesejável, que vem em
seguida, também é comum aos dois, e fica escrito uma vez só.

**A segunda fase é a parte difícil.** Com o fator cravado no valor da primeira fase, a PL
fica sem saída por tolerância do solver em até um terço das unidades (30 das 69 nas IES). O
recuo de 1e-6 de uma vez, que a DDF usa, abria espaço para misturas um pouco diferentes, e
apareciam referências de λ perto de 0,0006 que o SIAD não lista. No BCC o recuo cresce aos
poucos, de 1e-9 até 1e-6, em `bcc.RECUOS_DO_FATOR`. **A DDF continua com o recuo de uma vez**,
e pode ter o mesmo efeito em algum dado; fica anotado, sem mexer.

**O corte de λ nos testes contra o SIAD foi medido, e não chutado.** O SIAD difere do motor
em até 0,0001 no λ (Anexo II das IES), e o menor λ que as fontes publicam é 0,0006. O teste
do BCC corta em 0,0005. O motor continua cortando em 1e-6.

**A eficiência fraca aparece nas bases reais.** A coluna `eficiente` do resultado olha só
para o índice, como o contrato decidiu em agosto. No agrupamento 2 do varejo, orientado a
inputs, três filiais saem com índice 1 e folga nos outputs. Qualquer propriedade que fale
de "o conjunto de eficientes" precisa decidir se conta essas; os testes do BCC contam as
eficientes sem folga. Está como pergunta para a orientadora.

**A tela já sabe mostrar um modelo radial.** O nome do índice vem de
`contrato.NOME_DO_INDICE`, o gráfico dos radiais é `viz.plotar_indices_radiais`, e a tabela
de alvos mostra as variáveis que o índice move, conforme o modelo e a orientação. O CCR
herda os três sem mudança. Os textos de situação (a tabela de validação da página inicial,
o resumo em `app/sobre.py` e `docs/evolucao.md`) continuam escritos à mão, e precisam ser
atualizados quando ele entrar.

**O leitor de planilha converte texto que parece número.** Códigos como "001" chegam ao
motor como 1. Os testes do BCC completam os zeros antes de comparar; o `ler_dados` não foi
mexido.

## O que a entrada do CCR mostrou

Escrito em 09/10/2026, no fechamento da quinzena 5. Os três modelos do projeto calculam, e
esta seção fica para quem um dia acrescentar um quarto.

**A porta funcionou pela segunda vez.** O CCR entrou com uma linha em `core.RESOLVEDORES` e
outra em `MODELOS_IMPLEMENTADOS`. O cartão da tela ligou sozinho e passou a dizer
"Conferida". O que mudou à mão foram os textos de situação, como o BCC tinha avisado.

**Dois modelos que diferem em uma linha moram juntos.** O `bcc.py` virou `radial.py`, por
decisão de Julia: `resolver_bcc` e `resolver_ccr` são duas funções curtas sobre
`_resolver_radial`, que recebe a convexidade como parâmetro. A segunda fase e o tratamento
do indesejável ficaram escritos uma vez só.

**A segunda fase do CCR não precisou de nada novo.** Os recuos graduais do BCC valeram sem
mudança.

**Fonte com duas casas tem caso no meio da casa.** Nas IES, a ANHANGUERA-Campinas calcula
84,34497 contra 84,35 publicado; no varejo, a filial 005 sai 95,20496 contra 95,21. Nos
dois, a decisão de Julia foi a mesma: exceção com nome no teste, com o motivo e a diferença
de hoje, e a meia casa para as outras. Um teste à parte confere que a exceção continua
necessária. É o padrão para o próximo caso desse tipo.

**Escala de coluna importa para o solver, mesmo quando não importa para a teoria.** O índice
radial não muda quando uma coluna é multiplicada por uma constante. Com 1/b na escala de
0,007, a tolerância do solver passava a pesar, e média(b)/b resolveu. Pela mesma razão, a
segunda fase pode escolher outra mistura quando a escala muda, porque ela soma folgas de
colunas diferentes: dois cálculos com constantes diferentes dão o mesmo índice e alvos que
podem diferir na quinta casa. Conferência por identidade precisa usar a mesma constante.

**Um tratamento que transforma o dado precisa devolver o resultado na escala da planilha.**
Quem lê o alvo das devoluções quer devoluções, e não média(b)/b. A volta mora no resolvedor,
ao lado da ida.

