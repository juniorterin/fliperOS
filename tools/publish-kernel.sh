#!/usr/bin/env bash
# Publica o kernel 15 kHz do build de agora (fliperos-kernel.sh build PASTA: a imagem
# e os headers, linux-*-6.18.54-15khz.N) no release "packages" do GitHub e reescreve a
# updates/kernel.list com a versao e o sha256 de cada um: e por ela que um gabinete
# atualizado so pela rede chega ao mesmo kernel da ISO (updates/packages-sync.sh,
# chamado pelo tools/cabinet-update.sh). Roda onde o gh esta logado (no Windows, no WSL).
#
#   tools/publish-kernel.sh [PASTA]     (padrao: output/kernel)
#
# Depois, commit da lista e um update (tools/make-update.sh). Um kernel novo pede um
# KERNEL_BUILD novo no fliperos-kernel.sh: com o mesmo nome de pacote o gabinete que ja
# o tem nao o trocaria.
set -euo pipefail
cd "$(dirname "$0")/.."
dir=${1:-output/kernel}
repo=${FLIPEROS_GH_REPO:-juniorterin/fliperOS}
tag=packages
list=updates/kernel.list
die() {
  echo "publish-kernel: $*" >&2
  exit 1
}

build=$(sed -n 's/^KERNEL_BUILD="\(.*\)"/\1/p' fliperos-kernel.sh)
[[ -n $build ]] || die "KERNEL_BUILD not found in fliperos-kernel.sh"
published=$(gh release view "$tag" -R "$repo" --json assets --jq '.assets[].name') ||
  die "the $tag release is not there (tools/publish-packages.sh creates it)"

rows=()
for deb in "$dir"/linux-image-*.deb "$dir"/linux-headers-*.deb; do
  [[ -f $deb ]] || continue
  file=${deb##*/}
  name=${file%%_*}
  version=${file#*_}
  version=${version%_*}
  # So o build de agora: um .deb esquecido de um build antigo nao vai junto.
  [[ $version == *-"${build}"fliperos ]] || continue
  [[ $file != *[+:]* ]] || die "$file: GitHub renames + and : in asset names"
  sum=$(sha256sum "$deb" | cut -d' ' -f1)
  if grep -qx "$file" <<< "$published"; then
    # O que vale e o publicado: um build refeito daqui nao e igual byte a byte.
    tmp=$(mktemp -d)
    gh release download "$tag" -R "$repo" -p "$file" -D "$tmp" || die "could not download the published $file"
    published_sum=$(sha256sum "$tmp/$file" | cut -d' ' -f1)
    rm -rf "$tmp"
    [[ $published_sum == "$sum" ]] || echo "$file: the local build differs; the published one stays"
    sum=$published_sum
    echo "$file: already published"
  else
    gh release upload "$tag" -R "$repo" "$deb" || die "could not upload $file"
    echo "$file: published"
  fi
  rows+=("$(printf '%s\t%s\t%s\talways' "$name" "$version" "$sum")")
done
((${#rows[@]} == 2)) || die "build $build: no linux-image and linux-headers in $dir (bash fliperos-kernel.sh build $dir)"

{
  echo "# O kernel 15 kHz da ISO, no release \"packages\" do GitHub, para os gabinetes"
  echo "# atualizados pela rede (updates/packages-sync.sh): a imagem e os headers."
  echo "# NOME<TAB>VERSAO<TAB>SHA256<TAB>QUANDO"
  echo "# Nao edite a mao: tools/publish-kernel.sh a refaz."
  printf '%s\n' "${rows[@]}"
} > "$list"
echo "wrote $list"
