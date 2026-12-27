---
name: vercel-agent-browser
description: "Use agent-browser CLI (Vercel Labs) via terminal for web navigation, reading pages, clicking, filling forms, and extracting data instead of browser_exec."
version: 1.0.0
author: Lancer
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [Browser, Navigation, Automation, Testing]
---

# Navegação com agent-browser

Use o CLI `agent-browser` (Vercel Labs) pelo terminal para toda tarefa de navegação web em vez de `browser_exec`.

O wrapper `/opt/hermes/bin/agent-browser` já aponta `AGENT_BROWSER_EXECUTABLE_PATH` para o Chromium instalado na imagem e roda em modo **headless** por padrão. **Não** execute `agent-browser install` (não é necessário baixar outro navegador).

## Fluxo principal

1. **Abrir a página:**
   ```bash
   agent-browser open https://example.com
   ```
2. **Tirar snapshot dos elementos interativos (com refs `@e1`, `@e2`...):**
   ```bash
   agent-browser snapshot -i
   ```
3. **Agir sobre os refs retornados pelo snapshot mais recente:**
   ```bash
   agent-browser click @e1
   agent-browser fill @e2 "texto"
   agent-browser select @e3 "opcao"
   agent-browser press Enter
   ```
4. **Conferir o resultado (e tirar novo snapshot se a página mudou):**
   ```bash
   agent-browser get url
   agent-browser get title
   agent-browser snapshot -i
   ```
5. **Encerrar a sessão ao terminar (libera o processo do Chromium):**
   ```bash
   agent-browser close
   ```

## Boas práticas

- Para tarefas paralelas ou isoladas, use `--session <nome>` em todos os comandos da mesma tarefa (incluindo `close`).
- Rode `snapshot -i` em um passo separado antes de clicar/preencher refs — os refs mudam quando a página recarrega ou altera o DOM.
- Só encadeie comandos com `&&` quando um passo não depender da saída do anterior (ex.: `agent-browser open <url> && agent-browser wait --load networkidle`).
- Se precisar da referência completa da versão instalada do CLI, execute:
  ```bash
  agent-browser skills get core
  ```
- Para inspecionar texto ou capturar screenshot:
  ```bash
  agent-browser get text @e1
  agent-browser screenshot "$TMPDIR/pagina.png"
  ```

## Login, código e CAPTCHA

Quando um site pedir login, código de verificação, CAPTCHA ou pagamento, **pare** e informe a pessoa exatamente o que é necessário. Não tente resolver, adivinhar nem contornar essas etapas.
