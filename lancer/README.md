# Lancer

O Lancer é o agente de IA da MaxxiChat, montado sobre o [Hermes Agent](https://github.com/NousResearch/hermes-agent)
(licença MIT). Esta pasta guarda **tudo** o que é nosso. O resto do repositório é do upstream e não deve ser
editado aqui: é isso que mantém as atualizações sem conflito.

```
upstream (Hermes) ──merge──▶ este repositório ──brand.py build──▶ .build/lancer ──docker build──▶ imagem lancer
                             (código intocado)                    (cópia com a marca)
```

| Arquivo | Para quê |
|---|---|
| `brand.toml` | nome, empresa, comando, imagem, site de ajuda |
| `SOUL.md` | a alma: quem o agente é, como fala, o que não faz |
| `sessions.py`, `docker/` | navegador: bloqueio antigo limpo ao subir, navegador travado trocado, uma aba por conversa. O container precisa de `LANCER_EXCLUSIVE_DATA=1` e de um volume só dele |
| `chat.py`, `modules/` | dentro da conversa: cartão para conectar Gmail, Agenda, Drive e Notion, e janela segura para senha e código |
| `souls/` | as almas já publicadas, só para comparação (editar aqui não muda nada); ao mudar a `SOUL.md`, guarde aqui a anterior para quem já tem o Lancer receber a nova |
| `assets/mark-black.svg`, `mark-white.svg` | símbolo para fundo claro e escuro; gera todos os ícones |
| `assets/fonts/`, `icons.toml` | letra Archivo (licença OFL) e a troca dos ícones pixelados por Tabler |
| `assets/art/` | ilustrações em verde, geradas por `art.py` (só rode de novo para mudar o desenho) |
| `look.py` | aplica cores, letra, ícones e ilustrações |
| `locales/`, `language.py` | português do Brasil: textos, idioma padrão e telas que o upstream só tem em inglês |
| `assets/logo.txt` | nome em letras de terminal |
| `managed-config.yaml` | configuração travada na imagem |
| `brand.py` / `english.mjs` / `sync.sh` | montagem, conferência e atualização |

O símbolo precisa ter um único `<path>` com comandos absolutos `M L C z` e `viewBox="0 0 5487.0615 5487.0615"`,
exigência do gerador de ícones do upstream.

## Montar

```bash
pip install -r lancer/requirements.txt
python3 lancer/brand.py build      # cria .build/lancer
python3 lancer/brand.py audit      # o que ainda cita a origem
docker build --build-arg HERMES_BOT_DESKTOP=1 -t lancer .build/lancer
```

`HERMES_BOT_DESKTOP=1` leva a tela do agente (cerca de 1 GB a mais).

Sempre construa a imagem a partir de `.build/lancer`. O `Dockerfile` da raiz gera o Hermes original.

## Atualizar

```bash
lancer/sync.sh                     # ou lancer/sync.sh <tag-de-release>
```

Se o upstream mover algo que trocamos, o build para com `âncora mudou no upstream`: corrija o ponto em `brand.py`.

## Idioma

O app abre em português do Brasil; os outros idiomas continuam no seletor. Os textos ficam em `locales/pt-br*.yaml`, uma
linha por texto, e `pt-br.app.toml` troca os que o upstream escreve direto no código. Depois de sincronizar:

```bash
(cd .build/lancer && pnpm install --frozen-lockfile --ignore-scripts)   # o app web só é conferido com isto
python3 lancer/brand.py language                                        # o que falta traduzir
```

O que faltar aparece em inglês; nada quebra.

## Login, código e captcha

O Lancer resolve e contorna CAPTCHA somente se autorizado. Se não autorizado ele para com a página aberta e chama a pessoa, que abre a tela do agente
(Agentes → Abrir tela), assume o controle, resolve e devolve. O navegador é o mesmo, então o acesso continua valendo.
Precisa da imagem com `HERMES_BOT_DESKTOP=1` e de uns 4 GB de memória; o resto está em `managed-config.yaml`.

Código por SMS, e-mail ou aplicativo: o Lancer avisa para onde o site mandou e abre uma janela segura sobre a conversa. O
que a pessoa digita vai direto para a página; não fica no chat nem chega ao modelo. Senha segue o mesmo caminho e fica
guardada no cofre criptografado.

## Conectar Gmail, Agenda e Drive pelo chat

"Como conecto meu Gmail?" abre um cartão com o botão **Conectar**. O login do Google só funciona com um cadastro nosso:
um cliente OAuth do tipo **Aplicativo da Web**, com o endereço de retorno `https://<endereço>/api/mcp/oauth/callback/google`.
Os dois valores entram no container como `LANCER_GOOGLE_CLIENT_ID` e `LANCER_GOOGLE_CLIENT_SECRET`. Sem eles, o Lancer diz
que ainda não está ligado e oferece o navegador visível. O Notion não precisa de cadastro.

## Regras

- **Não edite fora de `lancer/`.** `python3 lancer/brand.py purity <ref-do-upstream>` aponta desvios. Função nova
  entra como plugin, skill ou configuração.
- **A `LICENSE` acompanha o produto.** A MIT permite vender com outra marca, mas exige manter o aviso de copyright em
  toda cópia entregue.
- **Não trocamos o nome da Nous em cobrança, consentimento ou autoria.** Diria ao cliente que a MaxxiChat cobra ou coleta
  algo que não é dela. A função é escondida em `apply_hidden`.
- **O agente não mente sobre a origem.** Ele se apresenta como Lancer e não puxa o assunto; se perguntarem, diz que usa
  tecnologia de terceiros e de código aberto.
- **OAuth do Google precisa ser nosso.** A `LICENSE` proíbe reaproveitar o cliente registrado da Nous.

## Fora do escopo por enquanto

- Painel antigo (`dashboard`, porta 9119): ainda cita Nous Portal e comandos `hermes`. O upstream o aposentou em favor
  do webapp (porta 9120); use-o só internamente.
- Lancer Market: lista e autoria vêm do catálogo do upstream.
- App instalável (Electron) e instaladores: ícones trocados, identidade do pacote não.
- Nomes e descrições de plugins e habilidades vêm do catálogo do upstream, em inglês.
