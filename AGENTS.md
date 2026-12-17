# Projeto Vitaliza · grupo 13

## O case
A Vitaliza é um app de assinatura para quem treina. O grupo caracteriza os assinantes pagantes: quem são, como treinam e como usam o aplicativo. A saída histórica e a receita complementam esse retrato. Enunciado e dicionário de dados estão em docs/.

## Os dados
- Os arquivos originais estão em dados/brutos/. Nunca altere, mova ou apague esses arquivos.
- Data de corte: 30/09/2026. Nenhuma análise usa informação posterior ao corte.
- assinaturas.csv é um retrato de 01/10/2026, não um histórico. Para a situação de um
  assinante numa data, use eventos_assinatura.csv.
- As lojas gravam horários em UTC (terminados em "Z"); o site grava em horário de Brasília.
- atividades.parquet é lido com pandas e pyarrow.

## Como trabalhar
- Antes de uma tarefa com mais de um passo, apresente o plano e espere a aprovação.
- Código em notebooks/ ou src/; resultados em saidas/; tabelas intermediárias em dados/processados/.
- Mostre os números intermediários: linhas antes e depois de cada filtro e de cada junção.
- Toda decisão de limpeza (corrigir, remover ou marcar) vai para decisoes.md, com motivo,
  critério e quantidade de linhas afetadas.
- Quando o significado de uma coluna não estiver claro, consulte o dicionário e diga o que
  não encontrou, em vez de supor.

## O que não fazer
- Não coloque chaves de API, senhas ou tokens em nenhum arquivo do projeto, exceto no .env.
- Nunca mostre o conteúdo do .env na tela.
- Não processe o data room inteiro de uma vez: use só os arquivos que a pergunta da vez pede.

## Comandos
- Sistema: Windows; Python 3.10 em .venv/ (versões em requirements.txt).
- Ativar o ambiente (na pasta do projeto):
  - PowerShell: `.venv\Scripts\Activate.ps1`
  - Prompt de Comando: `.venv\Scripts\activate.bat`
- Abrir o JupyterLab (com o ambiente ativado): `jupyter lab`
- Sem ativar o ambiente: `.venv\Scripts\jupyter-lab.exe` e `.venv\Scripts\python.exe`
- Recriar o ambiente: `python -m venv .venv` e depois
  `.venv\Scripts\python.exe -m pip install -r requirements.txt`
