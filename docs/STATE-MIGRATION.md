# State Migration & Re-upload Procedure

> Operational runbook for upgrading the mutable `private = true` admin deployment (`gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp`) on `onyx-1`. Back to [README](../README.md).

The admin deployment uses `private = true`, so its creator can re-upload a fix to the same path. A re-upload restarts the package globals: it wipes the asset set, the configured roles, the revision numbers, and the transition history. Export the state **before** any re-upload and restore it after.

---

## Maintenance Window (Mandatory)

A snapshot is only valid if nothing was written after it was exported: an asset issued after the export would be restored to its older snapshotted status and the accepted checkout would be lost.

1. Coordinate **all** writers before the final export — admin, desk, maintainer, inspector, and every borrower.
2. Drain pending transactions and keep writes stopped through the re-upload, the restore, and post-restore verification.
3. Resume writes only after verification succeeds.

`scripts/restore_state.py` refuses to run without `--confirm-maintenance`, and records the export height in the snapshot so the operator can confirm the export is the latest one.

```sh
# 1. Stop all writes, drain pending transactions, then export.
python3 scripts/export_state.py --out evidence/state-20261207.json

# 2. Validate the whole restore on a disposable local chain BEFORE re-uploading.
export STOPTAG_KEY_PASSWORD=<redacted>
python3 scripts/restore_state.py evidence/state-20261207.json --dry-run --confirm-maintenance

# 3. Re-upload the fixed package to the same path and wait until it is live.

# 4. Restore for real, then verify before resuming writes.
python3 scripts/restore_state.py evidence/state-20261207.json --confirm-maintenance
```

---

## Preflight & Key Checks

Those four commands are the normal path when the dry run passes. There is one expected exception: when a `REPAIR_RECORDED` asset's snapshot `repairer` differs from its snapshot `maintainer`, the pre-re-upload dry run stops at the documented repair-attestation refusal. That refusal is the exit signal for the mismatch case; it does **not** validate the refused asset or any assets listed after it, and it is not a successful dry run.

Either abort before the re-upload, or plan the manual recovery below and create two distinct files in advance: a **preflight-only copy** and a **recovery copy** (keeping the original export unchanged as evidence):

- Adjust every mismatched `repairer` in the preflight-only copy and run a second pre-re-upload dry run with it. That copy checks key signing and the remaining lifecycle calls under the intended final roles; it does not claim the original attestation can be preserved, and it does not prove that any replacement repair exists on-chain. **Never pass this preflight-only file to a live restore.** If this second dry run does not pass, abort before the re-upload.
- Manual registration cannot happen before the re-upload because the live package already holds that asset. If the preflight dry run passes and the operator consciously continues, keep writes stopped, re-upload, run the real restore once with the original snapshot so it initializes the package and restores assets until the same expected refusal, and perform the manual recovery on the re-uploaded package.
- Only then create or update the recovery copy from the original export: adjust an asset's `repairer` (and roles when required below) only after its replacement repair has actually been attested on-chain. Rerun the restore with that recovery copy to finish the remaining assets and verify. Repeat if another repairer mismatch is reached.

The operator's keybase must contain the admin key selected by `--admin-key` (default `stoptag-admin`), and that key's address must match the snapshot admin. If any snapshot asset is `REPAIR_RECORDED`, the keybase must also contain the maintainer key selected by `--maintainer-key` (default `stoptag-maintainer`), and that key's address must match the snapshot maintainer. `STOPTAG_KEY_PASSWORD` only unlocks those keys; it does not provide or select them.

Before starting even the dry-run chain, `restore_state.py` checks the required keys and addresses, then signs an offline dummy transaction with each required key (broadcasting nothing) so a wrong `STOPTAG_KEY_PASSWORD` is caught before the live package is re-uploaded and wiped.

---

## Export & Restore Mechanics

- **`scripts/export_state.py`** is read-only (`vm/qeval` queries plus one `/status` read for the export height) and writes a JSON snapshot of the roles and every asset (status, borrower, fault/repair info, revision, and history). Each asset is read with a revision-checked protocol (revision, page, status, revision again); the page is accepted only when both revision reads match so borrower and status always come from one committed state. A mismatch is retried, and if state keeps moving the export fails without writing a snapshot. Snapshots are validated before write (`CHECKED_OUT` requires a borrower; `HELD` or `REPAIR_RECORDED` requires a fault code; `REPAIR_RECORDED` requires a repairer).
- **`scripts/restore_state.py`** re-applies roles and re-registers every asset, driving each one back to its snapshotted status:
  - `AVAILABLE`: nothing more needed after registration.
  - `CHECKED_OUT`: re-issued to the recorded borrower.
  - `HELD`: re-held with the recorded fault code (or `1` when none was recorded).
  - `REPAIR_RECORDED`: re-held and re-repaired with the recorded codes.
- Re-running the same snapshot checks each asset's live status before registering it, skipping assets already at their target status instead of hitting the asset cap. A rerun verifies the borrower of an existing `CHECKED_OUT` asset, and if a previous run stopped at `HELD` for a `REPAIR_RECORDED` target, resumes by recording the repair at the current live revision — only when the live hold's fault code matches the snapshot.
- `--dry-run` executes the entire restore on a disposable local `gnodev` chain under the exact target package path (stateful across steps) and broadcasts nothing to Onyx.

---

## Safety Rules Enforced by Restore

### 1. Staging Desk

While the restore runs, the desk role is held by the admin (a staging desk controlled by the migration operator). Assets are registered and driven to their target statuses with the staging desk so the operational desk cannot issue an asset while its hold or repair is being restored.

In deployments where admin and desk use the same signer (including the documented live deployment), this staging step adds no isolation: that signer still has desk authority, so the operator freeze is the only write isolation. Use distinct admin and desk keys when staging isolation is required.

The snapshotted operational desk is installed with `ConfigureRoles` only after every asset is restored, and cleanup tries to put it back even if the restore fails midway. That cleanup is not a correctness guarantee: if registration succeeds but a later `PlaceHold` or `RecordRepair` fails, the operational desk can be reinstalled while that asset is still `AVAILABLE` or only `HELD`. A failed restore is therefore still inside the maintenance window — keep **all** writes stopped, inspect the restore summary and live asset state, finish the rerun or manual recovery below (or re-upload and start again), and resume writes only after verification passes.

### 2. Repair Attestation Mismatch Recovery

A `REPAIR_RECORDED` asset is only restored automatically when the snapshot's `repairer` equals the snapshot's `maintainer`, so the repair is reattested under the same identity. If role rotation made them different (for example, the original repairer is now the inspector), the restore refuses that asset before registering it. Recover explicitly while writes remain stopped:

1. Copy the exported snapshot to the recovery input file (separate from the preflight-only copy, keeping the original export unchanged as evidence).
2. Choose a temporary inspector `X` who is neither the original repairer `M` nor the snapshot maintainer `N`, and use the admin key to call `ConfigureRoles` with desk set to the admin, maintainer set to `N`, and inspector set to `X`.
3. Register the refused asset with the admin key. Query its revision (starts at `1`), place the hold with the snapshot fault code using the staged desk, query the new revision, then record the repair with the snapshot repair code using maintainer key `N` (passing exact current revision for each write).
4. If `X` may remain the inspector, update the recovery input's `roles.inspector` to `X` and the asset's `repairer` to `N`, then rerun the restore with that recovery input.
5. If the original inspector `M` must remain, use temporary inspector `X` to clear the temporary repair at its exact repair revision, place a fresh hold, and have `N` record a new repair only when `N` actually attests that repair. Update the recovery input's asset `repairer` to `N` (and `repair_code` if changed), then rerun the restore to finish remaining assets, reinstall the snapshot roles, and verify.

---

## Limitations & Client Invalidation

- **Honest limitation:** A restore recovers the asset set, the roles, and the current statuses, but **not** the revision numbers (a freshly registered asset starts at revision `1`) and **not** the transition history (the new package starts with an empty history). The exported snapshot preserves the prior revisions and history as evidence.
- **Client action invalidation:** Clients must discard every pre-migration lifecycle action, including cached unsigned transaction templates and signed-but-unbroadcast transactions. Draining pending transactions does not invalidate a cached action: because restored assets reuse low revision numbers at the same package path, an old signed transaction can still be accepted if its signer's account sequence remains valid. After verification, clients must build fresh transactions from the verified post-restore state.
