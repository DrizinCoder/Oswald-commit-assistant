"""Gerencia a persistência de planos de commit para recuperação de falhas."""

import json
from pathlib import Path

from oswald.schemas.commit import CommitPlan


def save_recovery_plan(plan: CommitPlan, repo_path: Path) -> Path:
    """Salva o plano de commits em um diretório oculto no repositório."""
    oswald_dir = repo_path / ".oswald"
    oswald_dir.mkdir(exist_ok=True)
    
    recovery_file = oswald_dir / "recovery_plan.json"
    
    with open(recovery_file, "w") as f:
        f.write(plan.model_dump_json(indent=2))
        
    return recovery_file


def clean_recovery_plan(repo_path: Path) -> None:
    """Remove o arquivo de recuperação após uma execução bem-sucedida."""
    recovery_file = repo_path / ".oswald" / "recovery_plan.json"
    if recovery_file.exists():
        recovery_file.unlink()
