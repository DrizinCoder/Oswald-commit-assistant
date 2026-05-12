"""Schemas para dados capturados do git.

DTOs que fazem a ponte entre o adapter (captura crua) e o preprocessor
(filtragem e normalização), sem criar acoplamento direto entre as camadas.
"""

from pathlib import Path

from pydantic import BaseModel, Field


class RawGitContext(BaseModel):
    """Dados crus capturados diretamente dos comandos git."""

    status: str = Field(description="Output de git status --porcelain")
    diff: str = Field(description="Output de git diff HEAD")
    log: str = Field(description="Output de git log --oneline -N")
    repo_path: Path = Field(description="Caminho absoluto do repositório")


class ProcessedGitContext(BaseModel):
    """Dados git após filtragem, truncamento e normalização."""

    status: str = Field(description="Status porcelain original")
    diff: str = Field(description="Diff filtrado e truncado")
    log: str = Field(description="Log normalizado (hash + mensagem)")
    warnings: list[str] = Field(
        default=[],
        description="Avisos gerados durante o processamento (arquivos filtrados, diffs truncados)",
    )

    @property
    def modified_files_set(self) -> set[str]:
        """Extrai os nomes de arquivos do status (git status --porcelain)."""
        if not self.status:
            return set()

        files = set()
        for line in self.status.splitlines():
            if len(line) > 3:
                filepath = line[3:].strip().strip('"')
                if filepath:
                    files.add(filepath)
        return files
