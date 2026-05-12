"""Testes do GitAdapter com repositórios git temporários."""

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from oswald.adapters.git import GitAdapter
from oswald.core.exceptions import GitError, NotAGitRepoError
from oswald.schemas.git import RawGitContext


@pytest.fixture()
def git_repo(tmp_path: Path) -> Path:
    """Cria um repositório git temporário com um commit inicial."""
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(tmp_path), "config", "user.email", "test@test.com"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(tmp_path), "config", "user.name", "Test"],
        check=True,
        capture_output=True,
    )

    # Commit inicial
    readme = tmp_path / "README.md"
    readme.write_text("# Test")
    subprocess.run(
        ["git", "-C", str(tmp_path), "add", "."],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(tmp_path), "commit", "-m", "init: commit inicial"],
        check=True,
        capture_output=True,
    )
    return tmp_path


@pytest.fixture()
def empty_git_repo(tmp_path: Path) -> Path:
    """Cria um repositório git temporário sem nenhum commit."""
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(tmp_path), "config", "user.email", "test@test.com"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(tmp_path), "config", "user.name", "Test"],
        check=True,
        capture_output=True,
    )
    return tmp_path


class TestCaptureStatus:
    def test_returns_porcelain_output(self, git_repo: Path) -> None:
        new_file = git_repo / "new.py"
        new_file.write_text("print('hello')")

        adapter = GitAdapter(git_repo)
        status = adapter.capture_status()

        assert "new.py" in status
        assert "??" in status  # untracked no porcelain

    def test_empty_status_when_clean(self, git_repo: Path) -> None:
        adapter = GitAdapter(git_repo)
        status = adapter.capture_status()

        assert status.strip() == ""


class TestCaptureDiff:
    def test_returns_changes(self, git_repo: Path) -> None:
        readme = git_repo / "README.md"
        readme.write_text("# Test\n\nModificado")

        adapter = GitAdapter(git_repo)
        diff = adapter.capture_diff()

        assert "Modificado" in diff
        assert "diff --git" in diff

    def test_fallback_empty_repo(self, empty_git_repo: Path) -> None:
        """Repo sem commits usa fallback para git diff --cached."""
        new_file = empty_git_repo / "main.py"
        new_file.write_text("print('init')")
        subprocess.run(
            ["git", "-C", str(empty_git_repo), "add", "."],
            check=True,
            capture_output=True,
        )

        adapter = GitAdapter(empty_git_repo)
        diff = adapter.capture_diff()

        assert "main.py" in diff


class TestCaptureLog:
    def test_returns_recent_commits(self, git_repo: Path) -> None:
        adapter = GitAdapter(git_repo)
        log = adapter.capture_log()

        assert "init: commit inicial" in log

    def test_empty_repo_returns_empty(self, empty_git_repo: Path) -> None:
        adapter = GitAdapter(empty_git_repo)
        log = adapter.capture_log()

        assert log == ""


class TestCaptureAll:
    def test_returns_raw_context(self, git_repo: Path) -> None:
        readme = git_repo / "README.md"
        readme.write_text("# Test\n\nAlterado para teste")

        adapter = GitAdapter(git_repo)
        context = adapter.capture_all()

        assert isinstance(context, RawGitContext)
        assert "README.md" in context.status
        assert "Alterado para teste" in context.diff
        assert "init: commit inicial" in context.log
        assert context.repo_path == git_repo.resolve()

    def test_propagates_exception_from_thread(self, tmp_path: Path) -> None:
        """Exceção levantada dentro da thread é relançada via .result()."""
        git_repo_path = tmp_path / "fake_repo"
        git_repo_path.mkdir()
        # Inicializa git para passar a validação do __init__
        subprocess.run(
            ["git", "init", str(git_repo_path)], check=True, capture_output=True
        )

        adapter = GitAdapter(git_repo_path)

        # Simula falha no capture_status para forçar exceção dentro da thread
        with (
            patch.object(
                adapter,
                "capture_status",
                side_effect=GitError(command="git status", stderr="simulated failure"),
            ),
            pytest.raises(GitError, match="simulated failure"),
        ):
            adapter.capture_all()


class TestNotAGitRepo:
    def test_raises_error(self, tmp_path: Path) -> None:
        not_a_repo = tmp_path / "not_a_repo"
        not_a_repo.mkdir()

        with pytest.raises(NotAGitRepoError, match="Não é um repositório git"):
            GitAdapter(not_a_repo)
