# As mensagens de erro da tela

Levantamento da T4 da quinzena 6, em 22/10/2026. Lista toda mensagem que a tela pode
mostrar quando algo impede o caminho da planilha ao resultado, de onde ela vem e o que ela
pede ao usuário.

**O critério:** toda mensagem termina com uma ação que o usuário pode tomar. Uma mensagem que
só aponta o problema deixa a pessoa parada no mesmo lugar.

**Para que serve esta lista:** quando alguém travar usando a tela, conferir aqui se a trava
já tinha mensagem. Se tinha e a pessoa não entendeu, o problema é a frase. Se não tinha, é
uma mensagem que falta.

---

## 1. A planilha (página de dados, seção Planilha)

| Mensagem | Onde nasce | O que pede |
|---|---|---|
| Formato antigo do Excel (.xls) | `io._recusar_xls` | salvar como .xlsx e subir de novo |
| Não consegui ler o arquivo como Excel ou CSV | `io._frase_de_arquivo_ilegivel` | salvar de novo no Excel; se abrir lá e não aqui, avisar quem mantém o sistema |
| O CSV está vazio | `io._ler_csv` | conferir o arquivo e as linhas a pular |
| A aba não foi encontrada | `io.ler_dados` | escolher uma das abas listadas |
| Extensão que o sistema não lê | `io.ler_dados` e `io.listar_abas` | usar CSV ou .xlsx |
| Li o arquivo, mas não há linha de dados | `app/carregar.py` | conferir a aba e as linhas a pular |

**O que não é erro, mas aparece:** o quadro "Ajustei a leitura", com o que a biblioteca
arrumou sozinha (linha ou coluna vazia descartada, ponto e vírgula, codificação, código com
zero à esquerda). Vem de `tabela.attrs["leitura"]`.

## 2. A classificação das colunas (pendências)

Aparecem no quadro amarelo "Falta isto antes de calcular", em `app/conferir.py`,
`_conferir_estrutura`. O botão Calcular fica desligado enquanto houver alguma.

| Pendência | O que pede |
|---|---|
| Falta o identificador da DMU | marcar a coluna do nome ou código |
| Mais de um identificador | deixar um só |
| O identificador repete valores (com exemplos) | escolher outra coluna ou corrigir a planilha |
| Falta input | marcar ao menos uma coluna como Input |
| Falta output desejável | marcar ao menos uma coluna como Output desejável |
| Menos de três variáveis | marcar mais uma coluna |
| Linha inteiramente vazia | desfazer a mescla do cabeçalho ou apagar a linha. Desde a T3 a leitura já descarta essas linhas, e esta pendência fica só como segunda rede |
| Coluna marcada como variável com texto ou célula em branco (com até três exemplos e a DMU de cada um) | corrigir a planilha e subir de novo, ou marcar a coluna como Ignorada |
| Orientação da DDF vazia | marcar ao menos uma variável no campo Orientação |
| Radial com indesejável e sem tratamento (`utils.motivo_sem_tratamento_do_indesejavel`) | escolher um tratamento, ou usar a DDF |

## 3. As recusas do modelo

Frases da biblioteca, mostradas pela tela sem reescrever. As do CCR e da translação foram
decididas com a Profa. Lidia em 21/09/2026 e não mudam sem ela.

| Recusa | Onde nasce | O que pede |
|---|---|---|
| CCR com variável negativa | `utils.motivo_do_bloqueio_por_negativos` | escolher um modelo em VRS, ou ignorar a coluna negativa |
| Orientar variável transladada | `utils.direcao_efetiva` | tirar a variável da orientação |
| Nenhuma variável sobra para orientar | `utils.direcao_efetiva` | escolher a orientação à mão, ou tirar a coluna negativa |
| "Inverso" com zero ou negativo | `utils.motivo_do_bloqueio_do_inverso` | usar o tratamento "input", ou a DDF |
| BCC orientado ao lado da variável transladada (27/10/2026) | `utils.motivo_da_orientacao_diante_da_translacao` | escolher a outra orientação; com transladadas dos dois lados, usar a DDF ou ignorar uma coluna negativa |

## 4. O cálculo

| Mensagem | Onde nasce | O que pede |
|---|---|---|
| A biblioteca não pôde resolver este problema | `app/calculo.py`, com a frase da biblioteca | o que a frase da biblioteca disser |
| O cálculo parou com um erro que o sistema não esperava | `app/calculo.py`, desde a T4 | recarregar e tentar de novo; se repetir, avisar quem mantém o sistema, com a planilha e o detalhe técnico. Antes da T4, o Streamlit mostrava o rastro do Python, em inglês |

**Unidade que o solver não resolveu** não é mensagem de erro: aparece na coluna "situacao"
do resultado, e o cálculo das outras segue.

---

## As frases que a tela não alcança

O contrato (`ConfiguracaoDEA`) e o `utils.classificar_variaveis` recusam várias combinações
que a tela não deixa montar: modelo desconhecido, tipo de retorno que o modelo não admite,
coluna que não existe, tratamento escolhido sem coluna indesejável. Essas frases falam em
nomes de parâmetro (`tratamento_indesejavel`, `limpar_nomes_colunas`), porque são para quem
chama a biblioteca de um notebook. Ficam como estão.
