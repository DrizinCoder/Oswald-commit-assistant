"""Entrypoint do CLI."""

import argparse
import os
import sys
from pathlib import Path

from oswald.adapters.git import GitAdapter
from oswald.adapters.llm import GenAIAdapter
from oswald.cli.display import DisplayHandler
from oswald.cli.editor import edit_message
from oswald.core.exceptions import (
    GitError,
    MergeConflictError,
    NotAGitRepoError,
    NothingToCommitError,
)
from oswald.core.preprocessor import DiffPreprocessor, RepoStateValidator
from oswald.core.prompt_builder import PromptBuilder
from oswald.core.recovery import clean_recovery_plan, save_recovery_plan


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
    parser.add_argument(
        "--no-rich",
        action="store_true",
        help="Desativa a interface visual estilizada (Rich)",
    )
    args = parser.parse_args()

    # Inicializa o handler de exibição
    display = DisplayHandler(use_rich=not args.no_rich)

    if "GOOGLE_API_KEY" not in os.environ:
        display.print_error("Variável de ambiente GOOGLE_API_KEY não encontrada.")
        display.console.print(
            "Por favor, configure sua chave da API do Google Gemini antes de continuar.",
            style="yellow"
        )
        return 1

    try:
        repo_path = Path.cwd()
        adapter = GitAdapter(repo_path)
        raw_context = adapter.capture_all()

        validator = RepoStateValidator()
        validator.validate(raw_context)

        preprocessor = DiffPreprocessor()
        processed_context = preprocessor.process(raw_context)

        builder = PromptBuilder()
        prompt = builder.build(processed_context)

        # Geração do plano
        genai_adapter = GenAIAdapter()
        plan = genai_adapter.generate_commits(prompt, processed_context.modified_files_set)

        # 1. Modo Dry Run (Apenas exibe e sai)
        if args.dry_run:
            adapter.apply_plan(plan, dry_run=True)
            return 0

        # 2. Persistência de Recuperação
        save_recovery_plan(plan, repo_path)

        # 3. Loop Interativo de Execução
        display.display_plan(plan)
        
        for commit in plan.commits:
            choice = display.ask_confirmation(commit)

            if choice == "a": # Abortar
                display.print_warning("Execução abortada pelo usuário.")
                break
            elif choice == "n": # Pular
                continue
            elif choice == "e": # Editar
                commit.message = edit_message(commit.message)
                # Após editar, assume-se que o usuário quer aplicar
                adapter.execute_commit(commit.files, commit.message)
                display.console.print(f"[bold green]✓[/bold green] Commit aplicado: {commit.message}")
            elif choice == "y": # Sim
                adapter.execute_commit(commit.files, commit.message)
                display.console.print(f"[bold green]✓[/bold green] Commit aplicado: {commit.message}")

        # Limpa o recovery se chegou ao fim
        clean_recovery_plan(repo_path)
        return 0

    except NotAGitRepoError:
        display.print_error("O diretório atual não é um repositório git.")
        return 1
    except NothingToCommitError:
        display.console.print("[bold green]✅ Nada para commitar. A working tree está limpa.[/bold green]")
        return 0
    except MergeConflictError as e:
        display.print_error(str(e))
        return 1
    except GitError as e:
        display.print_error(f"Erro no Git: {e}")
        return 1
    except Exception as e:
        display.print_error(f"Erro inesperado: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
