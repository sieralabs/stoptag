<p align="center">
  <img src="docs/assets/banner.png" width="100%" alt="StopTag. A fault blocks checkout until a different inspector clears that exact repair revision. Status chain: AVAILABLE, CHECKED_OUT, HELD, REPAIR_RECORDED, AVAILABLE. An equipment tag labelled AV-TRIPOD-01 is stamped HELD.">
</p>

<h1 align="center">StopTag</h1>

<p align="center">
  <b>A shared-equipment checkout desk on Gno.land that refuses to reissue faulty gear.</b><br>
  A borrower reports a fault at return, a maintainer records the repair, and a different, authorized inspector clears that exact repair revision. Until then the realm rejects checkout, whichever client sends the transaction. Each asset has a walletless status page that shows its status, when it changed and who signed it.
</p>

<p align="center">
  <a href="https://github.com/sieralabs/stoptag/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/sieralabs/stoptag/ci.yml?branch=main&style=flat-square&label=CI&labelColor=17120d"></a>
  <a href="#toolchain"><img alt="Gno toolchain v1.8.1-rc.1" src="https://img.shields.io/badge/gno-v1.8.1--rc.1-ef4444?style=flat-square&labelColor=17120d"></a>
  <a href="#onyx-testnet"><img alt="Target network onyx-1" src="https://img.shields.io/badge/target-onyx--1_testnet-3b82f6?style=flat-square&labelColor=17120d"></a>
  <a href="#honest-status"><img alt="Stage: framework" src="https://img.shields.io/badge/stage-framework-eab308?style=flat-square&labelColor=17120d"></a>
  <a href="https://dorahacks.io/hackathon/gnome-tavern/detail"><img alt="Built for Gnome Tavern" src="https://img.shields.io/badge/built_for-Gnome_Tavern-22c55e?style=flat-square&labelColor=17120d"></a>
</p>

<p align="center"><sub>
  <a href="#honest-status">Status</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#roles">Roles</a> ·
  <a href="#realm-api">Realm API</a> ·
  <a href="#status-pages">Status pages</a> ·
  <a href="#run-it-locally">Run it locally</a> ·
  <a href="#onyx-testnet">Onyx testnet</a> ·
  <a href="#deploy-to-onyx">Deploy</a> ·
  <a href="#tests">Tests</a> ·
  <a href="#project-layout">Layout</a> ·
  <a href="docs/HANDOFF.md">Handoff</a>
</sub></p>

---

## Honest status

This repository is the **framework stage**: the realm compiles, its rules are written down as code and tests, and its lifecycle entry points exist with their final signatures. They do not move assets yet. 🟢 done · 🟡 declared, rejects every call · ⚪ not started.

| Component | State | In one line |
| --- | --- | --- |
| Types, limits and codes | 🟢 **Implemented** | `Asset`, `AssetStatus`, `Role`, `RepairRevision`, `Transition`, fault and repair codes, caps in [`types.gno`](realm/types.gno). |
| State machine | 🟢 **Implemented, tested** | The full transition table in [`statemachine.gno`](realm/statemachine.gno), checked pair by pair. |
| Caller identity and role checks | 🟢 **Implemented, tested** | Signer-derived, direct user calls only; relayed realm calls are rejected. |
| `GrantRole`, `RevokeRole` | 🟢 **Implemented, tested** | Admin-only. `GrantRole` was also exercised end to end through `gnokey` on a local `gnodev` chain. |
| `Register`, `Issue`, `Return`, `ReportFault`, `Hold`, `RecordRepair`, `ClearRepair` | 🟡 **Declared, fail closed** | Each runs its caller and role checks, then rejects with `stoptag: not implemented yet`. |
| Read-only queries | 🟢 **Implemented** | `StatusOf`, `RevisionOf`, `Labels`, `RolesOf`, no wallet needed. |
| `Render` | 🟢 **Implemented for current state** | Index, per-asset status page and not-found page. |
| Framework tests | 🟢 **16 passing** | [`framework_test.gno`](realm/framework_test.gno). |
| Acceptance tests | 🟡 **17 named stubs, skipped** | 12 required scenarios, 2 gas measurements, 3 hardening checks in [`acceptance_test.gno`](realm/acceptance_test.gno). |
| Role wallets on onyx-1 | 🟢 **4 funded** | 50 GNOT each from the Onyx agent faucet, balances confirmed on chain. |
| Onyx deployment | ⚪ **Not deployed** | The deploy was simulated only; the release candidate ships on Day 8. |
| QR labels, demo video | ⚪ **Not started** | Days 9 and 11 of the plan in [docs/HANDOFF.md](docs/HANDOFF.md). |

---

## How it works

The rules below are fixed in code: the transition table, the role checks and the contract in each entry point's doc comment. Applying them to assets is the next stage of the build.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> AVAILABLE: Register (admin)
    AVAILABLE --> CHECKED_OUT: Issue (desk)
    CHECKED_OUT --> AVAILABLE: Return (borrower)
    CHECKED_OUT --> HELD: ReportFault (borrower)
    AVAILABLE --> HELD: Hold (desk)
    HELD --> REPAIR_RECORDED: RecordRepair (maintainer)
    REPAIR_RECORDED --> HELD: Hold (desk) voids the repair
    REPAIR_RECORDED --> AVAILABLE: ClearRepair (another inspector)
```

| Action | From → to | Who may sign |
| --- | --- | --- |
| `Register` | none → `AVAILABLE` | admin |
| `Issue` | `AVAILABLE` → `CHECKED_OUT` | desk |
| `Return` | `CHECKED_OUT` → `AVAILABLE` | the recorded borrower |
| `ReportFault` | `CHECKED_OUT` → `HELD` | the recorded borrower |
| `Hold` | `AVAILABLE` → `HELD`, `REPAIR_RECORDED` → `HELD` | desk |
| `RecordRepair` | `HELD` → `REPAIR_RECORDED` | maintainer |
| `ClearRepair` | `REPAIR_RECORDED` → `AVAILABLE` | inspector who did not record that repair |

Any other pair of action and status is rejected. `Issue` is allowed only from `AVAILABLE`, so checkout is refused in both hold states and while the asset is already out.

**Revisions.** Every asset carries a revision: 1 at registration, plus one on every accepted transition. Each write names the revision its signer saw and is rejected as stale otherwise, so an old or replayed transaction cannot act on a newer state. `RecordRepair` creates a repair revision, `ClearRepair` must name it exactly, and a new fault (`Hold`) bumps the revision, so a clearance aimed at the voided repair fails.

**Check order.** When implemented, each entry point checks caller, role, input, asset, borrower, revision, transition and the same-signer rule, in that order, and writes nothing until every check passes. The full contract is the doc comment of each function in [`stoptag.gno`](realm/stoptag.gno).

---

## Roles

| Role | Held by | Can |
| --- | --- | --- |
| admin | `adminAddress`, fixed in [`roles.gno`](realm/roles.gno): the `stoptag-admin` wallet, which also owns the realm's namespace | register assets, grant and revoke staff roles |
| desk | granted by the admin (the admin can also be desk) | issue available assets, put assets on hold |
| maintainer | granted by the admin | record the repair of a held asset |
| inspector | granted by the admin | clear a recorded repair revision |
| borrower | whoever the desk issued the asset to | return the asset, or report a fault at return |

- Roles come from the signer: `cur.Previous().Address()` on a direct user call. A call relayed by another realm is rejected (`stoptag: caller must be a user account, not a realm`), and no function takes the caller's address as an argument.
- One address may hold several roles. The signer who recorded a repair still cannot clear it, even with the inspector role.
- Address arguments are stored in canonical lowercase bech32, so the all-uppercase spelling of an address grants or revokes the same signer.
- At most `MaxStaff` (16) addresses hold staff roles.

---

## Realm API

Package path: `gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptag`. Every write is a crossing function, callable with `gnokey maketx call` or from the gnoweb Actions tab. The seven lifecycle writes return the asset's new revision; `GrantRole` and `RevokeRole` return nothing.

| Function | Signer | State today |
| --- | --- | --- |
| `GrantRole(addr address, role string)` | admin | 🟢 works; `role` is `desk`, `maintainer` or `inspector` |
| `RevokeRole(addr address, role string)` | admin | 🟢 works |
| `Register(label string) uint64` | admin | 🟡 rejects after the admin check |
| `Issue(label string, rev uint64, borrower address) uint64` | desk | 🟡 rejects after the desk check |
| `Return(label string, rev uint64) uint64` | borrower | 🟡 rejects after the caller check |
| `ReportFault(label string, rev uint64, fault string) uint64` | borrower | 🟡 rejects after the caller check |
| `Hold(label string, rev uint64, fault string) uint64` | desk | 🟡 rejects after the desk check |
| `RecordRepair(label string, rev uint64, repair string) uint64` | maintainer | 🟡 rejects after the maintainer check |
| `ClearRepair(label string, repairRev uint64) uint64` | inspector | 🟡 rejects after the inspector check |

Read-only, through `vm/qeval` with no transaction: `StatusOf(label)`, `RevisionOf(label)`, `Labels()`, `RolesOf(addr)`.

| Input | Accepted values |
| --- | --- |
| `label` | 3 to 24 characters of `A-Z`, `0-9` and `-`, not starting or ending with `-`, e.g. `AV-TRIPOD-01` |
| `fault` | `not-working`, `damaged`, `missing-part`, `other` |
| `repair` | `fixed`, `part-replaced`, `no-fault-found` |

Limits: `MaxAssets` 16, `MaxStaff` 16, `MaxHistory` 16 transitions kept per asset. Each accepted transition will emit one `StopTagTransition` event with `asset`, `rev`, `action`, `from`, `to`, `by` and `code`, so a transaction receipt identifies the asset, its new revision and the transition.

---

## Status pages

`Render` serves three pages, read-only and walletless through gnoweb or `vm/qrender`:

| Path | Page |
| --- | --- |
| `""` | index: every asset with status, checkout state, revision and last update; the staff and their roles; the rules |
| `asset/<LABEL>` | one asset: status, revision, block time and height of the last change, borrower, fault, pending repair, last clearance (who recorded it, who cleared it, when), and the most recent transitions with their signers |
| anything else | not found; unvalidated input is never echoed |

After the Day 8 deploy, an asset's QR label will point to `https://onyx.testnets.gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptag:asset/<LABEL>`.

**What is stored.** A public desk label, the status, the revision, the borrower's address while the asset is out, fixed fault and repair codes, signer addresses with block times and heights, and the staff addresses with their roles. No serial numbers, personal names or freeform reports.

---

## Run it locally

<a id="toolchain"></a>Requirements: Linux or macOS, `curl`, `git`, `make`, `jq`. The toolchain is pinned to **v1.8.1-rc.1**, the release onyx-1 runs.

```sh
make toolchain                      # gno, gnokey, gnodev, gnoweb + GNOROOT (scripts/install-gno.sh)
export GNOROOT="$HOME/.gno/src/gno-v1.8.1-rc.1" PATH="$HOME/.gno/bin:$PATH"

make check                          # fmt-check, lint, test, audit: what CI runs
make test                           # 16 PASS, 17 SKIP (acceptance stubs) today
```

The release binaries do not embed the standard library, so `gno test`, `gno lint` and `gnodev` need `GNOROOT` pointing at the source tree of the same tag; `make toolchain` clones it and the Makefile sets it. Every gno target first runs `make toolchain-check`, which works offline and refuses a `gno` binary of another version, or a `GNOROOT` that is not an unmodified checkout of the pinned commit.

Start a local chain with gnoweb on <http://127.0.0.1:8888>, then call the realm from another terminal. `gnodev` prefunds every key in your local gnokey keybase.

```sh
make dev                            # gnodev local ./realm

PKG=gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptag
gnokey maketx call -pkgpath $PKG -func GrantRole \
  -args g1p7p9u0rwqq9wa2sj24p2let53enzeeqljrw8f5 -args maintainer \
  -gas-fee 5000ugnot -gas-wanted 5000000 -chainid dev -remote 127.0.0.1:26657 stoptag-admin
gnokey query vm/qeval -data "$PKG.RolesOf(\"g1p7p9u0rwqq9wa2sj24p2let53enzeeqljrw8f5\")" -remote 127.0.0.1:26657
gnokey query vm/qrender -data "$PKG:" -remote 127.0.0.1:26657
```

On a local chain on 2026-12-05, each `GrantRole` used 3.6M to 4.0M gas. Every lifecycle call returned its expected rejection: `not implemented yet` for an allowed signer, and the matching role error for a signer without the role.

The admin is a constant, the `stoptag-admin` wallet, so admin calls need that key. To try them with your own key, set `adminAddress` in `realm/roles.gno` to your address; the unit tests cover the same paths without any key.

---

## Onyx testnet

| | |
| --- | --- |
| Network | Onyx / Test17, chain id `onyx-1`, runs mainnet's code ([networks](https://docs.gno.land/resources/gnoland-networks/)) |
| RPC | `https://rpc.onyx.testnets.gno.land:443` (alias `https://rpc.latest.testnets.gno.land:443`) |
| gnoweb | <https://onyx.testnets.gno.land> |
| Web faucet | <https://onyx.testnets.gno.land/faucet> |
| Agent faucet API | `POST https://faucet-agent.onyx.testnets.gno.land/fund` with `{"address":"g1…","chain_id":"onyx-1"}`; granted 50,000,000 ugnot per request |
| Faucet hub (hackathon resources) | <https://faucet.gno.land> |
| Health | <https://status.onyx.testnets.gno.land>, <https://gnockpit.onyx.testnets.gno.land> |

Read from the chain on 2026-12-05: `catching_up: false` near block 1,652,300; gas price 1 ugnot per 1,000 gas; storage 100 ugnot per byte; `default_deposit` 100,000,000 ugnot; `code_submission_policy` **inert**, so a new package waits until the network's approver enables it. Username namespaces are not open, so StopTag deploys under its admin's address namespace. `make onyx-status` prints the live chain id and height.

**Toolchain**

| Tool | Version | Source |
| --- | --- | --- |
| `gno`, `gnokey`, `gnodev`, `gnoweb` | `v1.8.1-rc.1` | release binaries, installed by the official installer of that tag (sha256 verified) |
| `GNOROOT` | `v1.8.1-rc.1`, commit `296f29ac3` | shallow clone of [gnolang/gno](https://github.com/gnolang/gno/releases/tag/v1.8.1-rc.1) |
| Onyx node | `v1.8.1-rc.1` | [onyx upgrade ledger](https://github.com/gnolang/gno/blob/chain/mainnet/misc/deployments/onyx.gno.land/UPGRADES.md) |

**Role wallets** (public addresses only; the admin is also desk, as the plan allows)

| Role | gnokey name | Address | Faucet grant | Balance (2026-12-05) |
| --- | --- | --- | --- | --- |
| admin + desk, deployer | `stoptag-admin` | `g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq` | 50,000,000 ugnot | 50,000,000 ugnot |
| borrower | `stoptag-borrower` | `g1pfjj5w3jeafx2succp6zregq7mccs86e4w7uqs` | 50,000,000 ugnot | 50,000,000 ugnot |
| maintainer | `stoptag-maintainer` | `g1p7p9u0rwqq9wa2sj24p2let53enzeeqljrw8f5` | 50,000,000 ugnot | 50,000,000 ugnot |
| inspector | `stoptag-inspector` | `g15dy5znymt7pz3qf3w7vhjrtng0lkyy4phumgs2` | 50,000,000 ugnot | 50,000,000 ugnot |

Each wallet passed a `-simulate only` transfer on onyx-1, which signs without broadcasting.

---

## Deploy to Onyx

Not deployed yet: the release candidate is deployed once the acceptance tests pass. These are the commands for that step, run with the `stoptag-admin` key, because the package path is its address namespace.

```sh
ONYX="-chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443"
PKG=gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptag

# 1. Simulate: signs, runs on a node, broadcasts nothing.
make onyx-simulate-deploy

# 2. Broadcast with the simulated gas plus 5%, and a deposit cap you can cover.
#    These figures fit the current skeleton; simulate again after implementing.
gnokey maketx addpkg -pkgpath $PKG -pkgdir ./realm \
  -gas-wanted 80000000 -gas-fee 80000ugnot -max-deposit 20000000ugnot $ONYX stoptag-admin

# 3. Wait for the approver: "inert" until enabled, then "live".
gnokey query vm/qpkgmeta_json -data $PKG -remote https://rpc.onyx.testnets.gno.land:443

# 4. Read it without a wallet.
gnokey query vm/qrender -data "$PKG:" -remote https://rpc.onyx.testnets.gno.land:443
```

Simulated on onyx-1 on 2026-12-05: the package with its tests used **76,055,090 gas** (suggested gas-wanted 79,857,845, fee 79,858 ugnot); the production files alone used 46,122,685. The Onyx simulation shows no storage delta because the package is stored inert until enabled. On a local `gnodev` chain of the same version, the same deploy locked **74,185 bytes, 7,418,500 ugnot** (about 7.4 GNOT) of storage deposit, with or without the test files, so the 20 GNOT `-max-deposit` above leaves headroom. Size every later call the same way: add `-simulate only` and read `GAS USED`. A rejected simulation costs nothing, which is also how to show a refused checkout without paying for it.

---

## Tests

`make test` runs both files. The framework tests pass today; each acceptance stub documents its steps and expected errors in a comment and skips until its entry points exist.

| # | Scenario | Test | Plan day |
| --- | --- | --- | --- |
| 1 | Normal issue and return | `TestAcceptance01_NormalIssueAndReturn` | 3 |
| 2 | A fault at return holds the asset | `TestAcceptance02_FaultAtReturnHoldsAsset` | 4 |
| 3 | Issue refused while `HELD` | `TestAcceptance03_IssueBlockedWhileHeld` | 4 |
| 4 | Issue refused while `REPAIR_RECORDED` | `TestAcceptance04_IssueBlockedWhileRepairRecorded` | 4 |
| 5 | Return by someone other than the borrower | `TestAcceptance05_NonBorrowerReturnRejected` | 3 |
| 6 | Repair by a non-maintainer | `TestAcceptance06_UnauthorizedRepairRejected` | 4 |
| 7 | Clearance by a non-inspector | `TestAcceptance07_UnauthorizedClearanceRejected` | 5 |
| 8 | Clearance by the signer who recorded the repair | `TestAcceptance08_SameSignerClearanceRejected` | 5 |
| 9 | Issue with a stale revision | `TestAcceptance09_StaleIssueRejected` | 3 |
| 10 | Clearance of a repair voided by a new fault | `TestAcceptance10_StaleClearanceAfterNewFault` | 5 |
| 11 | Double issue | `TestAcceptance11_DoubleIssueRejected` | 3 |
| 12 | Bounded history and asset cap | `TestAcceptance12_HistoryIsBounded` | 6 |
| + | Gas on common and limit-sized inputs | `TestGas_CommonPath`, `TestGas_LimitSizedInputs` (`make gas`) | 6 |
| + | Rejections leave state unchanged; realm callers refused; page matches state | `TestHardening_*` | 6, 7 |

CI runs four checks on every pull request: `build` (`gno lint`), `test` (`gno test`), `fmt` (`gno fmt -diff`) and `audit` (production imports limited to the standard library, plus a gitleaks scan of the full history).

---

## Project layout

```text
realm/                     the Gno realm (one package)
  gnomod.toml              module gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptag
  stoptag.gno              package doc, check order, event schema, lifecycle entry points, queries
  types.gno                assets, statuses, actions, codes, repair revisions, transitions, limits
  statemachine.gno         the transition table
  roles.gno                admin, staff roles, caller identity, GrantRole and RevokeRole
  render.gno               index and status pages
  errors.gno               every rejection the realm can return
  framework_test.gno       tests of what is implemented
  acceptance_test.gno      the acceptance scenarios, as documented stubs
  helpers_test.gno         test wallets and setup helpers
scripts/install-gno.sh     pinned toolchain and GNOROOT
scripts/audit.sh           import allowlist and secret scan
docs/HANDOFF.md            what is done, what remains, in order
docs/assets/               banner source (SVG) and render (PNG)
gnowork.toml               Gno workspace root
Makefile                   every command above
```

---

<p align="center"><sub>Built by 0xcuy for <a href="https://dorahacks.io/hackathon/gnome-tavern/detail">Gnome Tavern</a>. Not affiliated with or endorsed by Gno.land.</sub></p>
