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
| `assets/mark-black.svg`, `mark-white.svg` | símbolo para fundo claro e escuro (**provisório**); gera todos os ícones |
| `assets/logo.txt` | nome em letras de terminal |
| `managed-config.yaml` | configuração travada na imagem |
| `brand.py` / `sync.sh` | montagem, conferência e atualização |

O símbolo precisa ter um único `<path>` com comandos absolutos `M L C z` e `viewBox="0 0 5487.0615 5487.0615"`,
exigência do gerador de ícones do upstream.

## Montar

```bash
pip install -r lancer/requirements.txt
python3 lancer/brand.py build      # cria .build/lancer
python3 lancer/brand.py audit      # o que ainda cita a origem
docker build -t lancer .build/lancer
```

Sempre construa a imagem a partir de `.build/lancer`. O `Dockerfile` da raiz gera o Hermes original.

## Atualizar

```bash
lancer/sync.sh                     # ou lancer/sync.sh <tag-de-release>
```

Se o upstream mover algo que trocamos, o build para com `âncora mudou no upstream`: corrija o ponto em `brand.py`.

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
- O webapp não tem tradução para português no upstream.
