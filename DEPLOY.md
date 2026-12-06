# Deploy the Aegis Door realm

## Status

| Piece | State | How to check |
|---|---|---|
| `aegis_attest` realm | Deployed on `onyx-1`, tx `b30df7b8c0003d6da0cea2b60310c23078d8ad6455b701b7897a6014603921af` at height 1416709 | `cmp` check in README, identical on 2026-12-05 |
| `aegis_door` realm (`door/`) | Not deployed. Tests pass locally, 12 of 12 | steps below |

I have not run any step below. I could not, because deploying needs the key that owns the namespace.

## Before you start

- The package path is `gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door`. The address in the path is the namespace, so the signing key must be the key for `g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql`, the same one that deployed `aegis_attest`. Any other key will be refused.
- That key needs test GNOT from https://faucet.gno.land. Replace `MyKey` with its name in your keyring.
- Run `gnokey maketx addpkg -h` first and confirm the flag names match your gnokey version. Add the deposit flag it asks for if the chain requires one.

## Steps

1. Re-run the tests (see README, Tests). Both must pass: 6 realm tests, 12 door tests.

2. Deploy the door from the repo root:

```bash
gnokey maketx addpkg \
  -pkgpath "gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door" \
  -pkgdir ./door \
  -gas-fee 1000000ugnot -gas-wanted 100000000 \
  -broadcast -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 MyKey
```

Keep the printed tx hash and height. If gas runs out, raise `-gas-wanted`.

3. Check it is live. These are free reads:

```bash
curl -s https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door | head -c 400
gnokey query vm/qeval -remote https://rpc.onyx.testnets.gno.land:443 \
  -data 'gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door.HasSeat("g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql")'
# expect false before Admit
```

4. Take one seat, so the page shows a real entry. The agent `g185...` holds an active attestation for task `delphi:0x921e3935` with this hash (from `docs/live_onyx_receipts.json`), and its score of 7864 clears the 7000 line:

```bash
gnokey maketx call \
  -pkgpath "gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door" \
  -func "Admit" \
  -args "delphi:0x921e3935" \
  -args "ef5e0538e34a3259ecb374d1273099670a0408e73af92c28116f4e85e192aba3" \
  -gas-fee 1000000ugnot -gas-wanted 30000000 \
  -broadcast -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 MyKey
```

5. Check the seat and the keyless verify page:

```bash
gnokey query vm/qeval -remote https://rpc.onyx.testnets.gno.land:443 \
  -data 'gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door.HasSeat("g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql")'
# expect true
```

Open this in a browser, it should say `VERIFIED`:

https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door:verify/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/delphi:0x921e3935/ef5e0538e34a3259ecb374d1273099670a0408e73af92c28116f4e85e192aba3

If gnoweb on this chain uses a different separator for render paths, open the door page and follow its own verify link instead.

## After it works

- Paste the door page link into the DoraHacks BUIDL as a second live link: https://onyx.testnets.gno.land/r/g185lernv9lg3c9akmyma2zusur5nrrmfqcfawql/aegis_door
- Tell me the door tx hash and height. I will then replace "written, not deployed" in README.md and BUIDL_SUBMISSION.md with the real receipt, and only then push.
- If step 2 fails, do not edit the realm on chain. Send me the error text.

The main entry link stays the `aegis_attest` page, which is already live.
