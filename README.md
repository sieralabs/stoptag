https://github.com/user-attachments/assets/da1e1c24-8107-4009-93bb-d8529c10be8c

Also on YouTube: https://youtu.be/Bqq9pyjaIHE

Live website: https://stoptag.sieralabs.com

<div align="center">

<h1>StopTag</h1>

<p><strong>Fail-closed shared-equipment checkout desk on Gno.land — fault holds block reissue on-chain until a different authorized inspector clears that exact repair revision.</strong></p>

<p>
  <a href="https://gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp"><img src="https://img.shields.io/badge/Live_Realm-Gno.land_Mainnet_(gnoland--1)-3b82f6?style=for-the-badge" alt="Live Realm on Gno.land Mainnet" /></a>
  <a href="https://stoptag.sieralabs.com"><img src="https://img.shields.io/badge/Live_QR_Desk-stoptag.sieralabs.com-10b981?style=for-the-badge" alt="Live QR Desk" /></a>
  <a href="https://dorahacks.io/hackathon/gnome-tavern/detail"><img src="https://img.shields.io/badge/Gnome_Tavern-Gno.land_%C3%97_DoraHacks-f59e0b?style=for-the-badge" alt="Gnome Tavern Hackathon — Gno.land × DoraHacks" /></a>
</p>

<p>
  <a href="https://github.com/sieralabs/stoptag/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/sieralabs/stoptag/ci.yml?branch=main&style=flat-square&label=CI" alt="CI" /></a>
  <a href="#verification--tests"><img src="https://img.shields.io/badge/Realm_Tests-12%2F12_Passing-10b981?style=flat-square" alt="Realm Tests 12/12 Passing" /></a>
  <a href="#verification--tests"><img src="https://img.shields.io/badge/Web_Tests-14%2F14_Passing-10b981?style=flat-square" alt="Web Tests 14/14 Passing" /></a>
  <a href="#live-mainnet-multi-state-showcase-gnoland-1"><img src="https://img.shields.io/badge/Mainnet-17%2F17_Txs_%2B_2%2F2_Guards-3b82f6?style=flat-square" alt="Mainnet 17/17 Txs + 2/2 Guards" /></a>
  <a href="https://gpas.gno.land/?path=gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp"><img src="https://img.shields.io/badge/GPAS-Passed_(gnoland--1)-10b981?style=flat-square" alt="GPAS Passed on gnoland-1" /></a>
  <a href="scripts/install-gno.sh"><img src="https://img.shields.io/badge/Gno-v1.8.1--rc.1_%2F_gnoland--1-ef4444?style=flat-square" alt="Gno v1.8.1-rc.1 / gnoland-1" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-yellow?style=flat-square" alt="License: MIT" /></a>
</p>

<p>
  <a href="#live-surfaces">Live Surfaces</a> ·
  <a href="#why-stoptag">Why StopTag</a> ·
  <a href="#how-gnoland-is-used">How Gno.land is used</a> ·
  <a href="#live-mainnet-multi-state-showcase-gnoland-1">Live Mainnet Showcase</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#state-machine--enforced-invariants">State Machine</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#setup-from-zero">Setup from Zero</a> ·
  <a href="#verification--tests">Verification</a>
</p>

</div>

---

> *"Asset `sony-fx3-02` is `HELD` at revision `3` on **Gno.land Mainnet (`gnoland-1`)** (block `2353081`, `fault_code=11`). Simulating `IssueAsset("sony-fx3-02", ..., 3)` against `gnoland-1` aborts before state mutation with **`VM panic: asset is not available`** (`issueAssetCore` at `stoptag.gno:150`)."*

Built by **SIERA Labs** for the **Gno.land Gnome Tavern Hackathon** (organized by **Gno.land** on **DoraHacks**, December 2026). First commit `5 Dec 2026` ([`b1b348a`](../../commit/b1b348a)), deployed to Gno.land Mainnet (`gnoland-1`) at block **`2352085`** (**GPAS `passed`**), initialized at block **`2353068`**, and seeded across all four multi-state equipment tags at blocks **`2353076–2353092`**.

| Verification & Live Metric | Verified Value | Scope & Source |
| :--- | :--- | :--- |
| **Canonical Live Realm** | `gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp` | Live on **Mainnet (`gnoland-1`)** since block `2352085` (GPAS enabled, [gnoweb index](https://gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp)) |
| **Live QR Desk & Telemetry** | [`stoptag.sieralabs.com`](https://stoptag.sieralabs.com) | Read-only stdlib Python companion (`/api/health`, `/api/desk`, `/api/asset/<id>`, `/api/qr`) |
| **Live Multi-State Gear** | `4` equipment tags across `3` live lifecycle states | `2` `AVAILABLE`, `1` `HELD`, `1` `REPAIR_RECORDED` queried live on `gnoland-1` |
| **Submission Realm Suite** | `12/12` scenarios **PASS** (`0` SKIP) | `1.79M–12.76M` gas in [`realm/stoptag/stoptag_test.gno`](realm/stoptag/stoptag_test.gno) ([log](evidence/local-gno-test.log)) |
| **Web Companion Suite** | `14/14` tests **PASS** | Parser, QR SVG roundtrip, SSR bootstrap, SWR caching, RPC fallback & traversal in [`tests/test_web.py`](tests/test_web.py) |
| **Live Mainnet & Pre-Mainnet E2E** | `17/17` mainnet txs + `2/2` guard sims + `104/104` Onyx E2E **PASS** | Seeded on `gnoland-1` (`#2353068–#2353092`); full 104-step Onyx E2E archive in [`evidence/onyx-e2e-1796512602.json`](evidence/onyx-e2e-1796512602.json) |
| **Production Imports** | `0` external package imports | Gno stdlib only (`chain`, `chain/runtime`, `strconv`, `strings`, `time`; [`scripts/audit.sh`](scripts/audit.sh)) |

---

## Live Surfaces

| Surface | URL | Purpose |
| :--- | :--- | :--- |
| **Mainnet Realm Index (`gnoweb`)** | [gno.land/.../stoptagapp](https://gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp) | Walletless on-chain equipment directory, revisions, and configured role addresses |
| **Walletless Asset Proof (`HELD`)** | [.../stoptagapp:asset/sony-fx3-02](https://gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp:asset/sony-fx3-02) | Direct `gnoweb` status page for `sony-fx3-02` (`HELD`, `fault_code=11`, rev `3`) |
| **Live QR Equipment Desk** | [stoptag.sieralabs.com](https://stoptag.sieralabs.com) | Read-only thermal lockout-tag printer, multi-state fleet gallery, and `gnokey` guard simulator |
| **Health & Chain Tip Telemetry** | [stoptag.sieralabs.com/api/health](https://stoptag.sieralabs.com/api/health) | Real-time `gnoland-1` block height, asset status counts, and snapshot freshness JSON |
| **Fleet & Role Map JSON** | [stoptag.sieralabs.com/api/desk](https://stoptag.sieralabs.com/api/desk) | Parsed live fleet snapshot, transition timestamps, and signer role directory |
| **Single-Asset JSON State** | [stoptag.sieralabs.com/api/asset/sony-fx3-02](https://stoptag.sieralabs.com/api/asset/sony-fx3-02) | Live status, repair/clearance trail, and bounded history JSON for a single asset |
| **SVG QR Tag Endpoint** | [stoptag.sieralabs.com/api/qr?id=sony-fx3-02](https://stoptag.sieralabs.com/api/qr?id=sony-fx3-02) | Deterministic ISO/IEC 18004 SVG QR code targeting the asset's `gnoweb` status path |
| **GPAS Mainnet Record** | [gpas.gno.land/.../stoptagapp](https://gpas.gno.land/?path=gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp) | Public Gno Package Approval System verdict (`passed`) on `gnoland-1` |

---

## Why StopTag

- **Shared Gear Breaks Silently:** Lab tools, studio cameras, field kits, and calibration hardware still rely on spreadsheets or mutable admin panels where a hurried desk operator can re-issue faulted gear or an engineer can clear their own repair without independent verification.
- **On-Chain Fail-Closed Custody:** A nonzero `faultCode` on `ReturnAsset` (or `PlaceHold`) locks the asset into `HELD`. `IssueAsset` strictly requires `AVAILABLE`, so both `HELD` and `REPAIR_RECORDED` states reject checkout at the GnoVM level regardless of caller.
- **Distinct-Signer Separation (`Maintainer != Inspector`):** Recording a repair (`RecordRepair`) moves the asset to `REPAIR_RECORDED` and stamps `Repairer`. `ClearRepair` requires the authorized `Inspector` role, panics if `caller == a.Repairer`, and pins the exact `repairRevision` — any follow-up `ReportFault` invalidates pending clearance.
- **Walletless QR Verification Anywhere:** Gno.land's native `Render("asset/<id>")` exposes every status, revision, signer address, and bounded 8-transition history over public HTTP with zero wallet extensions, paired with printable thermal QR tags in [`web/`](web/).

---

## How Gno.land is used

StopTag uses Gno.land across four verified layers with zero external package dependencies and zero browser-side private keys:

| Layer | Gno.land Primitive / API | Purpose & Repository Module |
| :--- | :--- | :--- |
| **1. Stateful Custody Realm (`gnoland-1`)** | GnoVM `realm` crossing (`directUser`, `namespaceAdmin`), `chain.Emit`, deterministic `panic` guards | Enforces fail-closed checkout, distinct-signer repair clearance, bounded storage (`32` assets / `8` history entries), and optimistic revision checks ([`realm/stoptag/stoptag.gno`](realm/stoptag/stoptag.gno)) |
| **2. Walletless Native `gnoweb` Pages** | `Render(path string)` returning Markdown for `/` and `asset/<id>` | Publishes human- and scanner-readable equipment custody records directly on `https://gno.land` without wallets or custom indexers ([`realm/stoptag/stoptag.gno`](realm/stoptag/stoptag.gno#L315-L374)) |
| **3. Read-Only BFT JSON-RPC Companion** | `GET /status` and `GET /abci_query?path="vm/qrender"` against `https://rpc.gno.land` | Queries live `gnoland-1` state in stdlib Python, injects SSR `#stoptag-bootstrap`, maintains a 15s SWR cache, and serves ISO/IEC 18004 SVG QR labels ([`web/server.py`](web/server.py), [`web/parser.py`](web/parser.py), [`web/qr.py`](web/qr.py)) |
| **4. Gnome Tavern, GPAS & Lifecycle Tooling** | **Gno.land Gnome Tavern Hackathon** (`gnoland-1` GPAS + pinned toolchain + `vm/qeval` migration scripts) | Passed automated GPAS checks at block `2352085`; verified by offline `audit.sh`, GitHub CI, and pre-upgrade export/restore runbooks ([`scripts/audit.sh`](scripts/audit.sh), [`scripts/export_state.py`](scripts/export_state.py), [`scripts/restore_state.py`](scripts/restore_state.py)) |

1. **Direct-User & Namespace Authorization ([`realm/stoptag/stoptag.gno`](realm/stoptag/stoptag.gno)):**
   - Every mutating entrypoint (`Initialize`, `ConfigureRoles`, `RegisterAsset`, `IssueAsset`, `ReturnAsset`, `PlaceHold`, `ReportFault`, `RecordRepair`, `ClearRepair`) checks `rlm.Previous().IsUserCall()` via `directUser`, blocking unapproved realm-to-realm bypasses.
   - `Initialize` binds the deployer namespace address via `namespaceAdmin(cur)` (`gno.land/r/<addr>/stoptagapp`) and emits `StopTagInitialized`; transitions emit `StopTagTransition` events with asset ID, revision, transition name, and actor address.
2. **Walletless `gnoweb` & ISO/IEC 18004 QR Tags ([`web/qr.py`](web/qr.py), [`web/static/app.js`](web/static/app.js)):**
   - Each printed tag encodes `https://gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp:asset/<id>`, letting field technicians inspect the authoritative on-chain ledger on any phone browser.
3. **Mutating CLI Guard Simulation Without Key Exposure ([`web/static/app.js`](web/static/app.js)):**
   - Rather than embedding keys in the browser, the web desk generates exact `gnokey maketx call ... -chainid gnoland-1 -remote https://rpc.gno.land:443 -simulate=only` commands so operators can verify VM panics (`asset is not available`, `unauthorized inspector`, `stale asset revision`) with zero gas spent.
4. **Gnome Tavern Hackathon & Audit Discipline ([`.github/workflows/ci.yml`](.github/workflows/ci.yml), [`docs/STATE-MIGRATION.md`](docs/STATE-MIGRATION.md)):**
   - Designed specifically for **Gno.land's Gnome Tavern Hackathon** on **DoraHacks**: [`scripts/audit.sh`](scripts/audit.sh) guarantees zero external realm imports so GPAS never stalls on missing dependencies, while [`scripts/export_state.py`](scripts/export_state.py) and [`scripts/restore_state.py`](scripts/restore_state.py) document safe state migration for `private = true` re-uploads.

---

## Live Mainnet Multi-State Showcase (`gnoland-1`)

All four live assets below are queryable without a wallet on `gnoweb` and in the [Live QR Desk](https://stoptag.sieralabs.com):

| Asset Tag | Live Status | Rev / Height | Codes & Signer Trail | Live Gno.land / Desk Links & Verified Guard Output |
| :--- | :--- | :--- | :--- | :--- |
| **`av-tripod-01`** | `AVAILABLE` | Rev `3` · `#2353078` | Normal issue → clean return (`fault_code=0`) | [gnoweb](https://gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp:asset/av-tripod-01) · [QR Desk](https://stoptag.sieralabs.com/?asset=av-tripod-01) |
| **`sony-fx3-02`** | `HELD` | Rev `3` · `#2353081` | `fault_code=11` returned by borrower (`g1pfjj5w...w7uqs`) | [gnoweb](https://gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp:asset/sony-fx3-02) · [QR Desk](https://stoptag.sieralabs.com/?asset=sony-fx3-02) · Simulated `IssueAsset` → `VM panic: asset is not available` |
| **`rodecaster-03`** | `REPAIR_RECORDED` | Rev `4` · `#2353085` | `fault_code=24` → `repair_code=31` (`g1p7p9u0...jrw8f5`) | [gnoweb](https://gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp:asset/rodecaster-03) · [QR Desk](https://stoptag.sieralabs.com/?asset=rodecaster-03) · `IssueAsset` → `VM panic: asset is not available`; Maintainer `ClearRepair` → `VM panic: unauthorized inspector` |
| **`dji-mic-04`** | `AVAILABLE` | Rev `7` · `#2353092` | `fault=15` (rev 3) → `repair=35` (`g1p7p9u0...`) → cleared (`g15dy5zn...`, rev 5) → reissued & returned | [gnoweb](https://gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp:asset/dji-mic-04) · [QR Desk](https://stoptag.sieralabs.com/?asset=dji-mic-04) |

---

## Screenshots

<table>
  <tr>
    <td width="50%">
      <a href="docs/screenshots/01-live-qr-desk.png"><img src="docs/screenshots/01-live-qr-desk.png" alt="StopTag Live QR Desk overview showing live gnoland-1 block height, 4 status counters, and sony-fx3-02 HELD alert" /></a>
      <br /><sub><strong>1. Live QR Desk &amp; Fault-Hold Inspector</strong> — Live <code>gnoland-1</code> block height, 4 status counters, and <code>sony-fx3-02</code> blocked on-chain with <code>fault_code=11</code>.</sub>
    </td>
    <td width="50%">
      <a href="docs/screenshots/02-cleared-audit-qr.png"><img src="docs/screenshots/02-cleared-audit-qr.png" alt="StopTag QR Tag and Independent Signer Audit for dji-mic-04" /></a>
      <br /><sub><strong>2. Cleared Audit Trail &amp; Printable QR Tag</strong> — <code>dji-mic-04</code> showing distinct <code>Maintainer</code> / <code>Inspector</code> signers, printable QR tag, and transition log.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <a href="docs/screenshots/03-gnoweb-held-asset.png"><img src="docs/screenshots/03-gnoweb-held-asset.png" alt="Walletless gnoweb asset page showing sony-fx3-02 HELD at revision 3" /></a>
      <br /><sub><strong>3. Walletless Gnoweb Asset Page (<code>HELD</code>)</strong> — Direct <code>gno.land</code> mainnet render of <code>sony-fx3-02</code> at revision <code>3</code> with fault code <code>11</code>.</sub>
    </td>
    <td width="50%">
      <a href="docs/screenshots/04-gnoweb-desk-index.png"><img src="docs/screenshots/04-gnoweb-desk-index.png" alt="Walletless gnoweb desk index listing all 4 multi-state assets and role addresses" /></a>
      <br /><sub><strong>4. Walletless Gnoweb Desk Index</strong> — Canonical on-chain directory listing all 4 multi-state assets and configured signer addresses.</sub>
    </td>
  </tr>
</table>

---

## State Machine & Enforced Invariants

```mermaid
stateDiagram-v2
    direction LR
    [*] --> AVAILABLE: RegisterAsset
    AVAILABLE --> CHECKED_OUT: IssueAsset
    CHECKED_OUT --> AVAILABLE: ReturnAsset (faultCode = 0)
    CHECKED_OUT --> HELD: ReturnAsset (faultCode 1..99)
    AVAILABLE --> HELD: PlaceHold
    HELD --> REPAIR_RECORDED: RecordRepair
    REPAIR_RECORDED --> HELD: ReportFault (invalidates repair)
    REPAIR_RECORDED --> AVAILABLE: ClearRepair (exact repairRevision)
```

1. **Fault Hold Blocks Reissue:** `IssueAsset` panics (`asset is not available`) unless status is strictly `AVAILABLE` — both `HELD` and `REPAIR_RECORDED` block checkout.
2. **Distinct Inspector Clearance:** `ClearRepair` requires `Inspector` authorization and panics if `caller == a.Repairer`, even across role rotations.
3. **Exact Repair Revision Pinning:** `ClearRepair` must pass `repairRevision == a.RepairRevision == a.Revision`; any new `ReportFault` clears pending repair state.
4. **Optimistic Concurrency & Direct Caller:** Every lifecycle write checks `expectedRevision == a.Revision` (rejecting stale transactions) and enforces a direct user crossing call (`directUser` checks `rlm.Previous().IsUserCall()`).

| Role | Live `gnoland-1` Address | Permitted Realm Calls |
| :--- | :--- | :--- |
| **Admin** | `g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq` | `Initialize` (once), `ConfigureRoles`, `RegisterAsset` (max `32` assets) |
| **Desk** | `g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq` | `IssueAsset`, `PlaceHold`, `ReportFault` |
| **Maintainer** | `g1p7p9u0rwqq9wa2sj24p2let53enzeeqljrw8f5` | `RecordRepair`, `ReportFault` (codes `1–99`) |
| **Inspector** | `g15dy5znymt7pz3qf3w7vhjrtng0lkyy4phumgs2` | `ClearRepair` (must differ from repairer) |
| **Borrower** | Assigned per checkout (e.g. `g1pfjj5w...w7uqs`) | `ReturnAsset` (only recorded borrower on `CHECKED_OUT`) |

---

## Architecture

```text
stoptag/
├── realm/
│   ├── stoptag/
│   │   ├── stoptag.gno             # Canonical mainnet realm (`stoptagapp`): custody state machine, guards & Render()
│   │   ├── stoptag_test.gno        # 12/12 passing scenario & authorization tests (`make test`)
│   │   └── gnomod.toml             # Mainnet package config (`module = gno.land/r/.../stoptagapp`, `private = true`)
│   ├── stoptag.gno                 # Modular reference desk realm entrypoint (`package stoptag`)
│   ├── statemachine.gno            # Transition rule table & state-advance guards (reference framework)
│   ├── roles.gno                   # Bitmask staff role registry & validation helpers (reference framework)
│   ├── render.gno                  # Walletless Markdown index & asset page renderer (reference framework)
│   ├── types.gno                   # Bounded limits (`MaxAssets`, `MaxStaff`) & domain structs
│   ├── errors.gno                  # Canonical `panic` error constants for transaction-abort assertions
│   ├── acceptance_test.gno         # Acceptance-test specification & limit-sized gas benchmark harness
│   ├── framework_test.gno          # Reference framework transition, auth & render unit tests
│   ├── helpers_test.gno            # Shared `testutils` realm test helpers (`make test-scaffold`)
│   └── gnomod.toml                 # Reference scaffold module (`gno.land/r/.../stoptag`, `gno = "0.9"`)
├── web/
│   ├── __init__.py                 # Web companion package marker
│   ├── server.py                   # Stdlib HTTP server, `GnoRpcClient` (`/status`, `vm/qrender`), 15s SWR cache & SSR bootstrap
│   ├── parser.py                   # Regex/line parsers for realm `Render()` index & asset Markdown pages
│   ├── qr.py                       # Pure-Python ISO/IEC 18004 QR encoder & LRU-cached SVG renderer
│   └── static/
│       ├── index.html              # Editorial live QR desk, thermal preview, fleet gallery, guard simulator & role map
│       ├── app.js                  # SSR hydration, 15s client refresh, CLI guard builder & printable PNG receipt export
│       ├── app.css                 # Responsive dark editorial + thermal-paper styling & print layout
│       └── favicon.svg             # Monochrome StopTag matrix icon
├── tests/
│   └── test_web.py                 # 14/14 stdlib `unittest` checks: parser, QR roundtrip, SSR escaping, SWR, RPC fallback & traversal
├── scripts/
│   ├── install-gno.sh              # SHA-256 verified pinned Gno toolchain (`v1.8.1-rc.1`) & `GNOROOT` installer
│   ├── audit.sh                    # Stdlib-only production import audit + git-history `gitleaks` scan (`make audit`)
│   ├── e2e_onyx.py                 # 104-step live E2E lifecycle & negative-guard runner against `onyx-1`
│   ├── export_state.py             # Read-only `vm/qeval` snapshot exporter before `private = true` re-uploads
│   └── restore_state.py            # Maintenance-window state replay script with `--dry-run` (`gnodev`) support
├── evidence/
│   ├── local-gno-test.log          # Local `gno test -v -print-runtime-metrics` gas & allocation output
│   └── onyx-e2e-1796512602.json    # Complete 104-step pre-mainnet Onyx E2E transcript & assertion log
├── docs/
│   ├── BUILD-PLAN.md               # Initial Hackathon scope & technical build plan
│   ├── HANDOFF.md                  # Release-candidate handoff checklist & toolchain notes
│   ├── STATE-MIGRATION.md          # Private-realm export/restore runbook & safety checklist
│   ├── assets/
│   │   ├── banner.png              # Repository header banner
│   │   └── banner.svg              # Vector source for repository header banner
│   └── screenshots/
│       ├── 01-live-qr-desk.png     # Live QR desk hero & fault-hold card on `gnoland-1`
│       ├── 02-cleared-audit-qr.png # Cleared audit trail, printable QR tag & CLI guard simulator
│       ├── 03-gnoweb-held-asset.png# Walletless `gno.land` asset page (`sony-fx3-02`, `HELD` rev 3)
│       └── 04-gnoweb-desk-index.png# Walletless `gno.land` realm index listing all 4 assets & roles
├── .github/
│   ├── actions/setup-gno/action.yml# Reusable GitHub Action installing pinned Gno binaries + `GNOROOT`
│   └── workflows/ci.yml            # 4-job CI (`build`, `test`, `fmt`, `audit` with `gitleaks`)
├── .coderabbit.yaml                # Automated PR review configuration
├── .gitignore                      # Ignores Python caches, temporary state files & local artifacts
├── Makefile                        # Unified build, lint, test, gas, audit, `mainnet-status` & simulation targets
├── gnowork.toml                    # Workspace manifest listing `./realm` and `./realm/stoptag`
└── LICENSE                         # MIT License
```

### Read-Only Companion HTTP Endpoints (`web/server.py`)

```sh
# 1. Service health, live gnoland-1 block height & status counts
curl -sS "https://stoptag.sieralabs.com/api/health"

# 2. Full fleet snapshot & role directory parsed from Render()
curl -sS "https://stoptag.sieralabs.com/api/desk"

# 3. Single-asset custody ledger & bounded 8-row transition history
curl -sS "https://stoptag.sieralabs.com/api/asset/sony-fx3-02"

# 4. Deterministic ISO/IEC 18004 SVG QR code for field tag printing
curl -sS "https://stoptag.sieralabs.com/api/qr?id=sony-fx3-02"
```

<details>
<summary>Operational runbooks &amp; historical rehearsal deployments</summary>

- **State Migration & Re-upload Runbook:** See [`docs/STATE-MIGRATION.md`](docs/STATE-MIGRATION.md) for the maintenance-window export (`scripts/export_state.py`), local `gnodev` dry-run restore (`scripts/restore_state.py --dry-run`), repairer-mismatch recovery, and client action invalidation rules.
- **Pre-Mainnet Rehearsal & Testnet Deployments on `onyx-1`** (immutable archive paths):
  - Onyx canonical deployment (`height 1684085`): [`gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp`](https://onyx.testnets.gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp)
  - Module rehearsal (`height 1652486`): [`gno.land/r/g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77/stoptag`](https://onyx.testnets.gno.land/r/g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77/stoptag:asset/l296510308-s02)
  - Reviewed E2E demo (`height 1653196`): [`gno.land/r/g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77/stoptagdemo96512602`](https://onyx.testnets.gno.land/r/g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77/stoptagdemo96512602:asset/l296512602-s02)
  - Framework scaffold (`height 1658005`): [`gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptag`](https://onyx.testnets.gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptag)

</details>

---

## Setup from Zero

### 1. Install Pinned Toolchain & Verify

Requires Linux/macOS, `curl`, `git`, `make`, `jq`, and Python 3.11+:

```sh
git clone https://github.com/sieralabs/stoptag.git
cd stoptag

make toolchain
export GNOROOT="$HOME/.gno/src/gno-v1.8.1-rc.1"
export PATH="$HOME/.gno/bin:$PATH"

make check
```

### 2. Run the Live QR Desk Companion Locally

```sh
STOPTAG_WEB_HOST=127.0.0.1 STOPTAG_WEB_PORT=3018 python3 -m web.server
# Open http://127.0.0.1:3018/ (read-only; queries live gnoland-1 mainnet RPC by default)
```

### 3. Query & Simulate Live Mainnet Guards (`gnokey`)

```sh
RPC=https://rpc.gno.land:443
PKG=gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp

# Walletless read-only queries (status + Markdown render)
gnokey query vm/qeval -data "$PKG.GetAssetStatus(\"sony-fx3-02\")" -remote "$RPC"
gnokey query vm/qeval -data "$PKG.Render(\"asset/sony-fx3-02\")" -remote "$RPC"

# Simulate blocked reissue against HELD asset sony-fx3-02 at revision 3 (zero gas spent)
gnokey maketx call -pkgpath "$PKG" -func IssueAsset \
  -args sony-fx3-02 -args g1pfjj5w3jeafx2succp6zregq7mccs86e4w7uqs -args 3 \
  -gas-fee 35000ugnot -gas-wanted 35000000 -max-deposit 1500000ugnot \
  -chainid gnoland-1 -remote "$RPC" -simulate=only <desk-key>
# Expected error: VM panic: asset is not available
```

---

## Verification & Tests

```sh
# Realm formatting, lint, 12/12 submission tests, and stdlib-only import audit
make check

# Web companion suite (14/14 parser, QR SVG roundtrip, SSR/SWR, RPC fallback & server tests)
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

# Check live gnoland-1 mainnet tip or simulate deploy against Makefile PKGPATH
make mainnet-status
```

- **Submission Realm Tests (`12/12` PASS, `0` SKIP):** Covers normal issue/return, fault hold blocking reissue, repair-recorded blocking reissue, non-borrower return rejection, unauthorized repair/clearance rejection, same-signer clearance rejection, stale-revision rejection, second-fault invalidation, double-issue rejection, 32-asset cap / 8-row history bound, and walletless `Render` + direct-user enforcement.
- **Security & Privacy Boundaries:** No user private keys are ever stored in the repo or touched by `web/`; asset IDs are public on-chain (`3–24` alphanumeric/hyphen chars), so operational labels omit personal names, serial numbers, or sensitive incident text.

---

<p align="center">
  Built by <a href="https://github.com/sieralabs"><strong>SIERA Labs</strong></a> for the <a href="https://dorahacks.io/hackathon/gnome-tavern/detail"><strong>Gnome Tavern Hackathon</strong></a> · Powered by <a href="https://gno.land"><strong>Gno.land</strong></a> (<code>gnoland-1</code>) · Released under the <a href="LICENSE">MIT License</a>.
</p>
