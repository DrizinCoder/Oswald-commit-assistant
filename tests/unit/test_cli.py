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
from oswald.schemas.commit import CommitPlan


class TestCliMain:
    @patch("oswald.cli.main.GitAdapter")
    @patch("oswald.cli.main.DisplayHandler")
    def test_main_success(
        self, mock_display_cls: MagicMock, mock_git_adapter: MagicMock
    ) -> None:
        mock_instance = mock_git_adapter.return_value
        mock_instance.capture_all.return_value = MagicMock()
        mock_display = mock_display_cls.return_value

        with patch("oswald.cli.main.RepoStateValidator"), patch(
            "oswald.cli.main.DiffPreprocessor"
        ), patch("oswald.cli.main.PromptBuilder") as mock_builder, patch(
            "oswald.cli.main.GenAIAdapter"
        ) as mock_genai, patch(
            "oswald.cli.main.save_recovery_plan"
        ), patch(
            "oswald.cli.main.clean_recovery_plan"
        ):
            mock_builder_instance = mock_builder.return_value
            mock_builder_instance.build.return_value = "prompt teste"

            mock_genai_instance = mock_genai.return_value
            mock_genai_instance.generate_commits.return_value = CommitPlan(commits=[])

            # Simula usuário aceitando ou não tendo commits
            mock_display.ask_confirmation.return_value = "n"

            with patch.object(sys, "argv", ["oswald"]), patch.dict(
                "oswald.cli.main.os.environ", {"GOOGLE_API_KEY": "fake"}
            ):
                exit_code = main()

        assert exit_code == 0
        mock_display.display_plan.assert_called_once()

    @patch("oswald.cli.main.GitAdapter")
    @patch("oswald.cli.main.DisplayHandler")
    def test_not_a_git_repo(
        self, mock_display_cls: MagicMock, mock_git_adapter: MagicMock
    ) -> None:
        mock_git_adapter.side_effect = NotAGitRepoError("/fake")
        mock_display = mock_display_cls.return_value

        with patch.object(sys, "argv", ["oswald"]), patch.dict(
            "oswald.cli.main.os.environ", {"GOOGLE_API_KEY": "fake"}
        ):
            exit_code = main()

        assert exit_code == 1
        mock_display.print_error.assert_called_with(
            "O diretório atual não é um repositório git."
        )

    @patch("oswald.cli.main.GitAdapter")
    @patch("oswald.cli.main.DisplayHandler")
    def test_nothing_to_commit(
        self, mock_display_cls: MagicMock, mock_git_adapter: MagicMock
    ) -> None:
        mock_instance = mock_git_adapter.return_value
        mock_instance.capture_all.return_value = MagicMock()
        mock_display = mock_display_cls.return_value

        with patch("oswald.cli.main.RepoStateValidator") as mock_validator:
            mock_validator_instance = mock_validator.return_value
            mock_validator_instance.validate.side_effect = NothingToCommitError()

            with patch.object(sys, "argv", ["oswald"]), patch.dict(
                "oswald.cli.main.os.environ", {"GOOGLE_API_KEY": "fake"}
            ):
                exit_code = main()

        assert exit_code == 0
        # Verifica se chamou o console.print do display
        assert mock_display.console.print.called

    @patch("oswald.cli.main.GitAdapter")
    @patch("oswald.cli.main.DisplayHandler")
    def test_merge_conflict(
        self, mock_display_cls: MagicMock, mock_git_adapter: MagicMock
    ) -> None:
        mock_instance = mock_git_adapter.return_value
        mock_instance.capture_all.return_value = MagicMock()
        mock_display = mock_display_cls.return_value

        with patch("oswald.cli.main.RepoStateValidator") as mock_validator:
            mock_validator_instance = mock_validator.return_value
            mock_validator_instance.validate.side_effect = MergeConflictError(["file.py"])

            with patch.object(sys, "argv", ["oswald"]), patch.dict(
                "oswald.cli.main.os.environ", {"GOOGLE_API_KEY": "fake"}
            ):
                exit_code = main()

        assert exit_code == 1
        mock_display.print_error.assert_called()

    @patch("oswald.cli.main.GitAdapter")
    @patch("oswald.cli.main.DisplayHandler")
    def test_git_error(self, mock_display_cls: MagicMock, mock_git_adapter: MagicMock) -> None:
        mock_git_adapter.side_effect = GitError("git diff", "fatal error")
        mock_display = mock_display_cls.return_value

        with patch.object(sys, "argv", ["oswald"]), patch.dict(
            "oswald.cli.main.os.environ", {"GOOGLE_API_KEY": "fake"}
        ):
            exit_code = main()

        assert exit_code == 1
        mock_display.print_error.assert_called()
