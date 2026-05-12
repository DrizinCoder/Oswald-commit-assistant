"""Utilitário para abrir o editor de texto do sistema."""

import os
import subprocess
import tempfile


def edit_message(initial_message: str) -> str:
    """Abre o editor padrão do sistema para editar a mensagem do commit.
    
    Tenta usar as variáveis de ambiente VISUAL ou EDITOR. 
    Se nenhuma estiver setada, tenta 'vim' ou 'nano'.
    """
    editor = os.environ.get("VISUAL") or os.environ.get("EDITOR") or "nano"
    
    with tempfile.NamedTemporaryFile(suffix=".tmp", mode="w+", delete=False) as tf:
        tf.write(initial_message)
        temp_path = tf.name

    try:
        # Abre o editor e espera o usuário terminar
        subprocess.run([editor, temp_path], check=True)
        
        with open(temp_path, "r") as tf:
            new_message = tf.read().strip()
            
        return new_message if new_message else initial_message
    except (subprocess.CalledProcessError, FileNotFoundError):
        # Se falhar em abrir o editor, retorna a mensagem original
        return initial_message
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
