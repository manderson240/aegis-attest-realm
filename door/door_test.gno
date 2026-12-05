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
