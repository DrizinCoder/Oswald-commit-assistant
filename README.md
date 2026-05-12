# 🐦‍⬛ Oswald — Smart Commit Assistant

> Você coda. O Oswald commita.

Oswald é uma CLI em Python que analisa suas mudanças no git e usa IA para propor commits semânticos, agrupados e com mensagens descritivas — tudo que você precisa fazer é revisar e confirmar.

---

## Como funciona

```
git diff sujo  →  LLM analisa  →  commits agrupados  →  você confirma  →  git executa
```

1. Você roda `oswald` na raiz do projeto
2. Ele captura o `git diff` e o histórico recente de commits
3. Manda tudo pra API do Google Gemini, que agrupa os arquivos por contexto e sugere mensagens
4. Você vê o preview com a justificativa de cada commit
5. Confirma, edita ou descarta — depois o Oswald executa os `git add` + `git commit` por você

---

## Instalação e Configuração

```bash
# Com uv (recomendado)
uv sync

# Configure sua chave de API do Google Gemini
export GOOGLE_API_KEY="sua_chave_aqui"
```

---

## Uso

O Oswald é inteligente e entende o contexto do seu repositório. Ele analisa seu `git status`, `git diff` e os últimos 10 commits para aprender o estilo do projeto.

```bash
# Fluxo padrão: analisa, mostra preview interativo e executa
oswald

# Apenas ver as sugestões no terminal sem aplicar nada
oswald --dry-run

# Desativar interface visual colorida (Rich)
oswald --no-rich
```

---

```text
🚀 Oswald encontrou as seguintes sugestões de commit:

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Commit #1                                                                      ┃
┠──────────┬─────────────────────────────────────────────────────────────────────┨
┃ Mensagem │ feat: adiciona integração com Google GenAI                          ┃
┃ Arquivos │ oswald/adapters/llm.py, tests/unit/test_llm_adapter.py              ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
  Rationale: Implementação do adapter LLM com suporte a retries e testes unitários.

Deseja aplicar este commit? (yes / no / edit / abort) [y]:
```

---

## Configuração por projeto

Crie um `.smartcommit.toml` na raiz do repo para customizar o comportamento: (Not_Implemented)

```toml
[commits]
style = "conventional"   # conventional | free
language = "pt-br"       # idioma das mensagens
max_per_run = 10         # limite de commits por execução

[ignore]
files = ["package-lock.json", "*.lock", "*.png"]
```

---

## Roadmap

- [x] Captura de diff + histórico git
- [x] Integração com API do Google Gemini
- [x] Preview interativo com rationale (Rich TUI)
- [x] Execução segura com validação de arquivos
- [x] Modo de edição via editor de sistema
- [x] Log de recovery automático
- [ ] Suporte a `pre-commit` hook
- [ ] Configuração via `.smartcommit.toml` ou `.oswald.toml`
- [ ] Suporte a `--amend` e commits parciais (`git add -p` style)
- [ ] Histórico local para personalização por desenvolvedor

---

## Requisitos

- Python 3.11+
- Git 2.x
- Chave de API do Google Gemini (`API_KEY`)

---

<p align="center">feito com preguiça de escrever mensagem de commit</p>