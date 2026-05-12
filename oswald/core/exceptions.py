"""Exceções customizadas do Oswald.

Hierarquia:
    OswaldError
    ├── GitError
    ├── InvalidRepoStateError
    │   ├── NotAGitRepoError
    │   ├── NothingToCommitError
    │   └── MergeConflictError
"""


class OswaldError(Exception):
    """Exceção base para todos os erros do Oswald."""


class GitError(OswaldError):
    """Erro genérico ao executar comandos git via subprocess."""

    def __init__(self, command: str, stderr: str) -> None:
        self.command = command
        self.stderr = stderr
        super().__init__(f"Erro ao executar '{command}': {stderr}")


class InvalidRepoStateError(OswaldError):
    """Base para estados do repositório que impedem a execução.

    Ponto de extensão para futuras validações (rebase em andamento,
    cherry-pick pendente, etc.).
    """


class NotAGitRepoError(InvalidRepoStateError):
    """O diretório especificado não é um repositório git."""

    def __init__(self, path: str) -> None:
        self.path = path
        super().__init__(f"Não é um repositório git: {path}")


class NothingToCommitError(InvalidRepoStateError):
    """Não há mudanças para commitar (working tree clean)."""

    def __init__(self) -> None:
        super().__init__("Nada para commitar — working tree está limpa")


class MergeConflictError(InvalidRepoStateError):
    """Conflitos de merge detectados no repositório."""

    def __init__(self, conflicting_files: list[str]) -> None:
        self.conflicting_files = conflicting_files
        files_str = ", ".join(conflicting_files)
        super().__init__(
            f"Conflitos de merge detectados em: {files_str}. "
            "Resolva os conflitos antes de usar o Oswald."
        )


class LLMError(OswaldError):
    """Erro de comunicação ou resposta inesperada da LLM."""


class LLMValidationError(LLMError):
    """A LLM retornou uma resposta estruturalmente inválida ou alucinou dados."""
