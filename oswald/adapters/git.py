"""Adapter para execução de comandos git via subprocess.

Responsabilidade única: executar comandos git e retornar output cru.
Nenhuma lógica de negócio — apenas I/O com o binário do git.
"""

import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from oswald.core.exceptions import GitError, NotAGitRepoError
from oswald.schemas.commit import CommitPlan
from oswald.schemas.git import RawGitContext


class GitAdapter:
    """Encapsula chamadas ao git via subprocess."""

    def __init__(self, repo_path: Path) -> None:
        self.repo_path = repo_path.resolve()
        self._validate_is_git_repo()

    def _validate_is_git_repo(self) -> None:
        """Valida que o caminho é um repositório git."""
        try:
            self._run_git("rev-parse", "--git-dir")
        except GitError as exc:
            raise NotAGitRepoError(str(self.repo_path)) from exc

    def _run_git(self, *args: str) -> str:
        """Executa um comando git e retorna stdout.

        Raises:
            GitError: se o comando falhar.
        """
        cmd = ["git", "-C", str(self.repo_path), *args]
        cmd_str = " ".join(cmd)
        try:
            result = subprocess.run(
                cmd,
                check=True,
                timeout=30,
                capture_output=True,
                text=True,
            )
        except subprocess.TimeoutExpired:
            raise GitError(cmd_str, "Timeout ao executar o comando")
        except subprocess.CalledProcessError as exc:
            raise GitError(
                command=cmd_str,
                stderr=exc.stderr.strip(),
            ) from exc
        return result.stdout

    def execute_commit(self, files: list[str], message: str) -> None:
        """Executa git add seguido de git commit para um conjunto de arquivos.
        
        Este método é estritamente sequencial para garantir a integridade do índice.
        """
        if not files:
            return

        # 1. git add <files>
        self._run_git("add", *files)

        # 2. git commit -m <message>
        self._run_git("commit", "-m", message)

    def apply_plan(self, plan: CommitPlan, dry_run: bool = False) -> None:
        """Exibe o plano de comandos se for dry-run."""
        if not dry_run:
            return

        print("\n[DRY-RUN] Comandos que seriam executados:\n")
        for i, commit in enumerate(plan.commits, 1):
            files_str = " ".join(f"'{f}'" for f in commit.files)
            print(f"git add {files_str}")
            print(f"git commit -m '{commit.message}'")
            print()

    def capture_status(self) -> str:
        """Executa `git status --porcelain` e retorna o output."""
        return self._run_git("status", "--porcelain")

    def capture_diff(self) -> str:
        """Executa `git diff HEAD`. Fallback para `git diff --cached` em repos sem commits."""
        try:
            return self._run_git("diff", "HEAD")
        except GitError:
            # Repo sem commits ainda — HEAD não existe
            return self._run_git("diff", "--cached")

    def capture_log(self, count: int = 10) -> str:
        """Executa `git log --oneline` e retorna as últimas N entradas."""
        try:
            return self._run_git("log", "--oneline", f"-{count}")
        except GitError:
            # Repo sem commits — log vazio é esperado
            return ""

    def capture_all(self) -> RawGitContext:
        """Captura status, diff e log em paralelo via ThreadPoolExecutor.

        Threads são suficientes pois as chamadas são I/O bound (subprocessos).
        Exceções propagam normalmente via .result().
        """
        with ThreadPoolExecutor(max_workers=3) as executor:
            fut_status = executor.submit(self.capture_status)
            fut_diff = executor.submit(self.capture_diff)
            fut_log = executor.submit(self.capture_log)

        return RawGitContext(
            status=fut_status.result(),
            diff=fut_diff.result(),
            log=fut_log.result(),
            repo_path=self.repo_path,
        )
