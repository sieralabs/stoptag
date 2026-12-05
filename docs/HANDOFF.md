# Handoff: from framework to release candidate

This note is for whoever implements StopTag after the framework stage. It says what exists, what is left, in which order, and the traps found while building the skeleton. Day numbers follow the 12-day plan (Day 1 is 6 December 2026, UTC; submissions close 18 December 2026, 01:00 UTC).

## Done (Day 1 and Day 2)

- **Toolchain.** `gno`, `gnokey`, `gnodev` and `gnoweb` v1.8.1-rc.1, the release onyx-1 runs, plus a `GNOROOT` clone of the same tag. `make toolchain` reproduces it. If Onyx upgrades (check its `UPGRADES.md`), change `GNO_VERSION`, `INSTALLER_SHA256` and `GNO_COMMIT` in `scripts/install-gno.sh`, `GNO_VERSION` in the `Makefile`, and `GNO_VERSION` in `.github/workflows/ci.yml`, together. The installer refuses a `GNOROOT` that is not at `GNO_COMMIT`, and every gno `make` target re-checks offline that the `gno` binary and an unmodified `GNOROOT` match the pin (`make toolchain-check`).
- **Chain.** onyx-1 checked: RPC live, gas price 1 ugnot per 1,000 gas, storage 100 ugnot per byte, `code_submission_policy` inert.
- **Wallets.** `stoptag-admin` (admin + desk, deployer), `stoptag-borrower`, `stoptag-maintainer` and `stoptag-inspector`, funded with 50 GNOT each from the agent faucet. Addresses are in the README.
- **Realm skeleton** in `realm/`:
  - types, codes and limits (`types.gno`);
  - the complete transition table and `nextStatus` (`statemachine.gno`);
  - signer-derived caller identity (`callerOf`), role checks, `GrantRole` and `RevokeRole` (`roles.gno`);
  - every error the realm returns (`errors.gno`);
  - `validLabel`, lookups, the read-only queries, the event schema and the seven lifecycle entry points with final signatures and doc comments (`stoptag.gno`);
  - `Render` for the index, asset pages and not-found (`render.gno`).
- **Tests.** 16 framework tests pass. 17 acceptance, gas and hardening stubs skip, each with its steps and expected errors written out.
- **CI.** `build`, `test`, `fmt` and `audit` run on every pull request.
- **Verified end to end** on a local gnodev chain with gnokey: role grants work, every lifecycle call fails closed with the expected error, and the index and asset pages render. The Onyx deploy was simulated, never broadcast.

`GrantRole` and `RevokeRole` are implemented because they are the role model; everything that changes an asset is not.

## Remaining work, in order

Each step ends with `make check` green. Take each entry point's contract from its doc comment in `stoptag.gno`. Its first two checks are already wired.

| Day | Work | Done when |
| --- | --- | --- |
| 3 | Write the shared commit helper (status, `Rev + 1`, `UpdatedAt` = `time.Now().Unix()`, `UpdatedHeight` = `runtime.ChainHeight()` from `chain/runtime`, bounded `History` append, `chain.Emit(EventTransition, ...)` with the attributes listed in `stoptag.gno`). Implement `Register`, `Issue` and `Return`. | Scenarios 01, 05, 09 and 11 pass. Drop those rows from `TestLifecycleFailsClosed`. |
| 4 | Implement `ReportFault`, `Hold` (from `AVAILABLE`) and `RecordRepair`. | Scenarios 02, 03, 04 and 06 pass. |
| 5 | Implement `ClearRepair` and the second-fault `Hold` (from `REPAIR_RECORDED`, voids `asset.Repair`). | Scenarios 07, 08 and 10 pass. `TestLifecycleFailsClosed` is gone. |
| 6 | Hardening and limits: scenario 12, the three `TestHardening_*` stubs, `TestGas_*`. Tune `MaxAssets`, `MaxStaff` and `MaxHistory` against the measured gas. | All 17 stubs pass. Gas for common and limit-sized inputs is recorded in the PR. |
| 7 | Remove `frameworkNotice` from `render.gno`. Check every page in gnoweb (`make dev`) and every call from the Actions tab and from gnokey. | The README "Honest status" table is updated to match. |
| 8 | Decide the `private` flag (below). Simulate, then deploy to onyx-1 with `stoptag-admin` (README, "Deploy to Onyx"). Wait for `live`. Grant roles; register the real items. | Package path, deploy tx hash, gas and deposit are in the README. |
| 9 | Print QR labels to `.../stoptag:asset/<LABEL>`. Rehearse the full fault-to-reissue flow with the four wallets. | A clean browser shows each page; receipts show every transition. |
| 10 | Feature freeze. Run the tests from a fresh clone. Finalize the README: deployment link, receipts, failed simulation. | Submission checklist ready. |

## Decisions to make

- **`private = true` in `gnomod.toml`, before the first deploy.** A private realm can be re-uploaded to the same path by its creator, so QR labels keep working after a fix. The re-upload overwrites the realm, and it locks a fresh deposit (known bug gnolang/gno#6248). Others can also see that the deployer can replace the code. Without the flag the path is final, and a fix needs a new path and new labels.
- **Who may `Hold`.** Desk only, as the plan says. An inspector who rejects a repair asks the desk to hold the asset again, which voids the repair.
- **License.** None is chosen yet. Add one before submission.

## Traps found while building the skeleton

- **`testing.SetRealm` patches the frame that calls it**, including that frame's `cur`. Call it in the test function that owns `cur`, before the cross-call; a callback defined there (the one passed to `uassert.AbortsWithMessage`) may make the cross-call. Called from a wrapper helper such as `asUser(addr)`, or from inside the callback, it patches the wrong frame, and the call arrives from the test realm instead (`caller must be a user account`).
- **In unit tests an abort does not roll back.** `uassert.AbortsWithMessage` catches the panic with `revive`, which does not discard writes made before the panic. Validate everything first, then write. `TestHardening_RejectedCallsLeaveStateUnchanged` exists to catch violations.
- **Use `AbortsWithMessage` for cross-calls** (`F(cross(cur), ...)`) and `PanicsWithMessage` for plain calls (`StatusOf`). Messages are the `Err*` values in `errors.gno`.
- **Caller identity is `cur.Previous()`.** Do not import `chain/runtime/unsafe` in the realm, and never take the caller's address as an argument.
- **The admin is a constant** (`adminAddress`), and the package path is that address's namespace. To deploy from another key, change all of these together: `module` in `realm/gnomod.toml`, `pkgPath` in `realm/stoptag.gno` (`TestPkgPathMatchesModule` fails until both match), `adminAddress` in `realm/roles.gno`, `PKGPATH` in the `Makefile` (and pass `KEY=<name>` to its Onyx targets), and the `PKG=` lines and package paths in the README. `grep -rn g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq` lists every place.
- **Onyx parks new packages.** After `addpkg`, `vm/qpkgmeta_json` reads `inert` until the approver enables it; ask in the Gno Discord if it stays inert for more than a minute. `maketx run` is restricted to one governance account on Onyx, so script nothing with `run`; use `maketx call`.
- **Gas sizing.** The deploy simulated at 76,055,090 gas with tests (46,122,685 without) and locked 74,185 bytes (about 7.4 GNOT) on a local chain. `GrantRole` used 3.6M to 4.0M gas locally. Simulate before every broadcast.
- **Render runs as a query.** It is capped by the node's query gas (3,000,000,000 by default). Measure `Render` with every list full (`TestGas_LimitSizedInputs`).
- **Keep production imports to the standard library**, or add the path to `ALLOWED_IMPORTS` in `scripts/audit.sh` after confirming it is `live` on onyx-1. Test-only imports (`uassert`, `urequire`, `testutils`) are fine: the chain does not compile test files when it enables a package.
