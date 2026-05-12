"""Módulo responsável pela interface visual e interativa no terminal."""

import sys
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.syntax import Syntax
from rich.table import Table

from oswald.schemas.commit import CommitPlan, CommitSuggestion


class DisplayHandler:
    """Gerencia a exibição de informações e interações com o usuário."""

    def __init__(self, use_rich: bool = True) -> None:
        self.use_rich = use_rich
        self.console = Console(force_terminal=use_rich, color_system="auto" if use_rich else None)

    def print_error(self, message: str) -> None:
        """Exibe uma mensagem de erro estilizada."""
        if self.use_rich:
            self.console.print(f"[bold red]❌ Erro:[/bold red] {message}")
        else:
            print(f"Erro: {message}", file=sys.stderr)

    def print_warning(self, message: str) -> None:
        """Exibe um aviso estilizado."""
        if self.use_rich:
            self.console.print(f"[bold yellow]⚠️ Aviso:[/bold yellow] {message}")
        else:
            print(f"Aviso: {message}")

    def display_plan(self, plan: CommitPlan) -> None:
        """Exibe o plano de commits sugerido pela LLM."""
        if not self.use_rich:
            self._display_plan_plain(plan)
            return

        self.console.print("\n[bold cyan]🚀 Oswald encontrou as seguintes sugestões de commit:[/bold cyan]\n")

        for i, commit in enumerate(plan.commits, 1):
            table = Table(show_header=False, box=None, padding=(0, 1))
            table.add_row("[bold magenta]Mensagem:[/bold magenta]", f"[green]{commit.message}[/green]")
            table.add_row("[bold magenta]Arquivos:[/bold magenta]", ", ".join(commit.files))

            self.console.print(Panel(
                table,
                title=f"[bold]Commit #{i}[/bold]",
                title_align="left",
                border_style="blue",
                expand=False
            ))
            
            # Exibe o rationale em um bloco sutil
            self.console.print(f"  [italic byte_color]Rationale:[/italic byte_color] [dim]{commit.rationale}[/dim]\n")

    def _display_plan_plain(self, plan: CommitPlan) -> None:
        """Exibe o plano em texto puro para terminais simples."""
        print("\nSugestões de Commit do Oswald:\n")
        for i, commit in enumerate(plan.commits, 1):
            print(f"--- Commit #{i} ---")
            print(f"Mensagem: {commit.message}")
            print(f"Arquivos: {', '.join(commit.files)}")
            print(f"Rationale: {commit.rationale}\n")

    def ask_confirmation(self, suggestion: CommitSuggestion) -> str:
        """Pede confirmação para um commit específico.
        
        Retorna: 'y' (sim), 'n' (não), 'e' (editar), 'a' (abortar).
        """
        if not self.use_rich:
            return self._ask_confirmation_plain()

        choices = ["y", "n", "e", "a"]
        prompt_msg = (
            "\n[bold white]Deseja aplicar este commit?[/bold white] "
            "([green]y[/green]es / [yellow]n[/yellow]o / [cyan]e[/cyan]dit / [red]a[/red]bort)"
        )
        return Prompt.ask(prompt_msg, choices=choices, default="y").lower()

    def _ask_confirmation_plain(self) -> str:
        """Versão simplificada do prompt de confirmação."""
        while True:
            choice = input("Aplicar este commit? (y/n/e/a) [y]: ").lower().strip()
            if not choice:
                return "y"
            if choice in ["y", "n", "e", "a"]:
                return choice
            print("Opção inválida.")
