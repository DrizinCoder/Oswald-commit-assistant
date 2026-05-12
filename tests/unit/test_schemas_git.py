"""Testes para os schemas de git."""

from oswald.schemas.git import ProcessedGitContext


class TestProcessedGitContext:
    def test_modified_files_set_extracts_correctly(self) -> None:
        context = ProcessedGitContext(
            status=' M src/main.py\nA  tests/test_main.py\n M "file with spaces.py"\n',
            diff="",
            log="",
            warnings=[],
        )

        files = context.modified_files_set

        assert files == {"src/main.py", "tests/test_main.py", "file with spaces.py"}

    def test_modified_files_set_empty(self) -> None:
        context = ProcessedGitContext(
            status="",
            diff="",
            log="",
            warnings=[],
        )

        assert context.modified_files_set == set()
