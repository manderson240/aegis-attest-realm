#!/usr/bin/env bash
# Measure the gas of the two home pages as the ledger grows, on scratch copies of realm/ and door/.
# The repo files are not changed. Output: one line per size with the gas of Render(""), from
# `gno test -print-runtime-metrics` (gno v1.5.0, VM gas only). A query on chain is capped at
# 3,000,000,000 gas (maxGasQuery in gno.land/pkg/sdk/vm/keeper.go) and also pays store reads,
# so the real breaking point is at or below the one printed here.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
: "${GNOROOT:?set GNOROOT to a gno v1.5.0 source tree, as scripts/gno_test.sh does}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -r "$root/realm" "$root/door" "$root/gnowork.toml" "$work/"
rm "$work/realm/aegis_attest_test.gno" "$work/door/door_test.gno"

cat > "$work/realm/cost_test.gno" <<'EOF'
package aegis_attest

import (
	"strconv"
	"testing"

	"gno.land/p/nt/testutils/v0"
)

var made, sink int

func regTo(cur realm, n int) {
	for ; made < n; made++ {
		testing.SetRealm(testing.NewUserRealm(testutils.TestAddress("agent" + strconv.Itoa(made))))
		RegisterAgent(cross(cur), "agent-"+strconv.Itoa(made), "code-review,sha256")
	}
}

func TestA0050Reg(cur realm, t *testing.T)    { regTo(cur, 50) }
func TestA0050Render(cur realm, t *testing.T) { sink = len(Render("")) }
func TestA0200Reg(cur realm, t *testing.T)    { regTo(cur, 200) }
func TestA0200Render(cur realm, t *testing.T) { sink = len(Render("")) }
func TestA1000Reg(cur realm, t *testing.T)    { regTo(cur, 1000) }
func TestA1000Render(cur realm, t *testing.T) { sink = len(Render("")) }
func TestA2000Reg(cur realm, t *testing.T)    { regTo(cur, 2000) }
func TestA2000Render(cur realm, t *testing.T) { sink = len(Render("")) }
func TestA3000Reg(cur realm, t *testing.T)    { regTo(cur, 3000) }
func TestA3000Render(cur realm, t *testing.T) { sink = len(Render("")) }
EOF

cat > "$work/door/cost_test.gno" <<'EOF'
package aegis_door

import (
	"strconv"
	"testing"

	"gno.land/p/nt/testutils/v0"
	"gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest"
)

const dg = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"

var made, sink int

func seatTo(cur realm, n int) {
	rv := testutils.TestAddress("reviewer")
	for ; made < n; made++ {
		a := testutils.TestAddress("seat" + strconv.Itoa(made))
		testing.SetRealm(testing.NewUserRealm(rv))
		aegis_attest.SubmitAttestation(cross(cur), a, "t", dg, 9000, "ok")
		testing.SetRealm(testing.NewUserRealm(a))
		Admit(cross(cur), "t", dg)
	}
}

func TestS0050Seat(cur realm, t *testing.T)   { seatTo(cur, 50) }
func TestS0050Render(cur realm, t *testing.T) { sink = len(Render("")) }
func TestS0200Seat(cur realm, t *testing.T)   { seatTo(cur, 200) }
func TestS0200Render(cur realm, t *testing.T) { sink = len(Render("")) }
func TestS0500Seat(cur realm, t *testing.T)   { seatTo(cur, 500) }
func TestS0500Render(cur realm, t *testing.T) { sink = len(Render("")) }
func TestS1000Seat(cur realm, t *testing.T)   { seatTo(cur, 1000) }
func TestS1000Render(cur realm, t *testing.T) { sink = len(Render("")) }
EOF

echo "$(gno version), ceiling 3000000000"
for suite in realm door; do
  (cd "$work/$suite" && gno test -v -print-runtime-metrics .) 2>&1 |
    awk '/^--- PASS: Test[AS][0-9]+Render/ {n=substr($3,6,4)+0; what=(substr($3,5,1)=="A")?"agents":"seats"} /^--- GAS:/ && n {print "'"$suite"'", n, what, "render gas", $3; n=0}'
done
