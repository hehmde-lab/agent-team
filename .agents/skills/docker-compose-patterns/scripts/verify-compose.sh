#!/usr/bin/env bash
# Hehmde adaptation of docker/skills. Preserve the deployment's Compose inputs.
set -euo pipefail

usage() {
  echo 'Usage: verify-compose.sh [-f FILE]... [--env-file FILE] [--profile NAME] [--project-directory DIR] [-p NAME]'
  echo 'Run from the project working directory. Validates configuration without starting services.'
}

if [[ $# == 1 && $1 == --help ]]; then
  usage
  exit 0
fi

# Restrict arguments to input selectors. Never forward a subcommand.
selectors=()
while (($#)); do
  case "$1" in
  -f | --file | --env-file | --profile | --project-directory | -p | --project-name)
    if [[ -z ${2:-} || $2 == -* ]]; then
      usage >&2
      exit 2
    fi
    selectors+=("$1" "$2")
    shift 2
    ;;
  *)
    usage >&2
    exit 2
    ;;
  esac
done

docker compose "${selectors[@]}" config --quiet
