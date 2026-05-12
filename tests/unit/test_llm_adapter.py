"""Testes para o GenAIAdapter e sua lógica de retries/fallback."""

from unittest.mock import MagicMock, patch

import pytest

from oswald.adapters.llm import GenAIAdapter
from oswald.core.exceptions import LLMError, LLMValidationError
from oswald.schemas.commit import CommitPlan, CommitSuggestion


@pytest.fixture
def valid_files() -> set[str]:
    return {"src/main.py", "tests/test_main.py"}


@pytest.fixture
def mock_commit_plan() -> CommitPlan:
    return CommitPlan(
        commits=[
            CommitSuggestion(
                message="feat: ok",
                files=["src/main.py"],
                rationale="test rationale",
            )
        ]
    )


class TestGenAIAdapter:
    @patch("oswald.adapters.llm.genai.Client")
    def test_generate_commits_success_first_try(
        self, mock_client_cls: MagicMock, valid_files: set[str], mock_commit_plan: CommitPlan
    ) -> None:
        mock_client = mock_client_cls.return_value
        mock_response = MagicMock()
        mock_response.parsed = mock_commit_plan
        mock_client.models.generate_content.return_value = mock_response

        adapter = GenAIAdapter(api_key="fake")
        result = adapter.generate_commits("prompt test", valid_files)

        assert result == mock_commit_plan
        assert mock_client.models.generate_content.call_count == 1
        _, kwargs = mock_client.models.generate_content.call_args
        assert kwargs["model"] == "gemma-3-27b-it"

    @patch("oswald.adapters.llm.genai.Client")
    @patch("oswald.adapters.llm.time.sleep")
    def test_generate_commits_retry_on_validation_error(
        self,
        mock_sleep: MagicMock,
        mock_client_cls: MagicMock,
        valid_files: set[str],
        mock_commit_plan: CommitPlan,
    ) -> None:
        mock_client = mock_client_cls.return_value

        bad_plan = CommitPlan(
            commits=[CommitSuggestion(message="bad", files=["fake_hallucinated.py"], rationale="")]
        )
        bad_response = MagicMock()
        bad_response.parsed = bad_plan

        good_response = MagicMock()
        good_response.parsed = mock_commit_plan

        # Falha na 1a tentativa (arquivo inexistente), acerta na 2a
        mock_client.models.generate_content.side_effect = [bad_response, good_response]

        adapter = GenAIAdapter(api_key="fake")
        result = adapter.generate_commits("prompt test", valid_files)

        assert result == mock_commit_plan
        assert mock_client.models.generate_content.call_count == 2
        mock_sleep.assert_called_once_with(1)  # Delay da segunda tentativa

    @patch("oswald.adapters.llm.genai.Client")
    @patch("oswald.adapters.llm.time.sleep")
    def test_generate_commits_fallback_to_gemini(
        self,
        mock_sleep: MagicMock,
        mock_client_cls: MagicMock,
        valid_files: set[str],
        mock_commit_plan: CommitPlan,
    ) -> None:
        mock_client = mock_client_cls.return_value

        # 3 falhas de API seguidas
        mock_client.models.generate_content.side_effect = [
            Exception("API Error 1"),
            Exception("API Error 2"),
            Exception("API Error 3"),
            MagicMock(parsed=mock_commit_plan),  # Sucesso no fallback (4ª tentativa)
        ]

        adapter = GenAIAdapter(api_key="fake")
        result = adapter.generate_commits("prompt test", valid_files)

        assert result == mock_commit_plan
        assert mock_client.models.generate_content.call_count == 4

        # Verifica se a última chamada usou o modelo de fallback
        last_call_kwargs = mock_client.models.generate_content.call_args_list[-1].kwargs
        assert last_call_kwargs["model"] == "gemini-2.5-flash"

    @patch("oswald.adapters.llm.genai.Client")
    @patch("oswald.adapters.llm.time.sleep")
    def test_generate_commits_total_failure(
        self, mock_sleep: MagicMock, mock_client_cls: MagicMock, valid_files: set[str]
    ) -> None:
        mock_client = mock_client_cls.return_value
        # Falha em todas as 4 tentativas
        mock_client.models.generate_content.side_effect = Exception("Fatal API Error")

        adapter = GenAIAdapter(api_key="fake")
        with pytest.raises(LLMError, match="Falha após todas as tentativas"):
            adapter.generate_commits("prompt test", valid_files)

        assert mock_client.models.generate_content.call_count == 4

    def test_validate_files_empty_commits(self) -> None:
        adapter = GenAIAdapter(api_key="fake")
        empty_plan = CommitPlan(commits=[])

        with pytest.raises(LLMValidationError, match="vazio"):
            adapter._validate_files(empty_plan, {"src/main.py"})
