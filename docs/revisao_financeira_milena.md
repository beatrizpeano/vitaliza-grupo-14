# Revisão financeira — contribuição de Milena

## Problema e alteração

O notebook 03 estima receita mensal usando preços de tabela (R$ 39,90 mensal e R$ 299,90/12 anual). Isso ignora o valor efetivamente cobrado, inclusive cupons. O módulo `src/receita_conferencia.py` calcula uma **estimativa mensal equivalente líquida das taxas de canal**, com o último pagamento aprovado até 30/09/2026. O plano anual é dividido por 12. A taxa acompanha o meio do pagamento.

O módulo é independente da segmentação. `src/validar_receita.py` aceita o arquivo final de segmentos, verifica a correspondência exata dos assinantes e agrega sem executar ou modificar o K-Means.

## Resultado observado

| Medida | Resultado |
|---|---:|
| Pagamentos originais | 165.548 |
| Após deduplicação por campos exceto pagamento_id | 163.607 |
| Pagamentos até o corte | 163.607 |
| Pagamentos associados aos ativos | 75.248 |
| Assinantes ativos | 14.753 |
| Com estimativa elegível | 14.719 |
| Sem estimativa — conciliação pendente | 34 |
| Com reversão posterior ao último aprovado | 2 |
| Preço cheio, somente os 14.719 comparáveis | R$ 408.772,46/mês |
| Valor efetivo mensal equivalente, mesmos assinantes | R$ 404.391,23/mês |
| Diferença na base comparável | −R$ 4.381,23/mês (−1,07%) |

O total anterior para todos os 14.753 era R$ 409.924,80/mês. **Não comparar esse total diretamente aos R$ 404.391,23**, pois o segundo exclui 34 casos sem estimativa. A queda de R$ 4.381,23 usa a mesma população em ambos os lados. A diferença reflete valores pagos e meios de pagamento observados; não é atribuída exclusivamente a cupons.

## Integração com o PR #2

O PR #2 (Vitor) também criou `src/receita.py`, com outro método: a cobrança vinculada ao último início ou renovação do contrato (R$ 405.500,81 líquidos, 14.753 de 14.753 contas vinculadas). Na atualização desta branch a partir da `main`, o módulo do PR #2 manteve o nome `src/receita.py` e este cálculo passou a `src/receita_conferencia.py` (teste em `tests/test_receita_conferencia.py`), sem mudança de conteúdo. A comparação entre os dois métodos e a escolha do grupo ficam registradas neste documento.

## Regras e limites

1. Não altera dados brutos. O corte inclui todo o dia 30/09 em Brasília; registros UTC são convertidos antes do filtro.
2. Deduplica registros iguais em todos os campos exceto pagamento_id, seguindo o critério já utilizado pelo grupo. IDs conflitantes interrompem o cálculo.
3. Cobranças recusadas não representam receita. Pagamentos futuros não entram.
4. Usa o pagamento aprovado positivo mais recente. Para mensal, exige que o ciclo nominal de um mês ainda alcance o corte; para anual, um ano. Essa é uma hipótese operacional, não um calendário de competência contábil.
5. Sem vínculo entre estorno e cobrança original, uma reversão posterior ou simultânea ao último aprovado sinaliza conciliação. Não soma silenciosamente esse assinante como zero.
6. A periodicidade é a do contrato ativo reconstruído pelo notebook 01. Mudanças de plano ou canal durante o ciclo exigem conciliação; o cálculo não demonstra ausência dessas mudanças.
7. Taxas: App Store e Google Play 15%, cartão 3,5%, Pix 0,99%, conforme enunciado. Não desconta custo de servir, CAC, impostos ou custo das intervenções.
8. O indicador **não é caixa recebido em setembro, receita contábil reconhecida, lucro ou margem de contribuição**. É uma estimativa mensal equivalente baseada no pagamento observado.
9. Este cálculo não altera nenhum segmento. A receita por segmento do grupo está no notebook 03, calculada com `src/receita.py` (R$ 405.500,81).

## Como reproduzir

Na raiz do repositório, após executar o notebook 01 e instalar as dependências:

```sh
python -m unittest discover -s tests -p 'test_receita_conferencia.py'
python src/validar_receita.py
```

Para conferir este cálculo por segmento, depois de executar o notebook 03 (que grava a classificação final):

```sh
python src/validar_receita.py --segmentos dados/processados/segmentos_corte_2026-09-30.parquet
```

Resultados agregados ficam em `saidas/financeiro/`. Nenhum identificador individual é exportado por esse comando. Os testes cobrem formato monetário, desconto anual, recusa, duplicata, pagamento futuro, reversão, conversão UTC e pagamento fora do ciclo.

## Validação e integração

Três testes passaram. O cálculo foi executado com Python 3.12.16, pandas 2.2.3 e pyarrow 26.0.1; a instalação limpa do ambiente declarado pelo projeto não foi repetida. A base ativa foi obtida da reconstrução independente conferida na revisão do PR #2.

Este cálculo é uma conferência independente e não substitui o do grupo. O notebook 03, o gráfico de receita por segmento e os relatórios técnico (DOCX) e executivo (PDF) já usam a segmentação final e a receita de `src/receita.py` (R$ 405.500,81). Ao citar o valor, não usar o rótulo genérico de receita líquida se puder sugerir caixa ou lucro.

## Comparação conta a conta com o PR #2

| Método | Contas com estimativa | Receita líquida mensal |
|---|---:|---:|
| PR #2 (Vitor), `src/receita.py` | 14.753 | R$ 405.500,81 |
| Conferência (Milena), `src/receita_conferencia.py` | 14.719 | R$ 404.391,23 |

Comparação conta a conta (`python src/comparar_receitas.py`; só agregados, em `saidas/financeiro/comparacao_metodos.json`):

- Nas 14.719 contas estimadas pelos dois métodos, o valor é idêntico: R$ 404.391,23 nos dois, sem nenhuma conta com diferença acima de R$ 0,01. Nessas contas, a regra de ciclo não muda o resultado.
- Toda a diferença (R$ 1.109,59 por mês, 0,27%) vem de 34 contas que só o PR #2 estima:
  - 32 estão em nova tentativa de cobrança: o ciclo pago venceu entre 17/09 e 29/09 e todas tiveram cobrança recusada depois do último pagamento aprovado (18 com período de carência em setembro). O PR #2 atribui a elas o valor do ciclo anterior; a conferência trata como receita ainda não confirmada.
  - 2 têm estorno pendente.

## Decisão

O grupo usa **R$ 405.500,81** como receita líquida mensal equivalente, com a nota "inclui 32 assinantes em nova tentativa de cobrança (R$ 1,1 mil/mês)". O cálculo de conferência confirma o número nas demais 14.719 contas. A decisão está registrada em `decisoes.md`.

## Texto para Negócios

A receita líquida mensal equivalente dos 14.753 assinantes ativos em 30/09/2026 é de R$ 405,5 mil, já descontadas as taxas de canal e usando o valor efetivamente pago. Desse total, R$ 1,1 mil/mês vem de 32 assinantes cuja renovação estava sendo recusada no corte. Para priorizar retenção, o valor deve ser combinado com custo da intervenção e efeito incremental esperado. O cálculo isolado não comprova retorno financeiro de uma campanha.

**Achado para o deck:** 32 assinantes estavam em cobrança recusada ou carência no corte. É risco de saída involuntária, que se trata com cobrança, não com campanha de retenção.
