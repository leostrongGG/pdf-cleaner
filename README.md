# PDF Cleaner (PDF -> TXT Anonimizado)

Script em Python para converter PDFs jurídicos em arquivos `.txt` limpos (ideais para leitura em chats de IA) e substituir automaticamente nomes, números de processo e outros dados sensíveis definidos em um arquivo `.env`.

## Instalação

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuração (`substituicoes.env`)

Edite o arquivo `substituicoes.env` adicionando quantas linhas precisar, usando listas de variações ou termos individuais:

```env
["João da Silva", "João Silva", "João S.", "J.S.", "João"] = [AUTOR]
["Maria de Lara", "Maria Lara", "M.d.L.", "M.L.", "Maria"] = [RÉU]
["Juiz Pedro da Horta", "Dr. Pedro da Horta", "Pedro da Horta"] = [JUIZ]
"0001234-34.2025.8.12.0013" = [PROCESSO]
```

## Uso

```bash
.venv/bin/python pdf_cleaner.py caminho/do/arquivo.pdf
```

Opções úteis:
- `-o saida.txt`: define o nome do arquivo de saída.
- `-e outro.env`: usa outro arquivo de substituições.
- `--sem-paginas`: remove os marcadores `--- Página N ---`.
- `--case-sensitive`: diferencia maiúsculas de minúsculas na substituição (por padrão, a busca ignora maiúsculas e minúsculas).
