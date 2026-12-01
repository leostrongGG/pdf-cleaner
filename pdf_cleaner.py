#!/usr/bin/env python3
"""Conversor de PDF jurídico para TXT limpo e anonimizado para chats de IA."""

import argparse
import ast
import re
import sys
from pathlib import Path

import pymupdf


def carregar_substituicoes(caminho_env: Path) -> list[tuple[str, str]]:
    """Lê o arquivo .env de substituições e retorna pares (termo, substituto) ordenados."""
    if not caminho_env.exists():
        print(f"Aviso: arquivo de substituições não encontrado em '{caminho_env}'.", file=sys.stderr)
        return []

    pares: list[tuple[str, str]] = []
    for num_linha, linha in enumerate(caminho_env.read_text(encoding="utf-8").splitlines(), start=1):
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        if "=" not in linha:
            print(f"Aviso: linha {num_linha} ignorada (sem '='): {linha}", file=sys.stderr)
            continue

        chave, valor = linha.split("=", 1)
        chave_str = chave.strip()
        valor_str = _remover_aspas(valor.strip())

        if chave_str.startswith("[") and chave_str.endswith("]"):
            try:
                termos = ast.literal_eval(chave_str)
                if isinstance(termos, list):
                    for termo in termos:
                        termo_limpo = str(termo).strip()
                        if termo_limpo:
                            pares.append((termo_limpo, valor_str))
                    continue
            except (ValueError, SyntaxError):
                print(f"Aviso: lista inválida na linha {num_linha}: {linha}", file=sys.stderr)
                continue

        chave_limpa = _remover_aspas(chave_str)
        if chave_limpa:
            pares.append((chave_limpa, valor_str))

    # Ordena do maior para o menor termo para evitar substituições parciais
    pares.sort(key=lambda item: len(item[0]), reverse=True)
    return pares


def _remover_aspas(texto: str) -> str:
    if len(texto) >= 2 and texto[0] == texto[-1] and texto[0] in ('"', "'"):
        return texto[1:-1]
    return texto


def extrair_texto_pdf(caminho_pdf: Path, incluir_paginas: bool = True) -> str:
    """Extrai o texto de todas as páginas de um PDF."""
    partes: list[str] = []
    with pymupdf.open(caminho_pdf) as doc:
        for indice, pagina in enumerate(doc, start=1):
            texto_pagina = pagina.get_text("text").strip()
            if not texto_pagina:
                continue
            if incluir_paginas:
                partes.append(f"--- Página {indice} ---\n{texto_pagina}")
            else:
                partes.append(texto_pagina)
    return "\n\n".join(partes)


def limpar_texto(texto: str) -> str:
    """Normaliza quebras de linha e espaços excessivos para leitura em chats de IA."""
    # Remove espaços no fim das linhas
    texto = re.sub(r"[ \t]+$", "", texto, flags=re.MULTILINE)
    # Reduz 3+ quebras de linha consecutivas para no máximo 2
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip() + "\n"


def aplicar_substituicoes(
    texto: str,
    substituicoes: list[tuple[str, str]],
    case_sensitive: bool = True,
) -> tuple[str, dict[str, int]]:
    """Substitui termos sensíveis no texto, tolerando quebras de linha/espaços do PDF."""
    contagem: dict[str, int] = {}
    flags = 0 if case_sensitive else re.IGNORECASE

    for original, substituto in substituicoes:
        # Permite que espaços no termo original casem com qualquer espaço/quebra de linha no PDF
        partes_escapadas = [re.escape(p) for p in original.split()]
        if not partes_escapadas:
            continue
        padrao = re.compile(r"\s+".join(partes_escapadas), flags=flags)
        texto, n = padrao.subn(substituto, texto)
        if n > 0:
            contagem[f"{original} -> {substituto}"] = n

    return texto, contagem


def processar_pdf(
    caminho_pdf: Path,
    caminho_env: Path,
    caminho_saida: Path | None = None,
    incluir_paginas: bool = True,
    case_sensitive: bool = True,
) -> Path:
    """Executa extração, limpeza e anonimização de um PDF para TXT."""
    if not caminho_pdf.exists():
        raise FileNotFoundError(f"Arquivo PDF não encontrado: {caminho_pdf}")

    destino = caminho_saida or caminho_pdf.with_suffix(".txt")
    substituicoes = carregar_substituicoes(caminho_env)

    texto = extrair_texto_pdf(caminho_pdf, incluir_paginas=incluir_paginas)
    texto = limpar_texto(texto)
    texto, contagem = aplicar_substituicoes(texto, substituicoes, case_sensitive=case_sensitive)

    destino.write_text(texto, encoding="utf-8")

    print(f"Arquivo gerado: {destino}")
    if contagem:
        print("Substituições realizadas:")
        for regra, qtd in contagem.items():
            print(f"  - {regra}: {qtd}x")
    else:
        print("Nenhuma substituição aplicada.")

    return destino


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Converte PDF para TXT limpo e substitui termos sensíveis via arquivo .env."
    )
    parser.add_argument("pdf", type=Path, help="Caminho do arquivo PDF de entrada.")
    parser.add_argument(
        "-e",
        "--env",
        type=Path,
        default=Path(__file__).parent / "substituicoes.env",
        help="Arquivo .env com as substituições (padrão: substituicoes.env na pasta do script).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Caminho do arquivo TXT de saída (padrão: mesmo nome do PDF com extensão .txt).",
    )
    parser.add_argument(
        "--sem-paginas",
        action="store_true",
        help="Não incluir marcadores '--- Página N ---' no TXT.",
    )
    parser.add_argument(
        "--ignore-case",
        action="store_true",
        help="Ignorar diferenças entre maiúsculas e minúsculas nas substituições.",
    )

    args = parser.parse_args()
    processar_pdf(
        caminho_pdf=args.pdf,
        caminho_env=args.env,
        caminho_saida=args.output,
        incluir_paginas=not args.sem_paginas,
        case_sensitive=not args.ignore_case,
    )


if __name__ == "__main__":
    main()
