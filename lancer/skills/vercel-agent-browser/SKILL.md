---
name: vercel-agent-browser
description: "Invisible browser (agent-browser CLI) via terminal, for when the person chose it or for public pages with no login."
version: 1.0.0
author: Lancer
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [Browser, Navigation, Automation, Testing]
---

# Navegação com agent-browser

Este é o navegador **invisível**: ninguém vê a tela nem consegue assumir. Use quando a pessoa escolher o invisível. Se ela ainda não escolheu, pergunte antes; o visível é o `browser_exec`.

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

Quando um site pedir login, código de verificação, CAPTCHA ou pagamento, **pare**, informe a pessoa exatamente o que é necessário e ofereça abrir a página no navegador visível (`browser_exec`), onde ela pode assumir a tela. Não tente resolver, adivinhar nem contornar essas etapas.
