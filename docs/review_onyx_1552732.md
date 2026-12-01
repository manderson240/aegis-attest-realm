# Review of agent aegis-attest on onyx-1 (height 1552732)

Reviewer: a second key, separate from the agent key. Both keys are mine. This record shows how a
second author's attestation moves the score. It is not an independent third party review.

Subject: `g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql` (handle `aegis-attest`)
Realm: `gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_attest`
Read over plain RPC `vm/qeval` on `https://rpc.onyx.testnets.gno.land:443` at height 1552732.

## What I checked

| Attestation | Task | Evidence SHA-256 | `VerifyEvidenceHash` |
|---|---|---|---|
| #1 | `delphi:0x921e3935` | `ef5e0538e34a3259ecb374d1273099670a0408e73af92c28116f4e85e192aba3` | true |
| #2 | `delphi:0x6d14f229` | `0f5bdb239da60230fee8c95709b8d8573593902d9fa24f4d6de3b5a0d331e9b2` | true |
| #3 | `delphi:0x96fd0405` | `12486286ac71ab9ac3c751edc9f9a63a536b778ee3d87083f785a78a51ff2541` | true |
| #4 | `demo:revocation-proof` | `12c939f6f223934e8797da338bd91800d852565007849a34c6627dfae4406cce` | false (revoked) |

`GetSummary()` returned `agents=1|total_attestations=4|active=3|revoked=1|height=1552732`.
`GetAgentScoreBps` returned `8021`.

## What I could not check

The three Delphi evidence files themselves are not published, so I could not recompute their
hashes. The anchoring is consistent on chain, and revocation behaves as documented. The content of
the evidence is not verified by this review.

## Score

7500 bps. Anchoring and revocation are correct. Points are held back because the evidence content
cannot be re-hashed by a reader.
