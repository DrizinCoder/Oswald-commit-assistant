"""Testes do pré-processador com fixtures de strings (sem I/O)."""

from pathlib import Path

import pytest

from oswald.core.exceptions import MergeConflictError, NothingToCommitError
from oswald.core.preprocessor import DiffPreprocessor, RepoStateValidator
from oswald.schemas.git import RawGitContext

# --- Fixtures de diff ---

DIFF_PYTHON_FILE = """diff --git a/app/main.py b/app/main.py
index 1234567..abcdefg 100644
--- a/app/main.py
+++ b/app/main.py
@@ -1,3 +1,5 @@
+import os
+
 def main():
-    pass
+    print("hello")
"""

DIFF_LOCK_FILE = """diff --git a/poetry.lock b/poetry.lock
index aaa..bbb 100644
--- a/poetry.lock
+++ b/poetry.lock
@@ -1,2 +1,3 @@
 [metadata]
+lock-version = "2.0"
"""

DIFF_IMAGE_FILE = """diff --git a/assets/logo.png b/assets/logo.png
Binary files a/assets/logo.png and b/assets/logo.png differ
"""

DIFF_BINARY_UNKNOWN = """diff --git a/data/model.bin b/data/model.bin
Binary files a/data/model.bin and b/data/model.bin differ
"""

DIFF_PDF_FILE = """diff --git a/docs/manual.pdf b/docs/manual.pdf
Binary files /dev/null and b/docs/manual.pdf differ
"""

DIFF_GENERIC_LOCK = """diff --git a/Gemfile.lock b/Gemfile.lock
index aaa..bbb 100644
--- a/Gemfile.lock
+++ b/Gemfile.lock
@@ -1,2 +1,3 @@
 GEM
+  specs:
"""

DIFF_COMBINED = DIFF_PYTHON_FILE + DIFF_LOCK_FILE + DIFF_IMAGE_FILE + DIFF_PDF_FILE

STATUS_MODIFIED = " M app/main.py\n"
STATUS_EMPTY = ""
STATUS_CONFLICT = "UU src/conflito.py\nUU src/outro.py\n"
STATUS_CONFLICT_AA = "AA src/both_added.py\n"

LOG_SAMPLE = """\
a1b2c3d feat: adiciona login
d4e5f6g fix: corrige validação de email
h7i8j9k refactor: extrai helper de formatação
"""


def _make_raw_context(
    status: str = STATUS_MODIFIED,
    diff: str = DIFF_COMBINED,
    log: str = LOG_SAMPLE,
) -> RawGitContext:
    return RawGitContext(
        status=status,
        diff=diff,
        log=log,
        repo_path=Path("/tmp/fake-repo"),
    )


# ========== RepoStateValidator ==========


class TestRepoStateValidator:
    def setup_method(self) -> None:
        self.validator = RepoStateValidator()

    def test_nothing_to_commit_raises(self) -> None:
        ctx = _make_raw_context(status=STATUS_EMPTY)
        with pytest.raises(NothingToCommitError, match="Nada para commitar"):
            self.validator.validate(ctx)

    def test_merge_conflict_raises(self) -> None:
        ctx = _make_raw_context(status=STATUS_CONFLICT)
        with pytest.raises(MergeConflictError, match=r"conflito\.py") as exc_info:
            self.validator.validate(ctx)
        assert "outro.py" in str(exc_info.value)
        assert len(exc_info.value.conflicting_files) == 2

    def test_merge_conflict_aa_raises(self) -> None:
        ctx = _make_raw_context(status=STATUS_CONFLICT_AA)
        with pytest.raises(MergeConflictError, match=r"both_added\.py"):
            self.validator.validate(ctx)

    def test_clean_state_passes(self) -> None:
        ctx = _make_raw_context(status=STATUS_MODIFIED)
        self.validator.validate(ctx)  # não deve levantar exceção


# ========== DiffPreprocessor — Filtragem ==========


class TestDiffFilter:
    def setup_method(self) -> None:
        self.preprocessor = DiffPreprocessor()

    def test_removes_lock_files(self) -> None:
        ctx = _make_raw_context(diff=DIFF_PYTHON_FILE + DIFF_LOCK_FILE)
        result = self.preprocessor.process(ctx)

        assert "poetry.lock" not in result.diff
        assert "app/main.py" in result.diff
        assert any("poetry.lock" in w for w in result.warnings)

    def test_removes_generic_lock_files(self) -> None:
        ctx = _make_raw_context(diff=DIFF_PYTHON_FILE + DIFF_GENERIC_LOCK)
        result = self.preprocessor.process(ctx)

        assert "Gemfile.lock" not in result.diff

    def test_removes_binary_files(self) -> None:
        """Binários não cobertos por padrão de filtro são detectados por heurística."""
        ctx = _make_raw_context(diff=DIFF_PYTHON_FILE + DIFF_BINARY_UNKNOWN)
        result = self.preprocessor.process(ctx)

        assert "model.bin" not in result.diff
        assert any("binário" in w for w in result.warnings)

    def test_removes_image_files(self) -> None:
        """Imagens são removidas tanto pelo padrão *.png quanto pela heurística binária."""
        ctx = _make_raw_context(diff=DIFF_IMAGE_FILE)
        result = self.preprocessor.process(ctx)

        assert result.diff.strip() == ""
        assert len(result.warnings) > 0

    def test_removes_pdf_files(self) -> None:
        ctx = _make_raw_context(diff=DIFF_PYTHON_FILE + DIFF_PDF_FILE)
        result = self.preprocessor.process(ctx)

        assert "manual.pdf" not in result.diff

    def test_preserves_valid_files(self) -> None:
        ctx = _make_raw_context(diff=DIFF_PYTHON_FILE)
        result = self.preprocessor.process(ctx)

        assert "app/main.py" in result.diff
        assert 'print("hello")' in result.diff
        assert len(result.warnings) == 0

    def test_custom_ignore_patterns(self) -> None:
        preprocessor = DiffPreprocessor(ignore_patterns=["*.py"])
        ctx = _make_raw_context(diff=DIFF_PYTHON_FILE)
        result = preprocessor.process(ctx)

        assert "main.py" not in result.diff
        assert any("main.py" in w for w in result.warnings)


# ========== DiffPreprocessor — Truncamento ==========


class TestDiffTruncate:
    def setup_method(self) -> None:
        self.preprocessor = DiffPreprocessor()

    def test_truncates_large_diff(self) -> None:
        # Cria um diff com 250 linhas para um arquivo
        header = "diff --git a/big.py b/big.py\nindex aaa..bbb 100644\n--- a/big.py\n+++ b/big.py\n"
        lines = "".join(f"+line {i}\n" for i in range(250))
        large_diff = header + lines

        ctx = _make_raw_context(diff=large_diff)
        result = self.preprocessor.process(ctx)

        assert "linhas omitidas por brevidade" in result.diff
        assert any("truncado" in w.lower() for w in result.warnings)

    def test_preserves_small_diff(self) -> None:
        ctx = _make_raw_context(diff=DIFF_PYTHON_FILE)
        result = self.preprocessor.process(ctx)

        assert "linhas omitidas" not in result.diff


# ========== DiffPreprocessor — Normalização do Log ==========


class TestNormalizeLog:
    def setup_method(self) -> None:
        self.preprocessor = DiffPreprocessor()

    def test_keeps_hash_and_message(self) -> None:
        ctx = _make_raw_context(log=LOG_SAMPLE)
        result = self.preprocessor.process(ctx)

        assert "a1b2c3d feat: adiciona login" in result.log
        assert "d4e5f6g fix: corrige validação de email" in result.log
        assert "h7i8j9k refactor: extrai helper de formatação" in result.log

    def test_empty_log(self) -> None:
        ctx = _make_raw_context(log="")
        result = self.preprocessor.process(ctx)

        assert result.log == ""


# ========== Pipeline Completo ==========


class TestProcessFullPipeline:
    def test_full_pipeline(self) -> None:
        preprocessor = DiffPreprocessor()
        ctx = _make_raw_context(
            status=STATUS_MODIFIED,
            diff=DIFF_COMBINED,
            log=LOG_SAMPLE,
        )
        result = preprocessor.process(ctx)

        # Arquivo Python mantido
        assert "app/main.py" in result.diff
        # Lock, imagem e PDF removidos
        assert "poetry.lock" not in result.diff
        assert "logo.png" not in result.diff
        assert "manual.pdf" not in result.diff
        # Warnings gerados
        assert len(result.warnings) >= 3
        # Log normalizado
        assert "a1b2c3d" in result.log
        # Status preservado
        assert result.status == STATUS_MODIFIED
