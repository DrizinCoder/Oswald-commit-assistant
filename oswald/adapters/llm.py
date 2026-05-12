"""Adapter para comunicação com a API do Google GenAI."""

import logging
import time
from typing import ClassVar

from google import genai
from google.genai import types

from oswald.core.exceptions import LLMError, LLMValidationError
from oswald.schemas.commit import CommitPlan

logger = logging.getLogger(__name__)


class GenAIAdapter:
    """Gerencia chamadas à LLM com schema validation e retries."""

    PRIMARY_MODEL = "gemma-3-27b-it"
    FALLBACK_MODEL = "gemini-2.5-flash"

    # Tentativa 1: sem delay, Tentativa 2: 1s, Tentativa 3: 2s, Tentativa 4: 4s (fallback)
    ATTEMPTS: ClassVar[list[tuple[str, int]]] = [
        (PRIMARY_MODEL, 0),
        (PRIMARY_MODEL, 1),
        (PRIMARY_MODEL, 2),
        (FALLBACK_MODEL, 4),
    ]

    def __init__(self, api_key: str | None = None) -> None:
        """Inicializa o adapter.

        Se api_key for None, a lib usa GOOGLE_API_KEY do ambiente automaticamente.
        """
        self.client = genai.Client(api_key=api_key)

    def generate_commits(self, prompt: str, valid_files: set[str]) -> CommitPlan:
        """Envia o prompt para a LLM, garantindo o schema CommitPlan.

        Executa retries caso a LLM retorne JSON inválido ou cite arquivos
        que não estão em valid_files. Faz fallback para outro modelo na última tentativa.
        """
        last_error: Exception | None = None

        for attempt_idx, (model_name, delay) in enumerate(self.ATTEMPTS):
            if delay > 0:
                time.sleep(delay)

            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=CommitPlan,
                        temperature=0.1,
                    ),
                )

                # A lib Google GenAI faz o parse para pydantic automaticamente
                # se response_schema for um modelo Pydantic. Fallback se a API não realizar o parse.
                plan = response.parsed or CommitPlan.model_validate_json(response.text or "")

                # Garante type hint (às vezes parsed vem tipado genérico)
                if not isinstance(plan, CommitPlan):
                    plan = CommitPlan.model_validate(plan)

                self._validate_files(plan, valid_files)
                return plan

            except LLMValidationError as e:
                last_error = e
                logger.warning(f"Tentativa {attempt_idx + 1} falhou na validação de arquivos: {e}")
            except Exception as e:
                last_error = e
                logger.warning(f"Tentativa {attempt_idx + 1} falhou com erro na API ou JSON: {e}")

        raise LLMError(f"Falha após todas as tentativas. Último erro: {last_error}") from last_error

    def _validate_files(self, plan: CommitPlan, valid_files: set[str]) -> None:
        """Valida se todos os arquivos propostos existem no set valid_files."""
        if not plan.commits:
            raise LLMValidationError("A LLM retornou um plano de commits vazio.")

        for suggestion in plan.commits:
            for filepath in suggestion.files:
                if filepath not in valid_files:
                    raise LLMValidationError(
                        f"Arquivo alucinado pela LLM: '{filepath}' não está modificado no diff."
                    )
