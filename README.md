<p align="center">
  <img src="docs/assets/banner.png" width="100%" alt="StopTag. A fault blocks checkout until a different inspector clears that exact repair revision. Status chain: AVAILABLE, CHECKED_OUT, HELD, REPAIR_RECORDED, AVAILABLE. An equipment tag labelled AV-TRIPOD-01 is stamped HELD.">
</p>

<h1 align="center">StopTag</h1>

<p align="center">
  <b>A shared-equipment checkout desk on Gno.land that refuses to reissue faulty gear.</b><br>
  A fault at return puts the asset on hold, a maintainer records the repair, and a different authorized inspector must clear that exact repair revision before the desk can issue the asset again.
</p>

<p align="center">
  <a href="https://github.com/sieralabs/stoptag/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/sieralabs/stoptag/ci.yml?branch=main&style=flat-square&label=CI&labelColor=17120d"></a>
  <a href="#run-it-locally"><img alt="Gno toolchain" src="https://img.shields.io/badge/gno-v1.8.x-ef4444?style=flat-square&labelColor=17120d"></a>
  <a href="#live-on-onyx"><img alt="Live on onyx-1" src="https://img.shields.io/badge/live-onyx--1_testnet-3b82f6?style=flat-square&labelColor=17120d"></a>
  <a href="https://dorahacks.io/hackathon/gnome-tavern/detail"><img alt="Built for Gnome Tavern" src="https://img.shields.io/badge/built_for-Gnome_Tavern-22c55e?style=flat-square&labelColor=17120d"></a>
</p>

<p align="center"><sub>
  <a href="#live-on-onyx">Live deployment</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#roles">Roles</a> ·
  <a href="#realm-api">Realm API</a> ·
  <a href="#status-pages">Status pages</a> ·
  <a href="#verification">Verification</a> ·
  <a href="#run-it-locally">Run it locally</a> ·
  <a href="#use-the-realm">Use the realm</a> ·
  <a href="#project-layout">Layout</a>
</sub></p>

---

## Live on Onyx

StopTag is deployed and queryable on the Onyx testnet (`onyx-1`). The implementation in [`realm/stoptag`](realm/stoptag/) is the submission implementation.

| Deployment | Package path | Chain status | Live proof |
| --- | --- | --- | --- |
| Admin deployment | `gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp` | `live`, enabled at height `1684085` | [asset `av-tripod-01`](https://onyx.testnets.gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp:asset/av-tripod-01) |
| Repository module path | `gno.land/r/g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77/stoptag` | `live`, enabled at height `1652486` | [asset `l296510308-s02`](https://onyx.testnets.gno.land/r/g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77/stoptag:asset/l296510308-s02) |
| Final reviewed demo | `gno.land/r/g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77/stoptagdemo96512602` | `live`, enabled at height `1653196` | [asset `l296512602-s02`](https://onyx.testnets.gno.land/r/g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77/stoptagdemo96512602:asset/l296512602-s02) |
| Framework scaffold | `gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptag` | `live`, enabled at height `1658005` | [realm index](https://onyx.testnets.gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptag) |

Onyx packages are immutable after activation. The repository module path was activated during the first live rehearsal; the final reviewed implementation code was then activated at the generated `stoptagdemo96512602` path. Use the admin deployment links for the submission demo. The `g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq` deployment contains the framework scaffold from `realm/`: read-only queries, role queries and `Render` work, while its lifecycle writes intentionally reject because that scaffold is not the submission implementation. All four paths remain publicly queryable. The admin deployment at `gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp` is the same implementation deployed under the admin key with `private = true`, so its creator can re-upload a fix to the same path; it is the canonical deployment for the submission.

Live query results on 2026-12-06:

- Repository module path: `vm/qpkgmeta_json` returned `status: live`, creator `g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77`, height `1652486`.
- `GetAssetStatus("l296510308-s02")` returned `"AVAILABLE"`; `GetAssetRevision("l296510308-s02")` returned `5`.
- The asset status URL returned HTTP 200 after redirecting to `https://onyx.testnets.gno.land:443/r/g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77/stoptag:asset/l296510308-s02`.
- Final reviewed demo asset `l296512602-s02` is `AVAILABLE` at revision `5`, last updated at `2026-12-05T23:23:32Z` in block `1653306`; its page shows repair revision `4`, the maintainer's repair attestation, and the inspector's clearance attestation.
- Framework scaffold path: `vm/qpkgmeta_json` returned `status: live`, creator `g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq`, height `1658005`; deployment transaction `nQxaFtHZdJN20zZm790iVgkNBM1B2ubeLnBy1uaMHq4=` used `78,897,805` gas.
- Framework scaffold query proof: `Labels()` returned an empty list before registration, `RolesOf("g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq")` returned `"admin"`, `Render("")` returned the public index, and the index URL returned HTTP 200 at `https://onyx.testnets.gno.land:443/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptag`.
- Admin deployment (2026-12-07): `vm/qpkgmeta_json` returned `status: live`, creator `g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq`, height `1684085`; deployment transaction `gymhn22OS3AdUHmXP52xi1LTjPP2w9HoyGYNSWEZ3gU=` used `32,932,001` gas and locked a `3,786,400ugnot` deposit.
- Admin deployment E2E: `Initialize` (tx `5VjUAPms5/iCwxSURg+XXDwBjIFkQ68qiSI9mXmRugY=`, `4,618,899` gas), `RegisterAsset("av-tripod-01")` (tx `d4m0MrihOGXSGzf97dJab4vfExpMb0AXHkW9eWLdtk8=`), `IssueAsset` to the borrower (tx `PW22izeHj2fkZ6CZYPdVmTBbgrqhJzpc+xbYT+EvXNo=`), `ReturnAsset` by the borrower (tx `+27ZmCC/c0YZLP0devnuEMNWREG1EXJ6lwQWGEJp0fE=`); the asset ended `AVAILABLE` at revision `3`, and both the index and the asset page returned HTTP 200 at `https://onyx.testnets.gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp`.

Example query:

```sh
RPC=https://rpc.onyx.testnets.gno.land:443
PKG=gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp

gnokey query vm/qeval \
  -data "$PKG.GetAssetStatus(\"av-tripod-01\")" \
  -remote "$RPC"
```
### State migration

The admin deployment uses `private = true`, so its creator can re-upload a
fix to the same path. A re-upload restarts the package globals: it wipes the
asset set, the configured roles, the revision numbers and the transition
history. Export the state **before** any re-upload and restore it after.

**Maintenance window (mandatory).** A snapshot is only valid if nothing
was written after it was exported: an asset issued after the export would
be restored to its older snapshotted status and the accepted checkout
would be lost. Coordinate ALL writers before the final export — admin,
desk, maintainer, inspector and every borrower — drain pending
transactions, and keep writes stopped through the re-upload, the restore
and verification. Resume writes only after verification succeeds. The
restore refuses to run without `--confirm-maintenance`, and it records
the export height in the snapshot so the operator can confirm the export
is the latest one.

```sh
# 1. Stop all writes, drain pending transactions, then export.
python3 scripts/export_state.py --out evidence/state-20261207.json
# 2. Validate the whole restore on a disposable local chain BEFORE re-uploading.
export STOPTAG_KEY_PASSWORD=<redacted>
python3 scripts/restore_state.py evidence/state-20261207.json --dry-run --confirm-maintenance
# 3. Re-upload the fixed package to the same path, wait until it is live.
# 4. Restore for real, then verify before resuming writes.
python3 scripts/restore_state.py evidence/state-20261207.json --confirm-maintenance
```

Those four commands are the normal path when the dry run passes. There
is one expected exception: when a `REPAIR_RECORDED` asset's snapshot
repairer differs from its snapshot maintainer, the pre-re-upload dry run
must stop at the documented repair-attestation refusal. That refusal is
the exit signal for the mismatch case; it does **not** validate the
refused asset or any assets listed after it, and it is not a successful
dry run. Either abort before the re-upload, or plan the manual recovery
below and create two distinct files in advance: a preflight-only copy
and a recovery copy. Keep the original export unchanged as evidence.
Adjust every mismatched `repairer` in the preflight-only copy and run a
second pre-re-upload dry run with it. That copy checks key signing and
the remaining lifecycle calls under the intended final roles; it does
not claim the original attestation can be preserved, and it does not
prove that any replacement repair exists on-chain. Never pass this
preflight-only file to a live restore. If this second dry run does not
pass, abort before the re-upload.

Manual registration cannot happen before the re-upload because the live
package already holds that asset. If the preflight dry run passes and
the operator consciously continues, keep writes stopped, re-upload, run
the real restore once with the original snapshot so it initializes the
package and restores assets until the same expected refusal, and perform
the manual recovery on the re-uploaded package. Only then create or
update the recovery copy from the original export: adjust an asset's
`repairer` (and roles when required below) only after its replacement
repair has actually been attested on-chain. Rerun the restore with that
recovery copy to finish the remaining assets and verify. If that rerun
stops at another repairer mismatch, repeat the same manual recovery for
that asset, update only that asset in the recovery copy after the
on-chain attestation exists, then rerun again; repeat until the restore
completes and verifies successfully.

The operator's keybase must contain the admin key selected by
`--admin-key` (default `stoptag-admin`), and that key's address must
match the snapshot admin. If any snapshot asset is `REPAIR_RECORDED`,
the keybase must also contain the maintainer key selected by
`--maintainer-key` (default `stoptag-maintainer`), and that key's
address must match the snapshot maintainer. `STOPTAG_KEY_PASSWORD` only
unlocks those keys; it does not provide or select them. The restore
checks the required keys and addresses before starting even the dry-run
chain. It then signs an offline dummy transaction with each required key
(and broadcasts nothing) so a wrong `STOPTAG_KEY_PASSWORD` is also found
before the live package is re-uploaded and its state is wiped.

`export_state.py` is read-only (only `vm/qeval` queries, plus one
`/status` read for the export height) and writes a JSON snapshot of the
roles and every asset (status, borrower, fault/repair info, revision and
history). Each asset is read with a revision-checked protocol (revision,
page, status, revision again); the page is accepted only when both
revision reads match, so the borrower and the status always come from
one committed state. A mismatch is retried, and if the state keeps
moving the export fails without writing a snapshot. A snapshot is also
validated before it is written (a `CHECKED_OUT` asset must have a
borrower, a `HELD` or `REPAIR_RECORDED` asset must have a fault code, a
`REPAIR_RECORDED` asset must have a repairer).

`restore_state.py` re-applies the roles and re-registers every asset,
driving each one back to its snapshotted status: `AVAILABLE` needs
nothing more, `CHECKED_OUT` is re-issued to the recorded borrower,
`HELD` is re-held with the recorded fault code (or `1` when none was
recorded), and `REPAIR_RECORDED` is re-held and re-repaired with the
recorded codes. It checks each asset's live status before registering
it, so re-running the same snapshot skips assets that are already at
their target status instead of failing on the asset cap. A rerun also
verifies the borrower of an existing `CHECKED_OUT` asset, and when the
target is `REPAIR_RECORDED` but a previous run stopped at `HELD`, it
resumes by recording the repair from the snapshot at the current live
revision, but only when the live hold's fault code matches the snapshot;
a different fault code means the hold may not belong to this migration
and the rerun refuses it. `--dry-run` executes the whole restore on a
disposable local `gnodev` chain under the exact target package path
(stateful: each step sees the previous step's state) and broadcasts
nothing to Onyx; per-call simulation cannot validate dependent calls,
so it is not used.

Two safety rules the restore enforces:

- **Staging desk.** While the restore runs, the desk role is held by the
  admin (a staging desk controlled by the migration operator). Assets
  are registered and driven to their target statuses with the staging
  desk, so the operational desk cannot issue an asset while its hold or
  repair is being restored. In deployments where admin and desk use the
  same signer (including the documented live deployment), this staging
  step adds no isolation: that signer still has desk authority, so the
  operator freeze is the only write isolation. Use distinct admin and
  desk keys when staging isolation is required. The snapshotted
  operational desk is installed with `ConfigureRoles` only after every
  asset is restored, and cleanup
  tries to put it back even if the restore fails midway. That cleanup is
  not a correctness guarantee: if registration succeeds but a later
  `PlaceHold` or `RecordRepair` fails, the operational desk can be
  reinstalled while that asset is still `AVAILABLE` or only `HELD`. A
  failed restore is therefore still inside the maintenance window. Keep
  ALL writes stopped, inspect the restore summary and live asset state,
  finish the rerun or manual recovery below (or re-upload and start
  again), and resume writes only after a verification pass.
- **Repair attestation.** A `REPAIR_RECORDED` asset is only restored
  automatically when the snapshot's repairer is the snapshot's
  maintainer, so the repair is reattested under the same identity. If
  role rotation made them different (for example the original repairer
  is now the inspector), the restore refuses that asset before
  registering it. No pending repair exists at that point, so `ClearRepair`
  is not the first recovery step, and rerunning the unchanged snapshot
  refuses at the same point by design. Recover explicitly while writes
  remain stopped:

  1. Copy the exported snapshot to the recovery input file. Keep this
     file separate from the preflight-only copy, and keep the original
     export unchanged as evidence.
  2. Choose a temporary inspector `X` who is neither the original
     repairer `M` nor the snapshot maintainer `N`, and use the admin key
     to `ConfigureRoles` with desk set to the admin, maintainer set to
     the snapshot maintainer `N`, and inspector set to `X`. This is how
     the maintainer role is established for the manual repair: `N` signs
     the repair, not `M`.
  3. Register the refused asset with the admin key. Query its revision
     (it starts at `1`), place the hold with the snapshot fault code
     using the staged desk (the admin while desk=admin), query the new
     revision, then record the repair with the snapshot repair code
     using maintainer key `N`. Use the normal `gnokey maketx call` form
     from "Use the realm" and the exact current revision for each write.
  4. If `X` may remain the inspector, update the recovery input's
     `roles.inspector` to `X` and its asset `repairer` to `N`, because
     the new chain contains a new attestation by `N`. Rerun the restore
     with that recovery input: the asset is already at its target
     status, the remaining assets are restored, the adjusted roles are
     installed, and verification checks that intended final state. The
     final inspector deliberately differs from the original export.
  5. If the original inspector `M` must remain, use temporary inspector
     `X` to clear the temporary repair at its exact repair revision,
     place a fresh hold, and have `N` record a new repair only when `N`
     actually attests that repair. Update the recovery input's asset
     `repairer` to `N` (and `repair_code` if the new repair differs),
     then rerun the restore with that recovery input to finish the
     remaining assets, reinstall the snapshot roles, and verify. This is
     a new repair attested by `N`, not preservation of `M`'s historical
     attestation; the unchanged export is the evidence of the old one.

Honest limitation: a restore recovers the asset set, the roles and the
current statuses, but **not** the revision numbers (a freshly registered
asset starts at revision `1`) and **not** the transition history (the new
package starts with an empty history). The snapshot keeps the old revisions
and history as evidence; they are not restorable on-chain.

Clients must discard every pre-migration lifecycle action, including
cached unsigned transaction templates and signed-but-unbroadcast
transactions. Draining pending transactions does not invalidate a cached
action. Because restored assets can reuse old revision numbers at the
same package path, such an action can still be accepted when its signer's
account sequence remains valid. After verification, clients must build
fresh transactions from the verified post-restore state instead of
reusing pre-migration actions.

---

## How it works

```mermaid
stateDiagram-v2
    direction LR
    [*] --> AVAILABLE: RegisterAsset
    AVAILABLE --> CHECKED_OUT: IssueAsset
    CHECKED_OUT --> AVAILABLE: ReturnAsset without fault
    CHECKED_OUT --> HELD: ReturnAsset with fault
    AVAILABLE --> HELD: PlaceHold
    HELD --> REPAIR_RECORDED: RecordRepair
    REPAIR_RECORDED --> HELD: ReportFault
    REPAIR_RECORDED --> AVAILABLE: ClearRepair exact revision
```

The central rule is simple: a fault blocks reissue until a **different authorized inspector** clears the **exact repair revision**. `IssueAsset` accepts only `AVAILABLE` assets, so checkout is rejected both in `HELD` and in `REPAIR_RECORDED`.

Revisions make replayed or stale lifecycle transactions fail closed:

1. Registration starts at revision `1`.
2. Every accepted asset transition increments the revision.
3. `IssueAsset`, `ReturnAsset`, `PlaceHold`, `ReportFault` and `RecordRepair` name the revision their signer saw.
4. A mismatched revision is rejected as stale.
5. `RecordRepair` creates a repair revision.
6. `ClearRepair` must name that exact repair revision.
7. A new fault invalidates the pending repair and its clearance.

`Initialize`, `ConfigureRoles` and `RegisterAsset` do not take a revision. Role rotation is protected by the admin check, not by stale-revision detection.

Every state-changing public function is a crossing function and requires a direct user call. A call relayed through another realm is rejected. Every accepted transition appends a bounded history entry and emits `StopTagTransition`.

---

## Roles

The live implementation uses one signer address for each operational role. The admin is the address namespace owner that initializes the realm; the other roles are set at initialization and can be rotated later with `ConfigureRoles`.

| Role | Live signer | Can |
| --- | --- | --- |
| admin | `g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq` | initialize the realm, configure roles, register assets |
| desk | `g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq` | issue available assets, place assets on hold |
| maintainer | `g1p7p9u0rwqq9wa2sj24p2let53enzeeqljrw8f5` | record repairs, report follow-up faults |
| inspector | `g15dy5znymt7pz3qf3w7vhjrtng0lkyy4phumgs2` | clear exact repair revisions |
| borrower | assigned per issue, for example `g1pfjj5w3jeafx2succp6zregq7mccs86e4w7uqs` | return the asset and report the fault code at return |

The signer who recorded a repair cannot clear it, even if that signer is temporarily assigned the inspector role. This separation is enforced on chain.

---

## Realm API

Implementation module: `gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp` in [`realm/stoptag/gnomod.toml`](realm/stoptag/gnomod.toml).

### Administrative writes

| Function | Signer | Effect |
| --- | --- | --- |
| `Initialize(cur realm, deskAddr, maintainerAddr, inspectorAddr address)` | namespace owner | initializes the four operational roles once |
| `ConfigureRoles(cur realm, deskAddr, maintainerAddr, inspectorAddr address)` | admin | rotates desk, maintainer and inspector |
| `RegisterAsset(cur realm, assetID string)` | admin | creates an `AVAILABLE` asset at revision `1` |

### Lifecycle writes

| Function | Signer | Guard |
| --- | --- | --- |
| `IssueAsset(cur realm, assetID string, borrower address, expectedRevision int)` | desk | asset exists, revision matches, status is `AVAILABLE`, borrower address is valid |
| `ReturnAsset(cur realm, assetID string, expectedRevision int, faultCode int)` | recorded borrower | asset is `CHECKED_OUT`; nonzero fault code is valid before any state write |
| `PlaceHold(cur realm, assetID string, expectedRevision int, faultCode int)` | desk | asset is `AVAILABLE`; fault code is valid |
| `ReportFault(cur realm, assetID string, expectedRevision int, faultCode int)` | desk or maintainer | asset is `HELD` or `REPAIR_RECORDED`; invalidates pending repair state |
| `RecordRepair(cur realm, assetID string, expectedRevision int, repairCode int)` | maintainer | asset is `HELD`; repair code is valid |
| `ClearRepair(cur realm, assetID string, repairRevision int)` | inspector | exact pending repair revision; repairer cannot self-clear |

### Read-only queries

| Function | Result |
| --- | --- |
| `GetAssetStatus(assetID string) string` | `AVAILABLE`, `CHECKED_OUT`, `HELD`, `REPAIR_RECORDED`, or `unregistered` |
| `GetAssetRevision(assetID string) int` | current revision, or `0` for an unregistered asset |
| `Render(path string) string` | walletless Markdown index and asset status pages |

### Inputs and limits

- Asset IDs: 3–24 characters of ASCII letters, digits and `-`; they cannot begin or end with `-`.
- Fault and repair codes: integers from `1` through `99`; `0` means no fault at return.
- Assets: at most `32` per deployment.
- History: the latest `8` transitions per asset.
- Stored data: asset ID, status, revision, borrower while checked out, numeric fault/repair codes, signer addresses, block heights, timestamps, and bounded transitions. Asset IDs are stored and shown on public status pages. Do not put personal names, serial numbers, or incident details in an asset ID.

---

## Status pages

`Render` is read-only and walletless. It supports:

| Path | Page |
| --- | --- |
| `""` or `/` | asset index, status links and configured roles |
| `asset/<asset-id>` | one asset's current state, attestations and recent transitions |
| anything else | a fixed unknown-path message; path input is not echoed |

QR labels can point directly to an asset page. Admin deployment example:

<https://onyx.testnets.gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp:asset/av-tripod-01>

The index generates status links using the actual deployed package path, so generated demo deployments do not link back to the source module path.

---

## Verification

### Local suite

Command from `realm/stoptag`:

```sh
gno test . -v -print-runtime-metrics
gno lint .
```

Result: **12/12 scenario tests pass** and lint is clean. The scenarios cover:

1. normal issue and return;
2. fault return holds the asset;
3. `REPAIR_RECORDED` still blocks issue;
4. non-borrower return rejection;
5. unauthorized repair rejection;
6. unauthorized clearance rejection;
7. same-signer clearance rejection;
8. stale issue rejection;
9. second fault invalidating pending clearance;
10. double-issue rejection;
11. bounded history and asset cap;
12. render output and direct-user enforcement.

Harness gas measurements range from `1,790,475` to `12,758,870`, depending on scenario size. Full output: [`evidence/local-gno-test.log`](evidence/local-gno-test.log).

### Live Onyx suite

The final live run used the final reviewed deployment plus a separate disposable capacity deployment, so the demo deployment remained below the asset cap.

- Result: **104/104 transaction or simulation steps passed**.
- State/render assertions: **10/10 passed**.
- Scenarios: all 12 passed live.
- Target deployment gas used: `19,799,131` at height `1653196`.
- Target initialization gas used: `4,662,058` at height `1653207`.
- Live operation gas ranges: register `3,296,437–12,945,899`; issue `4,476,948–5,016,031`; return `4,045,888–4,585,122`; hold `4,315,218–5,736,857`; repair `4,411,516–5,735,964`; clearance `4,442,162–5,588,132`.

Full transaction and assertion evidence: [`evidence/onyx-e2e-1796512602.json`](evidence/onyx-e2e-1796512602.json).

Expected negative paths were simulated and matched their exact realm errors before broadcast. Positive paths were broadcast and confirmed on chain. Browser verification confirmed that the final index links and asset QR page render publicly without a wallet.

---

## Run it locally

Requirements: Linux or macOS, `curl`, `git`, `make`, `jq`, and a Gno toolchain compatible with onyx-1. The repository pins its CI toolchain in [`scripts/install-gno.sh`](scripts/install-gno.sh).

```sh
git clone https://github.com/sieralabs/stoptag.git
cd stoptag

make toolchain
export GNOROOT="$HOME/.gno/src/gno-v1.8.1-rc.1"
export PATH="$HOME/.gno/bin:$PATH"

make check
```

`make check` formats, lints and tests both the framework scaffold in `realm/` and the submission implementation in `realm/stoptag/`.

To test only the submission implementation:

```sh
(cd realm/stoptag && gno test . -v -print-runtime-metrics && gno lint .)
```

To run a local chain with the submission implementation from the repository root:

```sh
gnodev local ./realm/stoptag
```

Then use gnoweb or `gnokey` against the local chain. The realm must be initialized once before assets can be registered.

---

## Use the realm

The examples below use the admin deployment. Replace the package path, asset ID, borrower and key names for another deployment.

```sh
RPC=https://rpc.onyx.testnets.gno.land:443
CHAIN=onyx-1
PKG=gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp

# Read status without a wallet.
gnokey query vm/qeval \
  -data "$PKG.GetAssetStatus(\"av-tripod-01\")" \
  -remote "$RPC"

# Read the walletless Markdown status page.
gnokey query vm/qeval \
  -data "$PKG.Render(\"asset/av-tripod-01\")" \
  -remote "$RPC"
```

A new deployment follows this sequence:

```sh
# Once, from the namespace owner key:
gnokey maketx call -pkgpath "$PKG" -func Initialize \
  -args <desk-address> -args <maintainer-address> -args <inspector-address> \
  -gas-fee 35000ugnot -gas-wanted 35000000 -max-deposit 1500000ugnot \
  -chainid "$CHAIN" -remote "$RPC" <admin-key>

# Admin registers an asset:
gnokey maketx call -pkgpath "$PKG" -func RegisterAsset \
  -args AV-TRIPOD-01 \
  -gas-fee 30000ugnot -gas-wanted 30000000 -max-deposit 1500000ugnot \
  -chainid "$CHAIN" -remote "$RPC" <admin-key>

# Desk issues it at the current revision:
gnokey maketx call -pkgpath "$PKG" -func IssueAsset \
  -args AV-TRIPOD-01 -args <borrower-address> -args 1 \
  -gas-fee 30000ugnot -gas-wanted 30000000 -max-deposit 1500000ugnot \
  -chainid "$CHAIN" -remote "$RPC" <desk-key>
```

Always query the current revision immediately before a write and simulate first. Onyx uses an inert package submission policy: after `addpkg`, a new package is parked until a package approver enables it. Query `vm/qpkgmeta_json` until its status is `live` before calling it.

For repeatable live evidence, [`scripts/e2e_onyx.py`](scripts/e2e_onyx.py) deploys generated disposable package paths, initializes the test roles, exercises all 12 scenarios, and writes JSON evidence. It expects the test keybase described in the script and never stores key material in the repository.

---

## Project layout

| Path | Purpose |
| --- | --- |
| [`realm/stoptag/`](realm/stoptag/) | submission implementation, unit scenarios and module metadata |
| [`realm/`](realm/) | framework scaffold with explicit transition types and acceptance-test specifications; deployed separately as the scaffold path above, but not the submission implementation |
| [`scripts/e2e_onyx.py`](scripts/e2e_onyx.py) | live Onyx deployment and scenario harness |
| [`scripts/install-gno.sh`](scripts/install-gno.sh) | pinned toolchain installer used by CI |
| [`evidence/`](evidence/) | local test log and live Onyx transaction evidence |
| [`docs/BUILD-PLAN.md`](docs/BUILD-PLAN.md) | original build plan and acceptance criteria |
| [`docs/HANDOFF.md`](docs/HANDOFF.md) | framework-stage implementation notes and operational caveats |

---

## Design constraints

- Bounded fixed-size fields and numeric action codes keep storage and render output predictable.
- A small asset cap and short per-asset history bound storage growth.
- Authorization is signer-derived; no caller address is accepted as a writable identity argument.
- Stale revisions fail closed.
- Invalid inputs are validated before state writes.
- Read-only rendering requires no wallet and exposes only public operational state.
