#!/usr/bin/env bash
# O editor de CSS do simulador de temas do painel (config/web/codemirror.js):
# o CodeMirror 6 num arquivo so (o painel nao baixa nada da internet).
#   tools/web/build-codemirror.sh
# Precisa do Node (npm). As versoes ficam em config/web/codemirror-LICENSE.txt.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp "$here/codemirror-entry.js" "$work/entry.js"
cd "$work"
npm init -y >/dev/null
npm install --silent codemirror@6.0.2 @codemirror/view@6.44.2 @codemirror/state@6.7.6 @codemirror/lang-css@6.3.1 \
  @codemirror/theme-one-dark@6.1.3 @codemirror/autocomplete@6.20.4 @codemirror/lint@6.9.8 @codemirror/search@6.7.3 \
  @codemirror/language@6.13.1 @codemirror/commands@6.11.2 @codemirror/lang-javascript@6.2.5 \
  @codemirror/lang-html@6.4.12 @codemirror/lang-json@6.0.2 esbuild
npx esbuild entry.js --bundle --minify --format=iife --global-name=CM --legal-comments=eof \
  --outfile="$repo/config/web/codemirror.js"
echo "config/web/codemirror.js"
