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
9. A tabela por segmento só deve ser regenerada com a classificação final do grupo. Nenhum segmento foi alterado neste trabalho.

## Como reproduzir

Na raiz do repositório, após executar o notebook 01 e instalar as dependências:

```sh
python -m unittest discover -s tests -p 'test_receita_conferencia.py'
python src/validar_receita.py
```

Depois de estabilizar e executar o notebook 03:

```sh
python src/validar_receita.py --segmentos dados/processados/segmentos_corte_2026-09-30.parquet
```

Resultados agregados ficam em `saidas/financeiro/`. Nenhum identificador individual é exportado por esse comando. Os testes cobrem formato monetário, desconto anual, recusa, duplicata, pagamento futuro, reversão, conversão UTC e pagamento fora do ciclo.

## Validação e integração

Três testes passaram. O cálculo foi executado com Python 3.12.16, pandas 2.2.3 e pyarrow 26.0.1; a instalação limpa do ambiente declarado pelo projeto não foi repetida. A base ativa foi obtida da reconstrução independente conferida na revisão do PR #2.

Este PR acrescenta cálculo e relatório financeiro separado. **O notebook 03, o DOCX antigo e seus gráficos ainda não foram substituídos.** Após a definição final dos segmentos, usar a tabela gerada para atualizar a seção financeira e o gráfico, sempre com cobertura e denominação corretas. Não manter o rótulo genérico de receita líquida se puder sugerir caixa ou lucro.

## Texto para Negócios

A estimativa pelo preço cheio superestima o valor mensal equivalente na população comparável em cerca de R$ 4,4 mil por mês (1,07%). O valor corrigido é R$ 404,4 mil para 14.719 assinantes; 34 ativos dependem de conciliação. Para priorizar retenção, o valor deve ser combinado com custo da intervenção e efeito incremental esperado. O cálculo isolado não comprova retorno financeiro de uma campanha.


## Conciliação das metodologias de receita

As duas metodologias desenvolvidas pelo grupo buscam estimar o valor mensal equivalente líquido das taxas de canal, considerando os pagamentos efetivos dos assinantes.

| Indicador | Vitor | Milena |
|---|---:|---:|
| Assinantes ativos | 14.753 | 14.753 |
| Contas com estimativa | 14.753 | 14.719 |
| Cobertura da base | 100% | 99,77% |
| Valor mensal equivalente | R$ 405.500,81 | R$ 404.391,23 |

A diferença entre as metodologias é de R$ 1.109,58 mensais (0,27%), associada a dois fatores:

- **Cobertura da base:** 34 assinantes permanecem sem estimativa na metodologia de conferência, por não atenderem aos critérios de elegibilidade do pagamento.
- **Regra de ciclo:** a metodologia do Vitor considera a cobrança vinculada ao último início ou renovação do contrato, enquanto a metodologia de conferência considera o último pagamento aprovado elegível até a data de corte.

A contribuição individual de cada fator para a divergência ainda precisa ser conciliada.

## Recomendação para o Board Deck

Recomenda-se utilizar R$ 405.500,81 mensais como referência principal, condicionada à validação da regra de ciclo, por contemplar a totalidade dos 14.753 assinantes ativos.

O valor de R$ 404.391,23 permanece como referência de conferência financeira independente, permitindo avaliar a sensibilidade do indicador aos critérios de elegibilidade dos pagamentos.

A diferença de apenas 0,27% indica proximidade entre as estimativas, embora não elimine a necessidade de conciliação metodológica.

A escolha definitiva deverá ser validada pelo grupo, garantindo consistência entre a metodologia financeira, a segmentação e os indicadores apresentados no Board Deck.

## Solicitação de revisão

Solicita-se a revisão do Vitor ou da Luisa quanto à regra de ciclo, ao tratamento dos 34 casos pendentes e à definição do indicador financeiro oficial do projeto.
