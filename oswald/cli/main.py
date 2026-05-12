"""Entrypoint do CLI."""

import argparse
import os
import sys
from pathlib import Path

from oswald.adapters.git import GitAdapter
from oswald.adapters.llm import GenAIAdapter
from oswald.core.exceptions import (
    GitError,
    MergeConflictError,
    NotAGitRepoError,
    NothingToCommitError,
)
from oswald.core.preprocessor import DiffPreprocessor, RepoStateValidator
from oswald.core.prompt_builder import PromptBuilder


def main() -> int:
    """Entrypoint principal do Oswald."""
    parser = argparse.ArgumentParser(
        description="Oswald Commit Assistant - Analisa mudanças no git e propõe commits."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Apenas exibe os comandos que seriam executados, sem aplicá-los",
    )
    args = parser.parse_args()

    if "GOOGLE_API_KEY" not in os.environ:
        print("❌ Erro: Variável de ambiente GOOGLE_API_KEY não encontrada.", file=sys.stderr)
        print(
            "Por favor, configure sua chave da API do Google Gemini antes de continuar.",
            file=sys.stderr,
        )
        return 1

    try:
        adapter = GitAdapter(Path.cwd())
        raw_context = adapter.capture_all()

        validator = RepoStateValidator()
        validator.validate(raw_context)

        preprocessor = DiffPreprocessor()
        processed_context = preprocessor.process(raw_context)

        builder = PromptBuilder()
        prompt = builder.build(processed_context)

        genai_adapter = GenAIAdapter()
        plan = genai_adapter.generate_commits(prompt, processed_context.modified_files_set)

        adapter.apply_plan(plan, dry_run=args.dry_run)
        return 0

    except NotAGitRepoError:
        print("Erro: O diretório atual não é um repositório git.", file=sys.stderr)
        return 1
    except NothingToCommitError:
        print("Nada para commitar. A working tree está limpa.")
        return 0
    except MergeConflictError as e:
        print(e, file=sys.stderr)
        return 1
    except GitError as e:
        print(e, file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Erro inesperado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
