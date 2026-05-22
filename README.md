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

## Como contribuir

Contribuições são bem-vindas! O Oswald segue o fluxo padrão de projetos open source no GitHub.

### Fluxo de contribuição

**1. Fork e clone**

Faça um fork do repositório pelo GitHub e clone o seu fork localmente:

```bash
git clone https://github.com/SEU_USUARIO/oswald.git
cd oswald
```

**2. Crie uma branch**

Nunca trabalhe direto na `main`. Crie uma branch descritiva a partir dela:

```bash
git checkout -b feat/suporte-pre-commit
# ou
git checkout -b fix/encoding-windows
```

**3. Configure o ambiente**

```bash
uv sync
export GOOGLE_API_KEY="sua_chave_aqui"
```

**4. Faça suas alterações**

Desenvolva, teste e use o próprio Oswald para commitar — afinal, é pra isso que ele serve. 😄

**5. Abra um Pull Request**

Envie sua branch para o seu fork e abra um PR para a branch `main` deste repositório:

```bash
git push origin feat/suporte-pre-commit
```

No PR, descreva o que foi feito, por que, e como testar. Se o PR resolve uma issue, referencie com `Closes #42`.

---

### Diretrizes

- **Issues primeiro** — para mudanças grandes ou novas features, abra uma issue antes de codificar para alinhar a direção com os mantenedores.
- **Commits semânticos** — use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `refactor:`...). O Oswald vai te ajudar com isso.
- **Testes** — se adicionou comportamento novo, adicione testes em `tests/`.
- **Código em inglês, mensagens em português** — mantenha o padrão do projeto.

---

### Reportando bugs

Abra uma [issue](https://github.com/SEU_USUARIO/oswald/issues) com:

- O comando que você rodou
- O output completo (com `--no-rich` se possível)
- Versão do Python e do Git]
  
<p align="center">feito com preguiça de escrever mensagem de commit</p>
