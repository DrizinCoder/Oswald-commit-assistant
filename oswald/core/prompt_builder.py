# ruff: noqa: E501
"""Módulo de construção do prompt para a LLM."""

from oswald.schemas.git import ProcessedGitContext

SYSTEM_INSTRUCTION = """\
Você é um especialista em git e boas práticas de versionamento.
Antes de agrupar os arquivos, raciocine passo a passo:
1. Identifique o propósito de cada arquivo modificado
2. Agrupe arquivos que resolvem o mesmo problema ou pertencem à mesma feature
3. Separe sempre: testes de implementação NÃO devem ir em commits diferentes da feature que testam
4. Arquivos de configuração isolados merecem commit próprio somente se a mudança for independente
5. Prefira commits menores e coesos a commits grandes e genéricos
Só então monte o JSON de saída.
"""

FEW_SHOT_EXAMPLES = """\
EXEMPLOS DE AGRUPAMENTO (Não use esses dados, apenas entenda a lógica):

[Exemplo 1: Feature nova com teste junto]
Diff: Modificações em `src/validators/cpf.py` e `tests/test_cpf.py`
Commit: {"message": "feat: adiciona validação de CPF no cadastro", "files": ["src/validators/cpf.py", "tests/test_cpf.py"], "rationale": "Implementação e teste da mesma feature"}

[Exemplo 2: Refactor isolado]
Diff: Modificações apenas estruturais em `src/utils/format.py` e `src/models/user.py`
Commit: {"message": "refactor: extrai lógica de formatação para utils", "files": ["src/utils/format.py", "src/models/user.py"], "rationale": "Mudanças de estrutura sem impacto funcional direto"}

[Exemplo 3: Configuração isolada]
Diff: Atualização de dependência no `pyproject.toml` e modificação num bugfix isolado no `src/main.py`
Commit 1: {"message": "chore: atualiza dependências do projeto", "files": ["pyproject.toml"], "rationale": "Arquivo de configuração isolado dos demais"}
Commit 2: {"message": "fix: corrige erro no carregamento inicial", "files": ["src/main.py"], "rationale": "Bugfix de implementação independente da configuração"}
"""

PROMPT_TEMPLATE = """\
{system_instruction}

{few_shot_examples}

=================================
CONTEXTO DO REPOSITÓRIO ATUAL:

Histórico recente de commits (para aprender o estilo do projeto):
{git_log}

Arquivos modificados:
{git_status}

Diff completo:
{git_diff}
"""


class PromptBuilder:
    """Constrói o prompt final para envio à LLM."""

    def build(self, context: ProcessedGitContext) -> str:
        """Monta o prompt completo combinando regras, exemplos e contexto dinâmico."""
        return PROMPT_TEMPLATE.format(
            system_instruction=SYSTEM_INSTRUCTION,
            few_shot_examples=FEW_SHOT_EXAMPLES,
            git_log=context.log if context.log else "(Sem commits anteriores)",
            git_status=context.status if context.status else "(Nenhum status)",
            git_diff=context.diff if context.diff else "(Nenhum diff)",
        )
