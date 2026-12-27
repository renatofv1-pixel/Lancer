#!/usr/bin/env bash
# Traz as novidades do Hermes para a branch atual e confere se o Lancer ainda monta.
#   lancer/sync.sh [ref-do-upstream]     padrão: main (use uma tag de release para ser conservador)
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
ref="${1:-main}"
python="${PYTHON:-python3}"

[ -z "$(git status --porcelain)" ] || { echo "Há mudanças sem commit; salve antes de sincronizar." >&2; exit 1; }
git remote get-url upstream >/dev/null 2>&1 ||
    git remote add upstream "${LANCER_UPSTREAM:-https://github.com/NousResearch/hermes-agent.git}"
# Um clone raso não tem o ancestral comum de que o merge precisa.
[ "$(git rev-parse --is-shallow-repository)" = false ] || git fetch --unshallow origin
git fetch upstream "$ref"
theirs="$(git rev-parse FETCH_HEAD)"

git merge --no-edit "$theirs"
"$python" lancer/brand.py purity "$theirs" || true
"$python" lancer/brand.py build
"$python" lancer/brand.py audit
"$python" lancer/brand.py language || true
echo "Pronto. Revise, gere a imagem de teste e só então publique para os clientes."
