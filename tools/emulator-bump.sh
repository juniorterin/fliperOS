#!/usr/bin/env bash
# Fixa numa receita de emulador (packaging/packages/NOME.sh, as que tem
# PKG_UPSTREAM) o mais novo do projeto, o mesmo que o Setup compila no
# gabinete (config/fliperos-emulators edge): o ultimo commit do branch
# principal, a tag estavel mais recente (PKG_EDGE_TAGS) ou o ultimo release
# (PKG_EDGE_RELEASE). E o primeiro passo do workflow Emuladores
# (.github/workflows/emulators.yml), que o admin (pagina Emuladores) dispara.
#
#   tools/emulator-bump.sh --list           as receitas que sabem de onde vem o codigo
#   tools/emulator-bump.sh --check NOME     NOME<TAB>fixado<TAB>mais novo, sem mudar nada
#   tools/emulator-bump.sh NOME             reescreve a receita (status 3: ja estava em dia)
#
# Com FLIPEROS_BUMP_INFO=ARQUIVO, acrescenta nele NOME<TAB>antes<TAB>depois<TAB>
# versao-revisao, o que o tools/emulator-release.py le.
#
# O que muda na receita: a variavel do PKG_COMMIT_VAR; o PKG_VERSION, se a
# versao termina na data (2.7.20261031 vira a de hoje); o que a funcao
# pkg_pin da receita imprimir (VAR=valor, uma por linha: o commit da tag do
# GroovyMAME, o sha256 do AppImage do PCSX2); e o PKG_REVISION, que volta a
# 1fliperos1 numa versao nova ou sobe um numero na mesma versao. Uma versao
# nova e um .deb novo no release "packages" (tools/publish-packages.sh nao
# troca um que ja esta la).
set -euo pipefail
cd "$(dirname "$0")/.."
die() {
  echo "emulator-bump: $*" >&2
  exit 1
}

recipes() {
  local f
  for f in packaging/packages/fliperos-*.sh; do
    grep -q '^PKG_UPSTREAM=' "$f" && basename "$f" .sh
  done
}

# latest: o mais novo do projeto da receita ja carregada.
latest() {
  local head
  if [[ -n ${PKG_EDGE_RELEASE:-} ]]; then
    head=$(curl -fsSL ${GH_TOKEN:+-H "Authorization: Bearer $GH_TOKEN"} \
      "https://api.github.com/repos/${PKG_UPSTREAM#https://github.com/}/releases/latest" |
      sed -n 's/^ *"tag_name": *"\([^"]*\)".*/\1/p' | head -n 1)
  elif [[ -n ${PKG_EDGE_TAGS:-} ]]; then
    head=$(git ls-remote --tags --refs "$PKG_UPSTREAM" | sed 's|.*refs/tags/||' |
      grep -E "$PKG_EDGE_TAGS" | sort -V | tail -n 1)
  else
    head=$(git ls-remote "$PKG_UPSTREAM" HEAD | awk 'NR == 1 { print $1 }')
    [[ $head =~ ^[0-9a-f]{40}$ ]] || head=""
  fi
  [[ -n $head ]] || die "could not reach $PKG_UPSTREAM"
  printf '%s\n' "$head"
}

# set_var ARQUIVO VAR VALOR: a primeira linha VAR="..." da receita.
set_var() {
  local file=$1 var=$2 value=$3
  [[ $value =~ ^[A-Za-z0-9._+-]+$ ]] || die "$var: unexpected value '$value'"
  grep -q "^$var=\"" "$file" || die "$file has no $var=\"...\" line"
  sed -i "0,/^$var=\".*\"\$/s//$var=\"$value\"/" "$file"
}

case ${1:-} in
  --list)
    recipes
    exit 0
    ;;
  --check)
    check=1
    shift
    ;;
  "" | -*) die "usage: tools/emulator-bump.sh [--list | --check NAME | NAME]" ;;
  *) check="" ;;
esac
name=${1:?usage: tools/emulator-bump.sh [--check] NAME}
name=fliperos-${name#fliperos-}
file=packaging/packages/$name.sh
[[ -f $file ]] && grep -q '^PKG_UPSTREAM=' "$file" || die "$name: no recipe with PKG_UPSTREAM"

# shellcheck source=/dev/null
. "$file"
pinned=${!PKG_COMMIT_VAR}
head=$(latest)
if [[ -n $check ]]; then
  printf '%s\t%s\t%s\n' "$name" "$pinned" "$head"
  exit 0
fi
if [[ $head == "$pinned" ]]; then
  echo "$name: up to date ($pinned)"
  exit 3
fi

old_version=$PKG_VERSION old_revision=$PKG_REVISION
set_var "$file" "$PKG_COMMIT_VAR" "$head"
version=$PKG_VERSION
[[ $PKG_COMMIT_VAR == PKG_VERSION ]] && version=$head
if declare -F pkg_pin > /dev/null; then
  pins=$(pkg_pin "$head") || die "$name: pkg_pin failed"
  while IFS='=' read -r var value; do
    [[ -n $var ]] || continue
    set_var "$file" "$var" "$value"
    if [[ $var == PKG_VERSION ]]; then version=$value; fi
  done <<< "$pins"
elif [[ $PKG_COMMIT_VAR != PKG_VERSION ]]; then
  # A versao de um commit fixo termina na data: a de hoje.
  [[ $PKG_VERSION =~ ^(.*\.)[0-9]{8}$ ]] || die "$name: PKG_VERSION $PKG_VERSION does not end in a date (define pkg_pin)"
  version=${BASH_REMATCH[1]}$(date -u +%Y%m%d)
  set_var "$file" PKG_VERSION "$version"
fi
if [[ $version != "$old_version" ]]; then
  revision=1fliperos1
else
  [[ $old_revision =~ ^(.*[^0-9])([0-9]+)$ ]] || die "$name: PKG_REVISION $old_revision does not end in a number"
  revision=${BASH_REMATCH[1]}$((BASH_REMATCH[2] + 1))
fi
set_var "$file" PKG_REVISION "$revision"
echo "$name: $pinned -> $head ($old_version-$old_revision -> $version-$revision)"
# Para o tools/emulator-release.py (as notas do update e o CHANGELOG).
if [[ -n ${FLIPEROS_BUMP_INFO:-} ]]; then
  printf '%s\t%s\t%s\t%s\n' "$name" "$pinned" "$head" "$version-$revision" >> "$FLIPEROS_BUMP_INFO"
fi
