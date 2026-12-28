"""Português do Brasil no Lancer: catálogos, idioma padrão e telas que o upstream só tem em inglês.

`apply_language` age só na cópia montada por brand.py. `missing` lista o que o upstream criou e ainda
não foi traduzido em lancer/locales.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from look import DESKTOP, edit, replace

HERE = Path(__file__).resolve().parent
LOCALES = HERE / "locales"
CODE, ENDONYM = "pt-br", "Português (Brasil)"
# O do app web vem em dois arquivos por causa do limite de tamanho do repositório.
SURFACES = {"": ("",), ".tui": (".tui",), ".desktop": (".desktop", ".redesign"), ".extra": (".extra",)}
MODULES = ("hermes-bots", "kanban")  # plugins do app com catálogo próprio
PLACEHOLDER = re.compile(r"\{\w+\}")

LOGIN = (
    ('<html lang="en">', '<html lang="pt-BR">'),
    ("<title>Sign in — Lancer</title>", "<title>Entrar — Lancer</title>"),
    ("<h1>Sign in</h1>", "<h1>Entrar</h1>"),
    ("Choose a sign-in method to continue to the Lancer dashboard.", "Acesse com o usuário e a senha que você recebeu."),
    ("Public bind &middot; Auth required", "Acesso protegido"),
    ('<div class="form-title">Sign in with {plabel}</div>', '<div class="form-title" hidden>{plabel}</div>'),
    ('<span class="field-label">Username</span>', '<span class="field-label">Usuário</span>'),
    ('<span class="field-label">Password</span>', '<span class="field-label">Senha</span>'),
    ('type="submit">Sign in</button>', 'type="submit">Entrar</button>'),
    ("f'Sign in with {html.escape(p.display_name)}</a>'", "f'Entrar com {html.escape(p.display_name)}</a>'"),
    ("Too many attempts. Please wait and try again.", "Muitas tentativas. Espere um pouco e tente de novo."),
    ("Invalid username or password.", "Usuário ou senha incorretos."),
    ("Sign-in failed. Please try again.", "Não foi possível entrar. Tente de novo."),
    ("Network error. Please try again.", "Sem conexão. Tente de novo."),
    ("Sign-in unavailable", "Acesso indisponível"),
    ("This dashboard is bound to a non-loopback host but no authentication\\n", "Este endereço está aberto na rede, mas nenhuma forma de acesso\\n"),
    ("providers are available.", "foi configurada."),
    ("Return to the app", "Volte para o aplicativo"),
    ("You can return to the app", "Pode voltar para o aplicativo"),
    ("This browser step is already done.", "Esta etapa no navegador já terminou."),
    ("You can close this tab and return to the app.", "Pode fechar esta aba e voltar para o aplicativo."),
)

# Painel web: o `pt` do upstream é europeu.
DASHBOARD_PT = (
    (r"\bA guardar\b", "Salvando"), (r"\bA carregar\b", "Carregando"), (r"\bA criar\b", "Criando"), (r"\bA fechar\b", "Fechando"),
    (r"\bA renderizar\b", "Renderizando"), (r"\bestá a executar\b", "está executando"), (r"\bLigado!", "Conectado!"),
    (r"\bGuardar\b", "Salvar"), (r"\bguardar\b", "salvar"), (r"\bGuarde\b", "Salve"), (r"\bguarde\b", "salve"), (r"\bguarda\b", "salva"),
    (r"\bguardad", "salv"), (r"\bEliminar\b", "Excluir"), (r"\beliminar\b", "excluir"), (r"\bEliminado", "Excluído"),
    (r"\beliminad", "excluíd"), (r"\belimina\b", "exclui"), (r"\bseparador\b", "aba"), (r"\bPartilhar\b", "Compartilhar"),
    (r"\bpartilha\b", "compartilhamento"), (r"\bFicheiro", "Arquivo"), (r"\bficheiro", "arquivo"), (r"\bUtilizador", "Usuário"),
    (r"\butilizador", "usuário"), (r"\bDefinições\b", "Configurações"), (r"\bdefinições\b", "configurações"), (r"\bbrowser\b", "navegador"),
    (r"\bBrowser\b", "Navegador"), (r"\bconsola\b", "console"), (r"\bTransferir\b", "Baixar"), (r"\bRepor\b", "Restaurar"),
    (r"\bIntroduza\b", "Digite"), (r"\bIntroduzir\b", "Digitar"), (r"\bGerir\b", "Gerenciar"), (r"\bpremir\b", "pressionar"), (r"\bactive\b", "ative"),
    (r"\bo aba\b", "a aba"), (r"\bdo aba\b", "da aba"), (r"\bno aba\b", "na aba"), (r"\bum aba\b", "uma aba"), (r"\bNova? aba\b", "Nova aba"),
)


def parse_catalog(text: str) -> dict[str, str]:
    """Os catálogos daqui são planos: uma linha `"chave": "texto"` por item, em aspas JSON."""
    catalog = {}
    for line in text.splitlines():
        if line and not line.startswith("#"):
            key, end = json.JSONDecoder().raw_decode(line)
            catalog[key] = json.loads(line[end + 1 :])
    return catalog


def read_surface(surface: str) -> str:
    return "".join((LOCALES / f"{CODE}{part}.yaml").read_text(encoding="utf-8") for part in SURFACES[surface])


def brazilian(text: str) -> str:
    """Só dentro das aspas: as chaves do objeto TypeScript não mudam."""
    def quoted(m: re.Match) -> str:
        value = m[0]
        for pattern, new in DASHBOARD_PT:
            value = re.sub(pattern, new, value)
        return value

    return re.sub(r'"(?:[^"\\\n]|\\.)*"|`[^`]*`', quoted, text)


def apply_catalogs(out: Path, brand: dict, rebrand) -> None:
    texts = {surface: rebrand(f"locales/{CODE}{surface}.yaml", read_surface(surface), brand) for surface in SURFACES}
    extra = texts.pop(".extra")
    for surface, text in texts.items():
        (out / f"locales/{CODE}{surface}.yaml").write_text(text, encoding="utf-8")
    shutil.copy(LOCALES / "LICENSE.hermes-lang-pt-br", out / "locales")
    # O app web carrega o idioma junto, para já abrir em português antes de falar com o servidor.
    pack: dict = parse_catalog(texts[".desktop"])
    modules: dict = {name: {} for name in MODULES}
    for key, value in parse_catalog(extra).items():
        head, _, tail = key.partition(".")
        if head in modules:
            modules[head][tail] = value
        else:  # lista: as frases vêm em ordem de índice
            pack.setdefault(key.rpartition(".")[0], []).append(value)
    for name, data in (("lancer-pt-br", pack), ("lancer-pt-br-modules", modules)):
        (out / f"{DESKTOP}/i18n/{name}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def apply_backend(out: Path) -> None:
    replace(out / "agent/i18n.py", ('"en", "zh", "zh-hant",', f'"en", "{CODE}", "zh", "zh-hant",'),
            ('"pt-pt": "pt", "pt-br": "pt", "brazilian": "pt", "brasileiro": "pt"',
             f'"pt-pt": "pt", "brazilian": "{CODE}", "brasileiro": "{CODE}"'),
            ("_config_language_cached(home) or DEFAULT_LANGUAGE", f'_config_language_cached(home) or "{CODE}"'))
    replace(out / "agent/i18n_languages.py", ('    "pt": ("Português", False),\n',
                                               f'    "pt": ("Português (Portugal)", False),\n    "{CODE}": ("{ENDONYM}", False),\n'))
    # Nome genérico da própria máquina: fica salvo na lista, então também troca o que já foi gravado em inglês.
    local = "Este dispositivo"
    replace(out / "hermes_cli/gateway_connections_normalize.py", ('label: str = "This device"', f'label: str = "{local}"'),
            ("        label = unique_label(label, self.labels)\n",
             f'        label = "{local}" if kind == "local" and label == "This device" else label\n'
             "        label = unique_label(label, self.labels)\n"))
    replace(out / "hermes_cli/gateway_connections.py",
            ('_MACHINE_GENERIC_LABELS = frozenset({', f'_MACHINE_GENERIC_LABELS = frozenset({{"{local.lower()}", '))
    replace(out / "hermes_cli/cloud_agents/sync.py", ('_LOCAL_LABEL = "This device"', f'_LOCAL_LABEL = "{local}"'))
    replace(out / "hermes_cli/config_defaults.py", ('        "language": "en",\n', f'        "language": "{CODE}",\n'))


def apply_app(out: Path, brand: dict) -> None:
    i18n = out / f"{DESKTOP}/i18n"
    replace(out / "apps/shared/src/i18n.ts", ("  pt: 'Português',\n", f"  pt: 'Português (Portugal)',\n  '{CODE}': '{ENDONYM}',\n"))
    edit(i18n / "registry.ts", lambda text: "import lancerPtBr from './lancer-pt-br.json'\n" + text.rstrip() + f"""

registerAppLocale('{CODE}', {{ endonym: '{ENDONYM}', englishName: 'Brazilian Portuguese', translations: lancerPtBr }})
""")
    # O pacote plano só levava texto; as listas de frases vêm como lista.
    replace(i18n / "registry.ts", ("    if (typeof value === 'string') {\n      leaves[key] = value\n",
                                    "    if (typeof value === 'string' || Array.isArray(value)) {\n      leaves[key] = value as string\n"))
    languages = i18n / "languages.ts"
    replace(languages,
            ("  return osPreferredLocale(osLocale) ?? DEFAULT_LOCALE\n", f"  void osLocale\n\n  return '{CODE}'\n"),
            ("    return DEFAULT_LOCALE\n  }\n\n  const alias", f"    return '{CODE}'\n  }}\n\n  const alias"),
            ("return isRegisteredLocale(id) ? id : DEFAULT_LOCALE\n", f"return isRegisteredLocale(id) ? id : '{CODE}'\n"),
            ("  return options\n}", f"  return options.sort((a, b) => Number(b.id === '{CODE}') - Number(a.id === '{CODE}'))\n}}"))
    replace(i18n / "context.tsx", ("setLocaleState(DEFAULT_LOCALE)", f"setLocaleState('{CODE}')"))
    replace(i18n / "runtime.ts", ("atom<Locale>(DEFAULT_LOCALE)", f"atom<Locale>('{CODE}')"))
    replace(i18n / "plugin-i18n.ts",
            ("import { useStore } from '@nanostores/react'\n",
             "import { adaptStringOverrides, unflattenMessages } from '@hermes/shared/i18n'\nimport { useStore } from '@nanostores/react'\n"),
            ("import { useI18n } from './context'\n", "import { useI18n } from './context'\nimport lancerModules from './lancer-pt-br-modules.json'\n"),
            ("  mergeBundles(entry.redesign, wording.redesign)\n", f"""  mergeBundles(entry.redesign, wording.redesign)

  const ours = (lancerModules as Record<string, Record<string, string>>)[pluginId]

  if (ours && bundles.en) {{
    const english = mergeMessages(bundles.en, wording.redesign?.en ?? {{}})
    mergeBundles(entry.base, {{ '{CODE}': adaptStringOverrides(english, unflattenMessages(ours, english)) as PluginMessages }})
  }}

"""))
    # Categorias e selos do catálogo, que chegam do servidor em inglês, e o nome técnico das habilidades do produto.
    words = json.dumps(json.loads((LOCALES / f"{CODE}.catalogo.json").read_text(encoding="utf-8")), ensure_ascii=False)
    (i18n / "lancer-catalog.ts").write_text(f"""import {{ getRuntimeI18nLocale }} from './runtime'

const WORDS: Record<string, string | undefined> = {words}

export const catalogWord = (value: string): string | undefined =>
  getRuntimeI18nLocale() === '{CODE}'
    ? WORDS[value.toLowerCase().replace(/&/g, ' and ').replace(/[-_\\s]+/g, ' ').trim()]
    : undefined

export const catalogName = (name: string): string => name.replace(/hermes-agent|hermes/gi, '{brand["command"]}')
""", encoding="utf-8")
    catalog = out / f"{DESKTOP}/app/capabilities/catalog"
    for name, imported in (("catalog-data.ts", "catalogWord"), ("skills-category-groups.ts", "catalogWord"), ("catalog-card.tsx", "catalogName"),
                           ("catalog-detail.tsx", "catalogName"), ("catalog-list-row.tsx", "catalogName")):
        edit(catalog / name, lambda text, imported=imported: f"import {{ {imported} }} from '@/i18n/lancer-catalog'\n" + text)
    for name, texts in tomllib.loads((LOCALES / f"{CODE}.app.toml").read_text(encoding="utf-8")).items():
        replace(out / f"{DESKTOP}/{name}", *texts.items())


def apply_dashboard(out: Path) -> None:
    web = out / "web/src/i18n"
    edit(web / "pt.ts", brazilian)
    replace(web / "context.tsx", ('  return "en";\n', '  return "pt";\n'),
            ("[id, { name: LOCALE_ENDONYMS[id] }]", f'[id, {{ name: id === "pt" ? "{ENDONYM}" : LOCALE_ENDONYMS[id] }}]'))
    replace(out / "web/index.html", ('<html lang="en"', '<html lang="pt-BR"'))
    replace(out / "apps/desktop/index.html", ('<html lang="en"', '<html lang="pt-BR"'))


CALLBACK = (
    ('"You can close this tab and return to Lancer."', '"Pode fechar esta aba e voltar ao Lancer."'),
    ('"You can close this tab and try again from Lancer."', '"Pode fechar esta aba e tentar de novo no Lancer."'),
    ('"Return to Lancer for details and try again."', '"Volte ao Lancer para ver os detalhes e tentar de novo."'),
    ('"Return to Lancer to confirm sign-in completed. You can close this tab."', '"Volte ao Lancer para ver se a conexão terminou. Pode fechar esta aba."'),
    ('"Return to Lancer and start sign-in again."', '"Volte ao Lancer e comece a conexão de novo."'),
    ('"This callback was invalid or already used."', '"Este link não vale mais ou já foi usado."'),
    ('"Return to Lancer for details."', '"Volte ao Lancer para ver os detalhes."'),
    ('"Sign-in canceled."', '"Conexão cancelada."'),
    ('"Sign-in did not complete."', '"A conexão não terminou."'),
    ('"Authorization received."', '"Autorização recebida."'),
    ('"Authorization failed."', '"A autorização falhou."'),
    ('"Sign-in link expired."', '"O link de conexão expirou."'),
    ('"Sign-in link rejected."', '"O link de conexão foi recusado."'),
    ('<html lang="en">', '<html lang="pt-BR">'),
)


def apply_callback_page(out: Path) -> None:
    """A volta do login de um app; o que não couber aqui continua legível em inglês."""
    for rel in ("hermes_cli/oauth_callback_page.py", "hermes_cli/web_routers/mcp.py"):
        page = out / rel
        text = page.read_text(encoding="utf-8")
        replace(page, *(pair for pair in CALLBACK if pair[0] in text))


def apply_login(out: Path) -> None:
    replace(out / "hermes_cli/dashboard_auth/login_page.py", *LOGIN)


def apply_language(out: Path, brand: dict, rebrand) -> None:
    apply_catalogs(out, brand, rebrand)
    apply_backend(out)
    apply_app(out, brand)
    apply_dashboard(out)
    apply_login(out)
    apply_callback_page(out)


def missing(out: Path) -> int:
    """Compara lancer/locales com o inglês da cópia montada. O app web precisa de node_modules em `out`."""
    sys.path.insert(0, str(out))
    from agent.i18n_layers import parse_locale_file

    english = {"": parse_locale_file(out / "locales/en.yaml"),
               ".tui": dict.fromkeys(json.loads((out / "locales/_keys.tui.json").read_text(encoding="utf-8")), "")}
    try:
        dump = subprocess.run(["node", str(HERE / "english.mjs"), str(out), "-"], check=True, capture_output=True,
                              text=True, timeout=120).stdout
        parts = json.loads(dump)
        english[".desktop"] = {**parts["classic"], **parts["copy"], **parts["redesign"]}
        english[".extra"] = parts["extra"]
    except (OSError, subprocess.CalledProcessError) as exc:
        print("app web: não conferido (rode `pnpm install` na cópia montada):", str(exc).splitlines()[0])
    total = 0
    for surface, source in english.items():
        ours = parse_catalog(read_surface(surface))
        # Trechos sem palavra, ou que o extrator não consegue renderizar, não têm o que traduzir.
        lost = [k for k, v in source.items() if k not in ours and "NaN" not in v and "[object" not in v and "undefined" not in v
                and (surface == ".tui" or re.search(r"[A-Za-z]{3}", PLACEHOLDER.sub("", v)))]
        broken = [k for k, v in source.items() if surface != ".tui" and k in ours
                  and not set(PLACEHOLDER.findall(ours[k])) <= set(PLACEHOLDER.findall(v))]
        print(f"{CODE}{surface or ' (servidor)'}: {len(source)} textos, {len(lost)} sem tradução, {len(broken)} com marcador errado")
        for key in (lost + broken)[:60]:
            print("  ", key, "|", source[key][:120])
        total += len(lost) + len(broken)
    return 1 if total else 0
