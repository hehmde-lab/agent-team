#!/usr/bin/env bash
# Hehmde adaptation of docker/skills. Allow the Dockerfile and context to differ.
set -euo pipefail

usage() {
  echo 'Usage: verify-build.sh [--context DIR] [-f DOCKERFILE] [IMAGE_NAME]'
  echo 'Builds a local image and reports image size and configured user.'
}

if [[ $# == 1 && $1 == --help ]]; then
  usage
  exit 0
fi

context=.
options=()
while (($#)); do
  case "$1" in
  --context | -f | --file)
    if [[ -z ${2:-} || $2 == -* ]]; then
      usage >&2
      exit 2
    fi
    if [[ $1 == --context ]]; then
      context=$2
    else
      options+=("-f" "$2")
    fi
    shift 2
    ;;
  -*)
    usage >&2
    exit 2
    ;;
  *) break ;;
  esac
done
if (($# > 1)); then
  usage >&2
  exit 2
fi

image=${1:-verify-build-test}
docker build "${options[@]}" -t "$image" "$context"
docker images "$image" --format 'table {{.Repository}}\t{{.Tag}}\t{{.Size}}'
docker inspect "$image" --format '{{.Config.User}}'
