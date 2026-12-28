---
name: vercel-agent-browser
description: "Browse the web with the agent-browser CLI, visibly on the agent's screen (default) or invisibly with --invisible."
version: 1.0.0
author: Lancer
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [Browser, Navigation, Automation, Testing]
---

# Navegação com agent-browser

Use o CLI `agent-browser` pelo terminal. Ele tem dois modos:

- **Visível (padrão):** navega na tela do agente. A pessoa acompanha ao vivo, pode assumir o controle, e os logins ficam salvos. A tela liga sozinha.
- **Invisível:** acrescente `--invisible` em **todos** os comandos da tarefa. Roda por trás, sem tela e sem os logins salvos.

Use sempre o visível, sem perguntar; o invisível só se a pessoa pedir. **Não** execute `agent-browser install`, nem use `--cdp`, `--headed` ou `--executable-path`: o comando já cuida do navegador. Cada conversa tem a própria aba.

Se a resposta for `human_has_control`, a pessoa está usando a tela: pare e espere ela devolver o controle.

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
5. **Encerrar ao terminar (fecha só a sua aba). Não encerre se a pessoa ainda precisa da página:**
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

## Senha e código: sempre pela janela segura

Com a página aberta no modo visível, use a ferramenta `browser_vault` (ela age na aba desta conversa):

- `list` e `fill`: login já salvo. `save_login`: a pessoa digita usuário e senha uma vez, numa janela protegida.
- `enter_code`: código de SMS, e-mail ou aplicativo. A pessoa digita na janela, e ele vai direto para a página.

Não peça senha nem código na conversa. Se vier `no_code_field` e o campo existir, marque-o e chame `enter_code` de novo:

```bash
agent-browser click @e5 && agent-browser eval "document.activeElement.autocomplete='one-time-code'"
```

Depois tire um novo `snapshot -i` e confirme.

## Login, código e CAPTCHA

Quando um site pedir login, código de verificação, CAPTCHA ou pagamento, informe a pessoa exatamente o que é necessário, pergunte se a pessoa quer resolver tomando o controle do navegador ou quer que você prossiga. Se esta autorizar agora, prossiga; se a autorização for permanente, não pergunte mais quando precisar fazer aquela mesma tarefa. 

No modo visível ela abre a tela, assume o controle, resolve e devolve. No invisível, ofereça abrir a página no visível. Só resolva se for autorizado, não tente adivinhar nem contornar essas etapas sem autorização.
