#!/bin/sh
set -eu
exec sh "$(dirname -- "$0")/scripts/run-local.sh" download "$@"
