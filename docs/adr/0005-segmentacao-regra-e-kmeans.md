# ADR 0005 · Segmentação em duas etapas: regra e k-means com k = 4

- **Status:** Aceito (substitui o desenho da entrega parcial, de 07/11 e 12/11/2026)
- **Data:** 10/12/2026
- **Responsáveis:** desenho escolhido pelo grupo em 10/12 entre duas opções; execução de Beatriz com Claude; revisão no PR #1
- **Componente:** Notebook 03 · `segmentos_corte_2026-09-30.parquet`, `saidas/segmentacao/`

## Contexto

Na entrega parcial, um único k-means usava tempo de casa e um índice social. As duas medidas crescem com o tempo, então o grupo dos novos era definido só por elas.
Com as medidas de uso corrigidas ([ADR 0004](0004-features-por-data-de-corte.md)), esse desenho ficou instável: sem o índice social, só 67,7% dos assinantes ficavam no mesmo segmento; sem quem não treinou, 60,5%.

## Decisão

1. **Recém-chegados por regra:** menos de 3 meses de casa (3.037 assinantes). É um estágio do ciclo de vida, não um jeito de usar o app.
2. **k-means com 4 grupos nos demais** (11.716), só com comportamento: treinos por semana, aberturas do app, dias sem treinar, ritmo recente (as quatro em log) e % ao ar livre, padronizadas.
   Sem treino no período pago: % ao ar livre = mediana; ritmo = 0.
3. **Nomes por regra sobre os centros**, não pela numeração do k-means: Adormecidos (mais dias sem treinar), Esporádicos (menos treinos entre os demais), Ao ar livre e Em casa (pelo % ao ar livre).
4. A saída só entra **depois**, para descrever o risco. Tempo de casa, índice social, plano e perfil descrevem, mas não formam os grupos.

Resultado em 30/09: Ao ar livre 4.358, Em casa 3.808, Esporádicos 1.785, Adormecidos 1.765, Recém-chegados 3.037.

## Alternativas consideradas

- **k-means único com tempo de casa e índice social** (entrega parcial): descartado por instabilidade (67,7% e 60,5%).
- **k = 3:** quem treina pouco mas não parou ficava misturado com quem parou ou com os engajados.
- **k ≥ 5:** a silhueta de k = 4 é a maior entre 3 e 8 grupos (notebook 03). Que os grupos extras "só diferem em grau" é leitura nossa (reconstruída em 12/12).
- **Corte de 2 ou 4 meses para Recém-chegados:** testado na sensibilidade; muda sobretudo quem entra ou sai desse grupo.

## Consequências

- Silhueta 0,35 (antes 0,23), cotovelo em k = 4 e ARI ≥ 0,98 entre sementes e amostras. A sensibilidade mantém de 94% a 97% dos assinantes no mesmo segmento.
- Surge o grupo **Esporádicos**, o mais acionável: ainda treina, mas pouco.
- No notebook 03, a coorte de junho recebe a escala e os centros ajustados em setembro: é uma comparação retrospectiva, não uma validação prospectiva (`docs/metodologia.md`, "Interpretação e limites"). O próprio 03 compara com um agrupamento ajustado só em junho, como teste de robustez.
- O modelo de saída (notebook 04, em revisão no PR #5) usa o mesmo procedimento e confere, com um `assert`, que os segmentos de 30/09 reproduzem os do 03.

## Fontes

`decisoes.md` (12/11 e 10/12/2026); notebook 03 (seções 1 a 4 e sensibilidade); `saidas/segmentacao/resumo_segmentos.json`; `docs/metodologia.md` ("Segmentação").
