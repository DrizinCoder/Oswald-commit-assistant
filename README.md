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

## Instalação

```bash
pip install oswald-commit
export API_KEY=...
```

---

## Uso

```bash
# Fluxo padrão: analisa, mostra preview e pede confirmação
oswald - Not_Implemented

# Ver o que seria feito sem executar nada
oswald --dry-run - Not_Implemented

# Reanalisar e melhorar a mensagem do último commit
oswald --amend - Not_Implemented
```

---

## Exemplo de output

```
🔍 Analisando 7 arquivos modificados...

── Commit 1 ──────────────────────────────────────
  feat: adiciona validação de CPF no cadastro
  Arquivos: src/validators/cpf.py, tests/test_cpf.py
  Motivo: implementação + teste da mesma feature

── Commit 2 ──────────────────────────────────────
  refactor: extrai lógica de formatação para utils
  Arquivos: src/utils/format.py, src/models/user.py
  Motivo: mudanças de estrutura sem impacto funcional

── Commit 3 ──────────────────────────────────────
  chore: atualiza dependências do projeto
  Arquivos: pyproject.toml
  Motivo: arquivo de config isolado dos demais

Confirmar todos? [S/n/editar]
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

- [ ] Captura de diff + histórico git
- [ ] Integração com API do Google Gemini
- [ ] Preview interativo com rationale
- [ ] Execução segura com validação de arquivos
- [ ] Modo de edição no preview
- [ ] Suporte a `pre-commit` hook
- [ ] Histórico local para personalização por desenvolvedor

---

## Requisitos

- Python 3.11+
- Git 2.x
- Chave de API do Google Gemini (`API_KEY`)

---

<p align="center">feito com preguiça de escrever mensagem de commit</p>