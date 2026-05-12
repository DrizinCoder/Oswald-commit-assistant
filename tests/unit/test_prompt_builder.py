"""Testes para o PromptBuilder."""

from oswald.core.prompt_builder import (
    FEW_SHOT_EXAMPLES,
    SYSTEM_INSTRUCTION,
    PromptBuilder,
)
from oswald.schemas.git import ProcessedGitContext


class TestPromptBuilder:
    def test_build_includes_all_parts(self) -> None:
        context = ProcessedGitContext(
            status="M file.py",
            diff="diff --git a/file.py",
            log="abc1234 refactor: init",
            warnings=["warning 1"],
        )
        builder = PromptBuilder()
        prompt = builder.build(context)

        # Deve conter o template base
        assert SYSTEM_INSTRUCTION in prompt
        assert FEW_SHOT_EXAMPLES in prompt

        # Deve conter os dados dinâmicos do git
        assert "M file.py" in prompt
        assert "diff --git a/file.py" in prompt
        assert "abc1234 refactor: init" in prompt

    def test_build_handles_empty_fields(self) -> None:
        context = ProcessedGitContext(
            status="",
            diff="",
            log="",
            warnings=[],
        )
        builder = PromptBuilder()
        prompt = builder.build(context)

        assert "(Sem commits anteriores)" in prompt
        assert "(Nenhum status)" in prompt
        assert "(Nenhum diff)" in prompt
