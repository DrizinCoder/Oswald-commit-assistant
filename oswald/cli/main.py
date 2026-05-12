"""Entrypoint do CLI."""

import argparse
import sys
from pathlib import Path

from oswald.adapters.git import GitAdapter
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
    # Argumentos do CLI entrarão aqui no futuro (--dry-run, --amend)
    parser.parse_args()

    try:
        adapter = GitAdapter(Path.cwd())
        raw_context = adapter.capture_all()

        validator = RepoStateValidator()
        validator.validate(raw_context)

        preprocessor = DiffPreprocessor()
        processed_context = preprocessor.process(raw_context)

        builder = PromptBuilder()
        prompt = builder.build(processed_context)

        print("Análise concluída com sucesso.")
        print(f"Prompt gerado com {len(prompt)} caracteres.")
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
