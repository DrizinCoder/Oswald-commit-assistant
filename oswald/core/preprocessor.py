"""Pré-processamento dos dados git antes de enviar para a LLM.

Duas responsabilidades separadas:
- RepoStateValidator: valida estado do repositório (extensível)
- DiffPreprocessor: filtra, trunca e normaliza os dados
"""

import fnmatch
import re

from oswald.core.exceptions import MergeConflictError, NothingToCommitError
from oswald.schemas.git import ProcessedGitContext, RawGitContext

DEFAULT_IGNORE_PATTERNS: list[str] = [
    "*.lock",
    "package-lock.json",
    "poetry.lock",
    "*.png",
    "*.jpg",
    "*.pdf",
]

_DIFF_FILE_HEADER_RE = re.compile(r"^diff --git a/(.+?) b/(.+?)$", re.MULTILINE)

# Limite de linhas por arquivo no diff antes de truncar
_MAX_DIFF_LINES_PER_FILE = 200
_TRUNCATED_KEEP_LINES = 100


class RepoStateValidator:
    """Valida estado do repositório antes de prosseguir.

    Extensível: novos validadores podem ser adicionados como
    métodos privados sem alterar a interface pública.
    """

    def validate(self, raw_context: RawGitContext) -> None:
        """Executa todas as validações de estado.

        Raises:
            NothingToCommitError: working tree limpa.
            MergeConflictError: conflitos de merge detectados.
        """
        self._check_nothing_to_commit(raw_context.status)
        self._check_merge_conflicts(raw_context.status)

    def _check_nothing_to_commit(self, status: str) -> None:
        if not status.strip():
            raise NothingToCommitError()

    def _check_merge_conflicts(self, status: str) -> None:
        """Detecta conflitos via marcador 'UU' no git status --porcelain."""
        conflicting: list[str] = []
        for line in status.strip().splitlines():
            if not line:
                continue
            xy = line[:2]
            # 'UU', 'AA', 'DD' indicam conflito no porcelain format
            if xy in ("UU", "AA", "DD", "AU", "UA", "DU", "UD"):
                filepath = line[3:].strip()
                conflicting.append(filepath)
        if conflicting:
            raise MergeConflictError(conflicting)


class DiffPreprocessor:
    """Filtra, trunca e normaliza dados git para envio à LLM."""

    def __init__(self, ignore_patterns: list[str] | None = None) -> None:
        self.ignore_patterns = ignore_patterns or DEFAULT_IGNORE_PATTERNS

    def process(self, raw_context: RawGitContext) -> ProcessedGitContext:
        """Pipeline completo: filtra → trunca → normaliza."""
        filtered_diff, filter_warnings = self._filter_diff(raw_context.diff)
        truncated_diff, truncate_warnings = self._truncate_diff(filtered_diff)
        normalized_log = self._normalize_log(raw_context.log)

        return ProcessedGitContext(
            status=raw_context.status,
            diff=truncated_diff,
            log=normalized_log,
            warnings=filter_warnings + truncate_warnings,
        )

    def _split_diff_sections(self, raw_diff: str) -> list[tuple[str, str]]:
        """Divide o diff em seções por arquivo.

        Returns:
            Lista de tuplas (filepath, conteúdo da seção).
        """
        if not raw_diff.strip():
            return []

        sections: list[tuple[str, str]] = []
        matches = list(_DIFF_FILE_HEADER_RE.finditer(raw_diff))

        for i, match in enumerate(matches):
            filepath = match.group(2)
            start = match.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(raw_diff)
            sections.append((filepath, raw_diff[start:end]))

        return sections

    def _should_ignore(self, filepath: str) -> bool:
        """Verifica se o arquivo casa com algum padrão de ignore."""
        filename = filepath.rsplit("/", maxsplit=1)[-1]
        return any(
            fnmatch.fnmatch(filename, pattern)
            for pattern in self.ignore_patterns
        )

    def _is_binary_heuristic(self, diff_section: str) -> bool:
        """Detecta binários pela mensagem do git diff."""
        return "Binary files" in diff_section and "differ" in diff_section

    def _filter_diff(self, raw_diff: str) -> tuple[str, list[str]]:
        """Remove seções de arquivos ignorados ou binários.

        Returns:
            Tupla (diff filtrado, lista de warnings).
        """
        sections = self._split_diff_sections(raw_diff)
        if not sections:
            return raw_diff, []

        kept: list[str] = []
        warnings: list[str] = []

        for filepath, section in sections:
            if self._should_ignore(filepath):
                warnings.append(f"Ignorado por padrão de filtro: {filepath}")
            elif self._is_binary_heuristic(section):
                warnings.append(f"Ignorado (arquivo binário): {filepath}")
            else:
                kept.append(section)

        return "".join(kept), warnings

    def _truncate_diff(self, filtered_diff: str) -> tuple[str, list[str]]:
        """Trunca seções com mais de 200 linhas para as primeiras 100.

        Returns:
            Tupla (diff truncado, lista de warnings).
        """
        sections = self._split_diff_sections(filtered_diff)
        if not sections:
            return filtered_diff, []

        result: list[str] = []
        warnings: list[str] = []

        for filepath, section in sections:
            lines = section.splitlines(keepends=True)
            if len(lines) > _MAX_DIFF_LINES_PER_FILE:
                omitted = len(lines) - _TRUNCATED_KEEP_LINES
                truncated = "".join(lines[:_TRUNCATED_KEEP_LINES])
                truncated += f"\n[... {omitted} linhas omitidas por brevidade]\n"
                result.append(truncated)
                warnings.append(f"Diff truncado ({len(lines)} linhas): {filepath}")
            else:
                result.append(section)

        return "".join(result), warnings

    def _normalize_log(self, raw_log: str) -> str:
        """Mantém apenas hash curto + mensagem, removendo informações extras."""
        if not raw_log.strip():
            return ""

        normalized_lines: list[str] = []
        for line in raw_log.strip().splitlines():
            stripped = line.strip()
            if stripped:
                normalized_lines.append(stripped)

        return "\n".join(normalized_lines)
