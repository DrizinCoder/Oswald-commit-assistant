"""Testes para o entrypoint do CLI."""

import sys
from unittest.mock import MagicMock, patch

from oswald.cli.main import main
from oswald.core.exceptions import (
    GitError,
    MergeConflictError,
    NotAGitRepoError,
    NothingToCommitError,
)


class TestCliMain:
    @patch("oswald.cli.main.GitAdapter")
    def test_main_success(self, mock_git_adapter: MagicMock, capsys: MagicMock) -> None:
        mock_instance = mock_git_adapter.return_value
        mock_instance.capture_all.return_value = MagicMock()

        with patch("oswald.cli.main.RepoStateValidator"), patch(
            "oswald.cli.main.DiffPreprocessor"
        ), patch("oswald.cli.main.PromptBuilder") as mock_builder, patch(
            "oswald.cli.main.GenAIAdapter"
        ) as mock_genai:
            mock_builder_instance = mock_builder.return_value
            mock_builder_instance.build.return_value = "prompt teste"

            mock_genai_instance = mock_genai.return_value
            mock_genai_instance.generate_commits.return_value = MagicMock()

            # Evita parsear sys.argv real do pytest
            with patch.object(sys, "argv", ["oswald"]), patch.dict("oswald.cli.main.os.environ", {"GOOGLE_API_KEY": "fake"}):
                    exit_code = main()

        assert exit_code == 0
        mock_instance.apply_plan.assert_called_once()

    @patch("oswald.cli.main.GitAdapter")
    def test_not_a_git_repo(
        self, mock_git_adapter: MagicMock, capsys: MagicMock
    ) -> None:
        mock_git_adapter.side_effect = NotAGitRepoError("/fake")

        with patch.object(sys, "argv", ["oswald"]), patch.dict("oswald.cli.main.os.environ", {"GOOGLE_API_KEY": "fake"}):
                exit_code = main()

        captured = capsys.readouterr()
        assert exit_code == 1
        assert "não é um repositório git" in captured.err.lower()

    @patch("oswald.cli.main.GitAdapter")
    def test_nothing_to_commit(
        self, mock_git_adapter: MagicMock, capsys: MagicMock
    ) -> None:
        mock_instance = mock_git_adapter.return_value
        mock_instance.capture_all.return_value = MagicMock()

        with patch("oswald.cli.main.RepoStateValidator") as mock_validator:
            mock_validator_instance = mock_validator.return_value
            mock_validator_instance.validate.side_effect = NothingToCommitError()

            with patch.object(sys, "argv", ["oswald"]):
                exit_code = main()

        captured = capsys.readouterr()
        assert exit_code == 0
        assert "Nada para commitar" in captured.out

    @patch("oswald.cli.main.GitAdapter")
    def test_merge_conflict(
        self, mock_git_adapter: MagicMock, capsys: MagicMock
    ) -> None:
        mock_instance = mock_git_adapter.return_value
        mock_instance.capture_all.return_value = MagicMock()

        with patch("oswald.cli.main.RepoStateValidator") as mock_validator:
            mock_validator_instance = mock_validator.return_value
            mock_validator_instance.validate.side_effect = MergeConflictError(["file.py"])

            with patch.object(sys, "argv", ["oswald"]):
                exit_code = main()

        captured = capsys.readouterr()
        assert exit_code == 1
        assert "Conflitos de merge detectados" in captured.err

    @patch("oswald.cli.main.GitAdapter")
    def test_git_error(self, mock_git_adapter: MagicMock, capsys: MagicMock) -> None:
        mock_git_adapter.side_effect = GitError("git diff", "fatal error")

        with patch.object(sys, "argv", ["oswald"]):
            exit_code = main()

        captured = capsys.readouterr()
        assert exit_code == 1
        assert "Erro ao executar 'git diff'" in captured.err
