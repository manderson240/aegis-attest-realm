package aegis_door

import (
	"strings"
	"testing"

	"gno.land/p/nt/testutils/v0"
	"gno.land/p/nt/uassert/v0"
	"gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest"
)

const (
	digestA = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
	digestB = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
)

var (
	reviewer = testutils.TestAddress("reviewer")
	agentOne = testutils.TestAddress("agent-one")
	agentTwo = testutils.TestAddress("agent-two")
	agentTri = testutils.TestAddress("agent-three")
)

// The door reads the live ledger, so a seat is only as good as the attestation behind it.
func TestAdmitNeedsAnAttestation(cur realm, t *testing.T) {
	testing.SetRealm(testing.NewUserRealm(agentOne))
	uassert.AbortsContains(t, cur, "no active attestation", func() {
		Admit(cross(cur), "door-task", digestA)
	})
	uassert.False(t, HasSeat(agentOne))

	// An attestation for another agent does not open the door for the caller.
	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.SubmitAttestation(cross(cur), agentTwo, "door-task", digestA, 9000, "good work")
	testing.SetRealm(testing.NewUserRealm(agentOne))
	uassert.AbortsContains(t, cur, "no active attestation", func() {
		Admit(cross(cur), "door-task", digestA)
	})
}

func TestAdmitNeedsTheMinimumScore(cur realm, t *testing.T) {
	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.SubmitAttestation(cross(cur), agentTri, "low-task", digestA, 6999, "just under")
	testing.SetRealm(testing.NewUserRealm(agentTri))
	uassert.AbortsContains(t, cur, "score 6999 is below 7000", func() {
		Admit(cross(cur), "low-task", digestA)
	})

	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.SubmitAttestation(cross(cur), agentTri, "low-task-2", digestB, 7000, "at the line")
	// EMA: (6999*7 + 7000*3) / 10 = 6999 so the score is still under the line.
	testing.SetRealm(testing.NewUserRealm(agentTri))
	uassert.AbortsContains(t, cur, "below 7000", func() {
		Admit(cross(cur), "low-task-2", digestB)
	})
}

// DISCRIMINATING: a seat must follow the ledger. If HasSeat only trusted what Admit stored,
// revoking the attestation in the other realm would leave the seat in place and this fails.
func TestSeatIsLostWhenTheAttestationIsRevoked(cur realm, t *testing.T) {
	testing.SetRealm(testing.NewUserRealm(reviewer))
	id := aegis_attest.SubmitAttestation(cross(cur), agentOne, "seat-task", digestA, 9000, "solid")

	testing.SetRealm(testing.NewUserRealm(agentOne))
	Admit(cross(cur), "seat-task", digestA)
	uassert.True(t, HasSeat(agentOne))
	page := Render("")
	uassert.True(t, strings.Contains(page, "SEATED"))
	uassert.False(t, strings.Contains(page, "SEAT LOST"))

	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.RevokeAttestation(cross(cur), id, "evidence replaced")

	uassert.False(t, HasSeat(agentOne))
	page = Render("")
	uassert.True(t, strings.Contains(page, "SEAT LOST"))
	uassert.False(t, strings.Contains(page, "SEATED"))
}

// DISCRIMINATING: the browser check must answer from the ledger and never panic on bad input.
func TestVerifyPageAnswersFromTheLedger(cur realm, t *testing.T) {
	testing.SetRealm(testing.NewUserRealm(reviewer))
	id := aegis_attest.SubmitAttestation(cross(cur), agentTwo, "verify-task", digestB, 8000, "checked")
	base := "verify/" + agentTwo.String() + "/verify-task/"

	ok := Render(base + digestB)
	uassert.True(t, strings.Contains(ok, "VERIFIED"))
	uassert.False(t, strings.Contains(ok, "NOT VERIFIED"))

	missing := Render(base + digestA)
	uassert.True(t, strings.Contains(missing, "NOT VERIFIED"))

	// v1 panics on this input. The page must say so instead.
	bad := Render(base + "not-a-hash")
	uassert.True(t, strings.Contains(bad, "64 hex characters"))

	badAddr := Render("verify/nobody/verify-task/" + digestB)
	uassert.True(t, strings.Contains(badAddr, "not a valid address"))

	aegis_attest.RevokeAttestation(cross(cur), id, "withdrawn")
	revoked := Render(base + digestB)
	uassert.True(t, strings.Contains(revoked, "NOT VERIFIED"))
}

// Pins a limit: the door inherits v1's open authorship, so a self attestation opens it.
func TestKnownLimitSelfAttestationOpensTheDoor(cur realm, t *testing.T) {
	selfie := testutils.TestAddress("selfie")
	testing.SetRealm(testing.NewUserRealm(selfie))
	aegis_attest.SubmitAttestation(cross(cur), selfie, "self-task", digestA, 10000, "me about me")
	Admit(cross(cur), "self-task", digestA)
	uassert.True(t, HasSeat(selfie))
}

const hostileTask = "t|x\n# PWNED [evil](http://e.com)"

// DISCRIMINATING: a hostile task must not inject markup into the seat page or the verify page,
// and the seat must still hold because the stored task is the one the ledger matched.
func TestHostileTaskCannotInjectMarkup(cur realm, t *testing.T) {
	hostile := testutils.TestAddress("hostile")
	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.SubmitAttestation(cross(cur), hostile, hostileTask, digestA, 9000, "fine")
	testing.SetRealm(testing.NewUserRealm(hostile))
	Admit(cross(cur), hostileTask, digestA)
	uassert.True(t, HasSeat(hostile))

	page := Render("")
	uassert.False(t, strings.Contains(page, "\n# PWNED"))
	uassert.False(t, strings.Contains(page, "](http://e.com)"))
	uassert.True(t, strings.Contains(page, "t/x # PWNED"))

	v := renderVerify(hostile.String(), hostileTask, digestA)
	uassert.False(t, strings.Contains(v, "\n# PWNED"))
	uassert.False(t, strings.Contains(v, "](http://e.com)"))
	uassert.True(t, strings.Contains(v, "**VERIFIED**"))
}

// DISCRIMINATING: the score term of stillHolds. The attestation stays active while the
// agent's score falls under the line through later low-score attestations.
func TestSeatIsLostWhenTheScoreFalls(cur realm, t *testing.T) {
	faller := testutils.TestAddress("faller")
	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.SubmitAttestation(cross(cur), faller, "good-task", digestA, 9000, "good")
	testing.SetRealm(testing.NewUserRealm(faller))
	Admit(cross(cur), "good-task", digestA)
	uassert.True(t, HasSeat(faller))

	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.SubmitAttestation(cross(cur), faller, "bad-task", digestB, 0, "bad")
	uassert.True(t, aegis_attest.VerifyEvidenceHash(faller, "good-task", digestA))
	uassert.True(t, aegis_attest.GetAgentScoreBps(faller) < MinScoreBps)
	uassert.False(t, HasSeat(faller))
	row := rowFor(Render(""), faller.String())
	uassert.True(t, strings.Contains(row, "SEAT LOST"))
	uassert.False(t, strings.Contains(row, "SEATED"))
}

func rowFor(page, agent string) string {
	for _, line := range strings.Split(page, "\n") {
		if strings.Contains(line, agent) {
			return line
		}
	}
	return ""
}

// DISCRIMINATING: the seat page shows the score the seat was admitted at.
func TestSeatPageShowsScoreAtAdmit(cur realm, t *testing.T) {
	shown := testutils.TestAddress("shown")
	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.SubmitAttestation(cross(cur), shown, "shown-task", digestA, 8123, "ok")
	testing.SetRealm(testing.NewUserRealm(shown))
	Admit(cross(cur), "shown-task", digestA)
	uassert.True(t, strings.Contains(rowFor(Render(""), shown.String()), "`8123` | `8123`"))
}

// DISCRIMINATING: Admit refuses a call that did not come straight from a user.
func TestAdmitRefusesACodeCaller(cur realm, t *testing.T) {
	viaCode := testutils.TestAddress("via-code")
	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.SubmitAttestation(cross(cur), viaCode, "code-task", digestA, 9000, "ok")
	testing.SetRealm(testing.NewCodeRealm("gno.land/r/test/middleman"))
	uassert.AbortsContains(t, cur, "direct EOA call required", func() {
		Admit(cross(cur), "code-task", digestA)
	})
	uassert.False(t, HasSeat(viaCode))
}

// DISCRIMINATING: an invalid address segment must not close the code span or inject a link.
func TestVerifyPageEscapesTheAddressSegment(cur realm, t *testing.T) {
	out := Render("verify/x`[a](http:b)`/t/" + digestA)
	uassert.False(t, strings.Contains(out, "`[a]("))
	uassert.False(t, strings.Contains(out, "](http:b)"))
	uassert.True(t, strings.Contains(out, "not a valid address"))
}

// DISCRIMINATING: pins the routeSafe allow-list one character at a time.
func TestRouteSafeAllowList(cur realm, t *testing.T) {
	for _, bad := range []string{"a/b", "a)b", "a(b", "a[b", "a]b", "a#b", "a`b", "a b", "a<b", "..", ".", "...", ""} {
		uassert.False(t, routeSafe(bad))
	}
	for _, good := range []string{"task-42", "a_b.c:d", "T9", "a.b"} {
		uassert.True(t, routeSafe(good))
	}
}

func TestUnsafeTaskGetsNoVerifyLink(cur realm, t *testing.T) {
	unsafe := testutils.TestAddress("unsafe")
	task := "a)[b](http:e.com"
	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.SubmitAttestation(cross(cur), unsafe, task, digestA, 9000, "ok")
	testing.SetRealm(testing.NewUserRealm(unsafe))
	Admit(cross(cur), task, digestA)
	row := rowFor(Render(""), unsafe.String())
	uassert.True(t, strings.HasSuffix(row, "| n/a |"))
	uassert.False(t, strings.Contains(row, "](http:e.com"))
}

// DISCRIMINATING: v1 VerifyEvidenceHash panics on a malformed hash. Verify must return false.
func TestVerifyMalformedHashReturnsFalseWithoutPanic(cur realm, t *testing.T) {
	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.SubmitAttestation(cross(cur), agentOne, "safe-read-task", digestA, 9000, "ok")
	for _, bad := range []string{"", "not-a-hash", "abc", digestA + "a", strings.Repeat("g", 64)} {
		uassert.False(t, Verify(agentOne, "safe-read-task", bad))
	}
	uassert.False(t, Verify(agentOne, "   ", digestA))
	uassert.False(t, Verify(address("nobody"), "safe-read-task", digestA))
	// The same input aborts in v1, which is the limit this read avoids.
	uassert.AbortsContains(t, cur, "64 hex chars", func() {
		aegis_attest.VerifyEvidenceHash(agentOne, "safe-read-task", "not-a-hash")
	})
}

func TestVerifyTrueForAnActiveTriple(cur realm, t *testing.T) {
	testing.SetRealm(testing.NewUserRealm(reviewer))
	aegis_attest.SubmitAttestation(cross(cur), agentTwo, "active-task", digestA, 9000, "ok")
	uassert.True(t, Verify(agentTwo, "active-task", digestA))
	uassert.True(t, Verify(agentTwo, "active-task", strings.ToUpper(digestA)))
	uassert.False(t, Verify(agentTwo, "active-task", digestB))
	uassert.False(t, Verify(agentOne, "active-task", digestA))
}

func TestVerifyFalseOnceRevoked(cur realm, t *testing.T) {
	testing.SetRealm(testing.NewUserRealm(reviewer))
	id := aegis_attest.SubmitAttestation(cross(cur), agentTri, "revoked-task", digestB, 9000, "ok")
	uassert.True(t, Verify(agentTri, "revoked-task", digestB))
	aegis_attest.RevokeAttestation(cross(cur), id, "withdrawn")
	uassert.False(t, Verify(agentTri, "revoked-task", digestB))
}
