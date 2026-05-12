"""Schemas Pydantic para o output da LLM.

Fonte da verdade para a estrutura de dados retornada pela API do Google GenAI.
A API recebe CommitPlan.model_json_schema() como response_schema.
"""

from pydantic import BaseModel, Field


class CommitSuggestion(BaseModel):
    """Uma sugestão individual de commit com arquivos agrupados."""

    message: str = Field(description="Mensagem do commit no formato configurado")
    files: list[str] = Field(description="Lista de arquivos a incluir neste commit")
    rationale: str = Field(description="Justificativa do agrupamento em 1-2 frases")


class CommitPlan(BaseModel):
    """Plano completo de commits sugeridos pela LLM."""

    commits: list[CommitSuggestion]
    warnings: list[str] = Field(
        default=[],
        description="Avisos sobre arquivos ambíguos ou ignorados",
    )
