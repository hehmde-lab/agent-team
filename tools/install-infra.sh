#!/usr/bin/env bash
# Install the exact Linux x86-64 clients used by lab verify. No daemon or cluster needed.
set -euo pipefail
if [[ $# -gt 1 || $(uname -sm) != 'Linux x86_64' ]]; then
  echo 'Usage on Linux x86-64: bash tools/install-infra.sh [destination]' >&2
  exit 2
fi
dest=${1:-"$HOME/.local/bin"}
mkdir -p -- "$dest"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT

# Verify the artifact before extracting only the requested executable.
fetch() {
  local tool=$1 url=$2 checksum=$3 member=${4:-}
  curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 "$url" -o "$tmp/download"
  printf '%s  %s\n' "$checksum" "$tmp/download" | sha256sum --check --status
  if [[ -n $member ]]; then
    tar -xf "$tmp/download" -O "$member" >"$tmp/bin"
  else
    mv "$tmp/download" "$tmp/bin"
  fi
  install -m 0755 "$tmp/bin" "$dest/$tool"
  echo "Installed $dest/$tool"
}

fetch helm https://get.helm.sh/helm-v4.3.2-linux-amd64.tar.gz \
  d1c0278d46beab79582d7e50f5b3dc206944ba8e577cde618513fd07daa53983 linux-amd64/helm
fetch shfmt https://github.com/mvdan/sh/releases/download/v3.12.0/shfmt_v3.12.0_linux_amd64 \
  d9fbb2a9c33d13f47e7618cf362a914d029d02a6df124064fff04fd688a745ea
fetch shellcheck https://github.com/koalaman/shellcheck/releases/download/v0.11.0/shellcheck-v0.11.0.linux.x86_64.tar.xz \
  8c3be12b05d5c177a04c29e3c78ce89ac86f1595681cab149b65b97c4e227198 shellcheck-v0.11.0/shellcheck
fetch actionlint https://github.com/rhysd/actionlint/releases/download/v1.7.9/actionlint_1.7.9_linux_amd64.tar.gz \
  233b280d05e100837f4af1433c7b40a5dcb306e3aa68fb4f17f8a7f45a7df7b4 actionlint
fetch hadolint https://github.com/hadolint/hadolint/releases/download/v2.14.0/hadolint-linux-x86_64 \
  6bf226944684f56c84dd014e8b979d27425c0148f61b3bd99bcc6f39e9dc5a47
fetch docker-compose https://github.com/docker/compose/releases/download/v2.40.3/docker-compose-linux-x86_64 \
  dba9d98e1ba5bfe11d88c99b9bd32fc4a0624a30fafe68eea34d61a3e42fd372
# The provider tests use a disposable loopback API with an explicit test kubeconfig.
fetch kubectl https://dl.k8s.io/release/v1.36.8/bin/linux/amd64/kubectl \
  ce77dd448bc306a1dee7b5913fa805b2dd1d6039340b8032b17be1b1c0c79f4d
