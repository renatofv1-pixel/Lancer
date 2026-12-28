# Lancer AI — sistema visual

Assinatura: "Foco cirúrgico. Execução estratégica."
Manifesto: "Precisão autônoma — Agentes de IA com execução estratégica."

## Cores

| Token | Hex | Uso |
|---|---|---|
| navy | #0B1B3A | canvas escuro principal; texto e marca sobre claro |
| navy-deep | #061024 | camada mais funda (rails, faixas, sombra das diagonais) |
| navy-mid | #182D57 | painéis, cartões e elevação no escuro |
| steel | #3B5584 | apoio: eyebrows sobre claro, linhas, diagonais, foco no claro |
| white | #FFFFFF | canvas claro; marca e texto sobre escuro |
| mist | #F2F5FA | superfície secundária clara |

Derivada de acessibilidade: steel sobre navy não atinge 4.5:1. Para texto, links e anel de
foco sobre fundo escuro usar **steel-light #8FA8D6**. steel puro no escuro só em decoração.

Cores semânticas (erro, aviso, sucesso) não mudam de significado; ajuste só o contraste.

## Tipografia

- **Cinzel** (600–700): wordmark "LANCER AI" e títulos de destaque, em caixa alta. Nunca em corpo de texto, botões ou rótulos pequenos.
- **Inter**: todo o restante da interface.
- **JetBrains Mono**: eyebrows (caixa alta, tracking ~0.08em), código, metadados.

A fonte escolhida pelo usuário em Aparência continua tendo prioridade. Manter fallbacks
de tailandês/emoji/CJK já existentes (Cinzel não cobre esses alfabetos).

## Marca

`assets/brand/lancer-mark-{navy,white}.svg`: a lança apontando para o alto à direita.
Lockup horizontal: marca + "LANCER AI" em Cinzel, centrados verticalmente. Navy sobre claro,
branco sobre escuro. Sem gradiente, sombra, contorno ou rotação. Área de respiro mínima: 1/4
da altura da marca.

## Grafismo

Faixas diagonais a 45° (subindo para a direita) em navy-deep, navy, navy-mid e steel, com
linhas finas de 1–2px em steel paralelas às faixas. Cantos retos, formas chapadas, sem
gradiente, brilho, blur ou ruído. Usar em momentos de destaque (splash, onboarding, estado
vazio, hero), à direita e nunca atrás de texto corrido. Grade de construção (linhas finas e
círculos) é opcional e muito sutil.

## Layout

Alinhamento à esquerda; hierarquia eyebrow → título → apoio; muito respiro; raios pequenos
(0–4px em superfícies, até 8px em controles).

## Compatibilidade (obrigatório)

- Só muda aparência. Não renomear chaves de config, ids de skin/tema (`portal`, `default`, ...),
  nomes de arquivos de asset consumidos pelo código, classes, data-attributes ou test ids.
- Skins/temas alternativos do usuário continuam existindo e funcionando.
- Não alterar system prompt, `tools[]`, URLs, nomes de serviços de terceiros (ex.: Nous Portal).
