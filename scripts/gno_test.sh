#!/usr/bin/env bash
# Run the realm and door tests on gno v1.5.0 from a clean clone.
# Uses $GNOROOT if set. Otherwise it makes a sparse shallow clone of gnolang/gno at v1.5.0
# in a cache dir outside the repo. Uses `gno` on PATH if it is v1.5.0, else installs it pinned.
set -uo pipefail
TAG=v1.5.0
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

if [ -z "${GNOROOT:-}" ]; then
  GNOROOT="${XDG_CACHE_HOME:-$HOME/.cache}/aegis-attest-gnosrc-$TAG"
  if [ ! -d "$GNOROOT/gnovm/stdlibs" ]; then
    git clone --depth 1 --branch "$TAG" --filter=blob:none --sparse https://github.com/gnolang/gno "$GNOROOT" || exit 2
    git -C "$GNOROOT" sparse-checkout set gnovm/stdlibs gnovm/tests/stdlibs examples || exit 2
  fi
fi
export GNOROOT

if ! gno version 2>/dev/null | grep -q "$TAG"; then
  echo "gno $TAG not on PATH, installing from $GNOROOT"
  (cd "$GNOROOT" && go install ./gnovm/cmd/gno) || exit 2
  export PATH="$(go env GOPATH)/bin:$PATH"
fi

echo "$(gno version)"
echo "gno source commit: $(git -C "$GNOROOT" rev-parse HEAD)"
rc=0
for suite in realm door; do
  echo "== $suite"
  (cd "$root/$suite" && gno test -v .) || rc=1
done
exit $rc
