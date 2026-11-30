#!/usr/bin/env bash
# Build the samba-ad image and push it to Docker Hub as davidkhala/samba-ad.
# Usage: ./publish.sh [tag]   (default tag: latest)
# Requires prior login: `docker login` (or `podman login docker.io`).
set -euo pipefail

cd "$(dirname "$0")"

IMAGE="docker.io/davidkhala/samba-ad"
TAG="${1:-latest}"

if command -v docker >/dev/null 2>&1; then
  ENGINE=docker
elif command -v podman >/dev/null 2>&1; then
  ENGINE=podman
else
  echo "Neither docker nor podman found" >&2
  exit 1
fi

$ENGINE build -t "$IMAGE:$TAG" .
$ENGINE push "$IMAGE:$TAG"
