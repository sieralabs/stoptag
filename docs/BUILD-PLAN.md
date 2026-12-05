Build StopTag for Gnome Tavern: a Gno.land shared-equipment checkout desk where a fault blocks reissue on-chain until a different authorized inspector clears that exact repair revision (88/100 across four evaluated ideas; live DoraHacks field is 232 builds, not 125+; forecast $500 Builder Award, stretch 1st place $2,000 upfront). Full report below, including the verbatim official Details scope: 34,969 bytes, SHA-256 1614ea4ac167716e5cdb20603aac8a43b349cc4cc2f9b410eb1224433868cbca, UTF-8 with LF (AgentHub strips the final newline, so append one LF after the final period before hashing).

# Build StopTag

**StopTag is a public equipment checkout desk that actually blocks reissue after a fault.** A borrower reports an issue at return; a maintainer records the fix; a different, authorized inspector clears that exact repair revision. Until then, the Gno realm rejects checkout even through a direct transaction. A QR code lets anyone see the current status, its timestamp and who attested to it. **Aim for first place ($2,000 upfront); forecast a $500 Builder Award if the live demo and test evidence land.** Aim higher by making the blocked action and independent clearance central, not by adding features.

## Why this is the best gap

On 5 December 2026 UTC, [DoraHacks event 2470](https://dorahacks.io/hackathon/gnome-tavern/detail) had **232 builds**: all ten [paginated API](https://dorahacks.io/api/v1/hub/hackathons/2470/buidls?page=1&page_size=24) pages were retrieved and deduplicated; **231 public titles/descriptions and one private listing with metadata only**. This supersedes the brief's earlier 125+ count. I assigned each one primary category by public workflow:

| Category | Builds | Category | Builds |
|---|---:|---|---:|
| Finance/payments | 57 | Quest/work bounties | 35 |
| Games/interactive experiences | 34 | Developer tools/infrastructure | 26 |
| Social/community/habits | 21 | Agent identity/policy/markets | 20 |
| Identity/public records/attestations | 13 | Prediction markets/market signals | 9 |
| Events/scheduling/access | 7 | Governance/collaborative review | 7 |
| NFT auctions/digital-asset tooling | 2 | Private/unclassifiable | 1 |

Finance, bounties and games alone account for **126/232 (54.3%)**. Listings aren't verified qualifiers. I found no public listing combining physical equipment custody, an enforceable hold and independent repair clearance. The closest workflow substitutes are [ShiftCover](https://dorahacks.io/build/52788) (signed handover), [Seatferry](https://dorahacks.io/build/53137) (roster transfer and unchanged check-in door), and [KilnSwitch](https://dorahacks.io/build/52708) (on-chain software feature flags and circuit breakers). [SlotSwitch](https://dorahacks.io/build/53024) is the useful quality benchmark: one walletless replay, real testnet transactions and a rule that only the chain enforces. Match that clarity, not the scheduling idea.

## Four ideas through Sekar's eight questions

Scores within cells are 1–5 assessments, not measured demand. “Rare” and “new” compare the advertised workflows in the 231 public builds, not all software or the private entry.

| Question | StopTag | Rights Relay | Claim Window | Errata Circuit |
|---|---|---|---|---|
| 1. What is it for? | Reissue shared equipment only after signed fault clearance. | Track which revision of a community photo may be reused under a recorded grant. | Let a finder reunite an item with its owner without publishing the identifying answer. | Propagate a correction to dependent guide citations. |
| 2. Who is it for? | Tool libraries, AV desks and makerspaces. | Volunteer photographers and community publishers. | Campuses, clubs and venue lost-and-found desks. | Open-source docs teams and downstream tutorial authors. |
| 3. Useful to real people? | **5** — replaces handover guesswork and verbal clearance. | **4** — makes consent changes visible to reusers. | **4** — saves manual inbox exchanges without claiming to prove ownership. | **4** — stops stale references from looking current. |
| 4. Easy 1–3 min demo? | **5** — show blocked checkout, repair, clear, successful checkout. | **4** — two linked versions and a revoked reuse grant. | **5** — show wrong claimant blocked and correct claimant accepted in a seeded replay. | **4** — correct a source and show two dependent citations change status. |
| 5. Easy to get users? | **4** — start with one existing desk and equipment it already lends. | **3** — needs a media steward and willing reusers. | **4** — one club can adopt a single register. | **3** — needs downstream publishers to opt in. |
| 6. Interesting? | **5** — a readable physical label is linked to a two-role state machine. | **4** — time/version-specific revocation with a useful public check. | **4** — verifiable challenge bookkeeping without putting the claim answer on-chain. | **4** — a correction flows across several owners' documents. |
| 7. Rare in this field? | **5** — handoffs and circuit breakers exist, but no public listing shows this physical workflow. | **4** — [Proofloom](https://dorahacks.io/build/52202) covers provenance and [Handlebar](https://dorahacks.io/build/53156) covers bilateral consent; neither advertises version-specific media reuse grants. | **4** — [GatherProof](https://dorahacks.io/build/52779) uses attendance check-in codes; [Sealed Post](https://dorahacks.io/build/52080) demonstrates commitments. Neither advertises found-item claims. | **3** — [Erratabank](https://dorahacks.io/build/51871), [Witness Board](https://dorahacks.io/build/53134) and [Realm Ledger](https://dorahacks.io/build/53212) all cover neighboring workflows. |
| 8. Makes people happy? | **4** — a borrower gets a clear yes/no, and repair work gets acknowledged. | **4** — creators gain clarity and reusers can give proper credit. | **5** — reuniting people with lost belongings is immediately satisfying. | **4** — readers get the current answer and contributors see a fix propagated. |
| **Newness** | A fault stops reissue across all clients; only an independent approval of that repair revision reopens checkout. | Permission is keyed to a specific content digest, recipient and recorded grant term; a newer file is not implicitly covered. Revocation records policy state, not deletion of copies. | A desk privately checks item-specific evidence and records a recipient-bound, one-use claim authorization; the signed record proves the desk handoff, not ownership. | Citation registrations reference exact revisions; a source's approved correction marks all old references stale at read time, without rewriting downstream pages. |

**Weighted ranking:** estimated 12-day shipped quality, each score out of 10; `4×technical + 2×appeal + 2×creativity + 2×docs/demo`.

| Rank | Idea | Technical 40% | Appeal 20% | Creativity 20% | Docs/demo 20% | /100 |
|---:|---|---:|---:|---:|---:|---:|
| 1 | **StopTag** | 9 | 8 | 9 | 9 | **88** |
| 2 | Claim Window | 7 | 8 | 8 | 9 | **78** |
| 3 | Rights Relay | 8 | 7 | 8 | 7 | **76** |
| 4 | Errata Circuit | 7 | 7 | 7 | 8 | **72** |

StopTag's invariants can be validated entirely on-chain and with two small surfaces (asset status and actions). Claim Window relies on the desk's private evidence checks; Rights Relay cannot stop off-chain reuse; Errata Circuit needs adoption on both ends and starts closer to an existing concept. First place is the stretch: technical proof, novelty and the contrast demo do the work. The Builder Award is the expected tier, not a probability: when all listed awards are made, 16/232 = 6.9% of this snapshot can get an upfront prize; 1/232 = 0.43% can take first. The $40,000 headline is **$10,000 upfront** ($2,000 first, $1,000 second, 14×$500) and up to **$30,000 conditional retention** at months 3 and 6. Prizes are GNOT at the organizer's payment-time price, with USDC at the organizer's option for legal/compliance reasons. KYC for winners is due 22 Dec to avoid delay; the Terms give 30 days from notification to claim.

## Fit to the exact scope

The official text says **“There are no required themes. Build a dApp, a realm, a tool, or a small demo, as long as it is deployed and working on the Gno.land testnet and the code is public.”** It also says **“Anything that runs on Gno.land.”** It lists “**dApp:** a decentralized app that people can use on Gno.land,” “**Realm:** a stateful smart contract written in Gno,” “**Tool:** developer tooling, scripts, or utilities for Gno,” and “**Demo:** a small working app that shows an idea from start to finish.” Examples are not mandates: all four ideas satisfy dApp, stateful realm and end-to-end demo; **none relies on the developer-tool track or must add DeFi, AI, NFTs or governance**. Here is the match against every submission item; all entries would have to deliver these, not just describe them.

| Exact clause | StopTag | Rights Relay | Claim Window | Errata Circuit |
|---|---|---|---|---|
| “A live deployment on the Gno.land testnet, with the deployment link” | Onyx asset status | Onyx grant lookup | Onyx intake/claim lookup | Onyx citation status |
| “A public code repository” | Public desk realm and tests | Public grant realm and tests | Public claim realm and tests | Public citation realm and tests |
| “A genuine Gno component, such as a realm or package” | Roles and checkout/hold lifecycle | Versioned grants and revocation | Recipient-bound approval and redemption | Revision links and supersession |
| “A README that explains what the project does and how to use it” | Desk and borrower walkthrough | Steward and reuser walkthrough | Desk and claimant walkthrough | Source and downstream walkthrough |
| “A demo video showing the project working” | Fault through reissue | Grant check through revocation | Intake through claim receipt | Correction through downstream notice |
| “A short description of what your project does” | Shared-equipment checkout with independently cleared holds | Version-specific media permission registry | One-use lost-item handoff receipts | Stale-citation checks for revisable guides |

“Not eligible: design mockups, slides, or concepts only; code that is not deployed; projects without a real Gno component; and duplicate, copied, or mass generated entries.” None proposes a mockup or clone; each must ship the live original workflow, credit any licensed dependencies and submit only one listing per project. All four names meet the stated “Gno” prefix constraint and imply no official affiliation. The quoted judging clauses (full text below) map to the weights above and to the winner's tests/UI/distinct behavior/demo below. Participant-level rules such as age, sanctions, affiliations, IP rights, honesty, wallet/KYC and taxes are obligations of the builder, not capabilities any idea can satisfy; confirm before entering. No retention or mainnet milestone is covered by the 12-day submission plan. The legal/disclosure/contact clauses do not add product features.

## Build StopTag in 12 days, for $0

**What the chain alone cannot do:** Gno.land supplies signed, persisted transactions; StopTag turns them into an equipment policy with a QR lookup, custody and a two-person repair clearance that applies regardless of who built the client.

- **Ship one realm and native gnoweb.** An admin registers a small set of public asset labels; desk, maintainer and inspector are scoped roles. Desk issues an available item to a named wallet address; the recorded borrower can return it normally or report a fault at return. Desk can put an available item on hold. Maintain `AVAILABLE → CHECKED_OUT → AVAILABLE` on a normal return, and `CHECKED_OUT → HELD → REPAIR_RECORDED → AVAILABLE` for the fault path. A second fault invalidates any pending clearance. The realm rejects issuance in either hold state, self-clearance, out-of-role actions, repeat issuance and any operation with a stale asset revision. Approval records a precise repair revision; the same maintainer signer cannot be the inspector who clears it. Do not store serials, personal names or freeform reports.
- **Make it inspectable.** Use signer-derived role checks in Gno crossing entry points; no off-chain role checks, escrow, oracle or token. Bounded fixed fields and action codes, small capped asset list and recent per-asset history; event entries identify the asset, new revision and transition so transaction receipts can supplement the current record. One stable `Render(path string) string` link per asset plus an index; the built-in Actions tab and Adena can drive staff writes, with published gnokey examples as fallback. No frontend server, paid API or indexer; no optional frontend until all acceptance tests pass.
- **Use real objects and real state, not fictional users.** Seed three non-sensitive, team-owned loanable items actually on hand (e.g. an AV tripod, an adapter and a test meter only if present). Attach local QR labels linking to Onyx. Use the team's test wallets and tag the replay “team-run testnet rehearsal.” Run a deliberately staged hold and clearance based on a real inspection workflow, not a claim of equipment damage, safety certification or independent adoption. No personal data or serial photos.
- **Acceptance:** At least 12 Gno tests/integration scenarios covering normal issue/return, hold on fault, issue blocked in both hold states, non-borrower return, unauthorized repair/clearance, same-signer clearance, stale issue, stale clearance after a new fault, double issue and bounded history. Measure gas on common and limit-sized inputs; ensure read-only render reflects the same persisted status without a wallet. Show both failed simulation (no paid testnet broadcast needed) and successful testnet receipts with role/revision assertions and independent wallets. 
- **Cash budget:** use open tooling, existing hardware, faucet test tokens for gas/storage, public Git hosting, native gnoweb and free public video hosting: **$0 new cash spend**, excluding labor and existing connectivity/hardware. Onyx charges test tokens even if the build costs $0 cash: simulate every write; as an illustrative floor calculation, 12 calls at 2M gas × 1 ugnot/1,000 gas = 24,000 ugnot (0.024 test GNOT), plus deploy gas and refundable storage; 10 KB at the documented 100 ugnot/byte default locks about 1 test GNOT. These are sizing examples, not measured project costs. Target current **Onyx / Test17 (`onyx-1`)**, [RPC](https://rpc.onyx.testnets.gno.land:443); not archived Test5/Test6. [Getting started](https://docs.gno.land/builders/getting-started/) · [Interrealm v2](https://docs.gno.land/resources/gno-interrealm-v2/) · [Gas](https://docs.gno.land/resources/gas-fees/) · [Storage](https://docs.gno.land/resources/storage-deposit/).

| Day (UTC) | Exit condition |
|---|---|
| **1 · Dec 6** | Confirm Onyx chain and faucet balance for four distinct role wallets (admin can also be desk); freeze one asset flow and record its test matrix. |
| **2 · Dec 7** | Build the asset and role model locally; write transition table, code limits and signer assumptions. |
| **3 · Dec 8** | Implement register, issue and ordinary return; fail closed on wrong borrower/revision or double issue. |
| **4 · Dec 9** | Implement fault return, held state and repair record; assert direct checkout cannot bypass the hold. |
| **5 · Dec 10** | Implement independent inspector approval and stale replay rejection; test new hold invalidates old repair. |
| **6 · Dec 11** | Finish crossing/direct-caller, roles, limits and history tests; check failures leave state unchanged. |
| **7 · Dec 12** | Render walletless asset links and recent transitions, wire gnoweb Actions and exercise the CLI fallback. |
| **8 · Dec 13** | Simulate deployment and max-size actions, then deploy the release candidate to Onyx; record address, gas and transaction evidence. |
| **9 · Dec 14** | Rehearse with real items and separate wallets; verify the QR page and retained sample receipts in a clean browser. |
| **10 · Dec 15** | Freeze features; run tests from a fresh checkout, finalize README, link simulator commands and release/deployment proof. |
| **11 · Dec 16** | Record and publish the 1–3 minute demo; verify the public repo, deployment, short description and video are opening without sign-in. |
| **12 · Dec 17** | Submit by 18:00 UTC, leaving seven hours before **18 Dec 01:00 UTC / 08:00 WIB**; verify the final listing and links. |

**Demo, about 2 minutes:** 0:00–0:20 scan the tag and show who can issue; 0:20–0:50 show checkout and fault return, then the denied reissue; 0:50–1:25 maintainer records the repair, inspector clears that revision using a different wallet; 1:25–1:50 reissue successfully and open the live status/history; 1:50–2:00 show tests, repository and the Onyx deployment link. Show failed preflight live; link the successful state transitions so a judge can replay the evidence without a wallet.

## Sources and audit trail

- **SIERA gateway first:** official [Details](https://dorahacks.io/hackathon/gnome-tavern/detail); [ten-page BUIDL API](https://dorahacks.io/api/v1/hub/hackathons/2470/buidls?page=1&page_size=24); linked project pages and public visions; [Gno networks](https://docs.gno.land/resources/gnoland-networks/), [Onyx status](https://rpc.onyx.testnets.gno.land/status), [gnoweb](https://docs.gno.land/users/explore-with-gnoweb/), [testing](https://docs.gno.land/resources/gno-testing/) and the runtime/fee references above. [Gno's ideas thread](https://github.com/gnolang/gno/issues/6102) favors small working examples; several of its suggested categories are already represented. The earlier [Game of Realms](https://github.com/gnolang/gno/issues/390) used a different contribution format, not a predictor of this contest's winners.
- **Outside SIERA, explicitly flagged:** the required read-only authenticated AgentHub GET for Sekar's private DMs 306 and 307 (307 supersedes the mangled figures; “/bin/bash cost” means $0); Chrome read-only corroboration of the live DoraHacks Details tab, visible navigation and build count, because the extracted gateway gallery said it was under review and couldn't verify live navigation. All 232 gallery records themselves came from SIERA. The live scope matched the gateway article word for word.

## Appendix — official Details scope and terms, verbatim

The article below is reproduced in full, from Introduction through Terms §14; the prize, rules, and judging material is on Details, not a separate live tab.

<details>
<summary>Read the full official scope and Terms and Conditions</summary>

# Introduction

Gno.land makes writing smart contracts easy. Gno is an interpreted version of Go, so if you can read Go, you can read and write Gno. Gnome Tavern rewards builders who ship something real on Gno.land. Pull up a stool, ship something, and get paid for it.

There are no required themes. Build a dApp, a realm, a tool, or a small demo, as long as it is deployed and working on the Gno.land testnet and the code is public.

The total prize pool is $40,000, paid in GNOT: $10,000 in upfront prizes across 16 projects, plus up to $30,000 in Builder Retention Prizes for winners who keep shipping. Submissions are open from November 23, 2026 at 01:00 UTC to December 18, 2026 at 01:00 UTC.

# What to Build

Anything that runs on Gno.land. Good starting points:

- **dApp:** a decentralized app that people can use on Gno.land. For example: DeFi, AI, gaming, or social apps.
- **Realm:** a stateful smart contract written in Gno. For example: tokens (GRC20), NFTs (GRC721), DAOs and governance, or registries.
- **Tool:** developer tooling, scripts, or utilities for Gno. For example: SDKs, CLIs, testing frameworks, explorers and indexers, wallet integrations, or AI agents built with gnomcp.
- **Demo:** a small working app that shows an idea from start to finish. For example: a game, a board or forum, or a page that renders directly in gnoweb.

# What Your Submission Needs

- A live deployment on the Gno.land testnet, with the deployment link
- A public code repository
- A genuine Gno component, such as a realm or package
- A README that explains what the project does and how to use it
- A demo video showing the project working
- A short description of what your project does

Not eligible: design mockups, slides, or concepts only; code that is not deployed; projects without a real Gno component; and duplicate, copied, or mass generated entries.

**Project naming:** Project names cannot use the "Gno" prefix or any branding that implies an official connection to Gno.land. This protects users from thinking a project is run or endorsed by Gno.land. Projects that use the prefix may be disqualified.

# What We Look For

- **Technical quality (40%):** correct, clear code that works as described in the deployment
- **User appeal (20%):** something people would want to use or share, with a clear and polished experience
- **Creativity (20%):** an original idea, or a fresh take on what can be built on Gno.land
- **Docs and demo (20%):** a clear README and a demo that clearly shows what the product does

Submissions without a working deployment on Gno.land, a public repo, and real use of Gno are disqualified.

# Prizes

- 1st Place: $2,000 (1 project)
- 2nd Place: $1,000 (1 project)
- Builder Awards: $500 each (14 projects, $7,000 total)

Each project can win only one upfront prize. All prizes are paid in GNOT at the market price at the time prizes are sent, so winners can deploy their project on Gno.land mainnet. Where required for legal or compliance reasons, the Organizer may pay a prize in USDC of equal value instead.

# Builder Retention Prize

Winners who keep building can earn up to four times their prize. The $30,000 retention pool pays up to the amount of each winner's upfront prize at 3 months, and up to twice that amount at 6 months after winners are announced, by the judges' decision. For example, a $500 Builder Award can earn up to $1,500 more: $500 at month 3 and $1,000 at month 6.

- 1st Place (1 project): $2,000 upfront, up to $2,000 at month 3 and $4,000 at month 6, **$8,000 total**
- 2nd Place (1 project): $1,000 upfront, up to $1,000 at month 3 and $2,000 at month 6, **$4,000 total**
- Builder Awards (14 projects): $500 upfront each, up to $500 at month 3 and $1,000 at month 6, **$2,000 total each**

Judges review each project against these criteria:

- **Still live:** the realm works on mainnet at each checkpoint
- **Active development:** at least one release or mainnet deployment per month
- **Checkpoint update:** a form at months 3 and 6 with the deployment link, a demo, and usage numbers
- **Unique users:** 50 unique addresses by month 3 and 100 by month 6
- **Activity:** 500 transactions calling the project's realms by month 3 and 1,500 by month 6 (transactions that directly call your realm, not cross-realm calls from another realm)
- **Monthly active users:** 20 monthly active addresses by month 3 and 50 by month 6
- **Adoption:** at least one other project imports or uses it
- **Community size:** 200 followers or members across X, Telegram, or Discord by month 3, and 500 by month 6
- **Community activity:** at least two public project updates per month

Team funded wallets do not count toward usage. The Builder Retention Prize is not guaranteed, and any amount not awarded returns to the Organizer.

# Timeline

- **November 23, 01:00 UTC:** Submissions open
- **December 18, 01:00 UTC:** Submissions close
- **December 18 to 21:** Judging period
- **December 21:** Winners announced and contacted for KYC submissions
- **December 22:** KYC deadline for winners. KYC not completed by this date will delay payout.
- **December 23 to 24:** Prizes paid in GNOT (or USDC where required)

# Eligibility and Rules

- Open to individuals and teams worldwide, subject to sanctions and restricted jurisdiction screening. Participants must be at least 18, or the age of majority where they live.
- Pseudonymous builders can submit. Verification happens only for winners, before payout.
- Projects started before the program can enter if they meet the requirements above. A project can receive only one upfront prize.
- Projects must be deployed and working on the Gno.land testnet at the time you submit.
- You keep full ownership of your work. No equity, no IP assignment, no exclusivity.
- Project names cannot use the "Gno" prefix or any branding that implies an official connection to Gno.land. Projects that do may be disqualified.
- Employees and contractors of the Organizer and its affiliates, and judges, are not eligible for prizes.
- Program dates and award counts may be adjusted.

See the full Terms and Conditions below.

# Builder's Room

Join the #gnome-tavern-hackathon channel on the Gno.land Discord at [https://discord.gg/gnoland](https://discord.gg/gnoland) to ask questions, share progress, and help other builders.

# Resources

- Gno.land docs: [https://docs.gno.land](https://docs.gno.land)
- Getting started: [https://docs.gno.land/builders/getting-started](https://docs.gno.land/builders/getting-started)
- Networks (chain IDs and RPC endpoints): [https://docs.gno.land/resources/gnoland-networks](https://docs.gno.land/resources/gnoland-networks/)
- Testnet faucet: [https://faucet.gno.land](https://faucet.gno.land)
- Local development with gnodev: [https://docs.gno.land/resources/gnodev](https://docs.gno.land/resources/gnodev)
- Build with AI (gnomcp): [https://mcp.gno.dev](https://mcp.gno.dev)
- Adena (Wallet): [https://adena.app](https://adena.app)
- GnoScan (Explorer): [https://gnoscan.io](https://gnoscan.io)
- GnoSwap (DEX): [https://gnoswap.io](https://gnoswap.io)
- Gnosh AI: [https://gnosh.ai](https://gnosh.ai)
- Gno.land GitHub: [https://github.com/gnolang/gno](https://github.com/gnolang/gno)
- Awesome Gno: [https://github.com/gnoverse/awesome-gno](https://github.com/gnoverse/awesome-gno)
- Discord: [https://discord.gg/gnoland](https://discord.gg/gnoland)
- X: [https://twitter.com/_gnoland](https://twitter.com/_gnoland)

# About Gno.land

Gno.land is a Layer 1 smart contract platform built on Gno, an interpreted version of Go, developed by Jae Kwon, co-founder of Tendermint and Cosmos. Gnome Tavern is organized by GnoLand (BVI) Limited.

# Disclosures

Prizes are not an investment, and nothing here is financial advice. GNOT is volatile and its value may fall. The testnet may be reset or unavailable at any time. You are responsible for securing your wallet and private keys.

# Terms and Conditions

These terms and conditions ("Terms") apply to the Gnome Tavern hackathon (the "Hackathon"), organized by GnoLand (BVI) Limited (the "Organizer," "we," or "us") and hosted on DoraHacks. DoraHacks provides the hosting platform only. It is not a sponsor of, and is not affiliated with or responsible for, the Hackathon. By registering for the Hackathon or submitting a project, you agree to these Terms and to the DoraHacks terms of service.

**1. Eligibility.** The Hackathon is open to individuals and teams worldwide. Participants must be at least 18 years old, or the age of majority where they live if that is higher. You may not participate if you are located in, or ordinarily resident in, a country or region subject to comprehensive sanctions, including Cuba, Iran, North Korea, Syria, and the Crimea, Donetsk, and Luhansk regions of Ukraine, or if you appear on any sanctions list maintained by the United Nations, the United States, the European Union, the United Kingdom, or any other relevant government. Employees and contractors of the Organizer and its affiliates, and Hackathon judges, are not eligible for prizes. If you participate as a team, every team member must meet these requirements. The Hackathon is void where prohibited by law.

**2. Submission Requirements.** Every submission must be deployed and working on the Gno.land testnet, with the deployment link included. It must also link a public code repository, include a genuine Gno component such as a realm or package, and include a README and a demo showing the project working. Design mockups, slides, concepts, and code that is not deployed do not qualify. Project names may not use the "Gno" prefix or any name or branding that implies an official connection to Gno.land. This protects users from thinking a project is run or endorsed by Gno.land. Projects that use the prefix may be disqualified. You may participate under a pseudonym. To receive a prize, winners must disclose their legal identity to the Organizer and complete verification under Section 6. Projects started before the Hackathon may be submitted if they meet these requirements. Each project may be submitted only once, and a team may submit more than one distinct project.

**3. Original Work.** Submissions must be your own work. Open source libraries and third party components may be used if their licenses allow it and they are credited. Duplicate, copied, or mass generated entries will be disqualified.

**4. Judging.** Gno.land team members review submissions in their areas of expertise and score them on technical quality, user appeal, creativity, and docs and demo. Judges' decisions are final and binding. The Organizer may award fewer prizes than listed, or none, if there are not enough qualifying submissions. If submissions are tied, the judges decide the final ranking.

**5. Prizes.** The total prize pool is US$40,000, paid in GNOT: US$10,000 in upfront prizes (1st Place US$2,000; 2nd Place US$1,000; 14 Builder Awards of US$500 each) and up to US$30,000 in Builder Retention Prizes. Each project can win only one upfront prize. Winners who keep building can also earn a Builder Retention Prize of up to three times the value of their upfront prize: up to that value reviewed 3 months after winners are announced, and up to twice that value reviewed 6 months after. Judges decide these awards based on whether the project is live on mainnet, actively developed, used, and adopted. The Builder Retention Prize is not guaranteed, and any amount not awarded returns to the Organizer. Prizes are paid in GNOT at the market price at the time prizes are sent, as determined by the Organizer from a publicly available price source. Where required for legal or compliance reasons, the Organizer may instead pay a prize in USDC of equal value. Prizes are not transferable, and winners cannot request a different form of payment or exchange a prize for cash. Team prizes are paid to one wallet provided by the team, and the team is responsible for splitting them. Winners must provide a Gno.land wallet address and complete verification within 30 days of being notified. A prize that is not claimed within that time is forfeited and returns to the Organizer. Winners who do not complete verification by December 22, 2026 will have their payout delayed.

**6. Verification and Taxes.** Winners must complete identity verification (KYC) before receiving a prize. The Organizer may withhold a prize if verification is not completed or if paying it would break any law. Winners are responsible for any taxes on their prizes. The Organizer may request tax documentation from winners before paying a prize, such as IRS Form W-9 (US persons) or Form W-8BEN (non-US persons) for individuals, or Form W-9 (US entities) or Form W-8BEN-E (non-US entities) for a company or other entity. A prize may be withheld until any requested forms are provided, and the Organizer may withhold or report taxes where required by law. Verification is handled by the Organizer outside DoraHacks. Personal information collected for the Hackathon, including your country of residence, contact details, and verification documents, is used only to run the Hackathon, verify winners, pay prizes, and meet legal obligations.

**7. Intellectual Property.** You keep full ownership of your project. The Organizer takes no equity, IP assignment, or exclusivity. By submitting, you grant the Organizer a nonexclusive, worldwide, royalty free license to display your project's name, description, screenshots, demo, and repository link for judging and promoting the Hackathon and Gno.land. Code deployed to the Gno.land network is also subject to the Gno.land Network Interaction Terms and Contributor License Agreement. By submitting, you confirm that you have the right to submit the project and that it does not infringe anyone else's intellectual property or other rights. You also allow judges to access, run, and test your submission for judging, and you agree that the Organizer may announce winners' project names, team names or handles, and prizes.

**8. Code of Conduct and Disqualification.** Participants must act with honesty and respect. Plagiarism, harassment, manipulating usage numbers, submitting malicious code, or providing false information will result in disqualification and loss of any prize. You may withdraw at any time, but withdrawn submissions will not be judged.

**9. Risks.** Prizes are not an investment, and nothing from the Organizer is financial advice. GNOT is volatile and its value may fall. The testnet may be reset or unavailable at any time. You are responsible for securing your wallet and private keys. You are also responsible for making sure you can legally receive and hold GNOT, or USDC if your prize is paid in USDC under Section 5, where you live.

**10. Liability.** The Hackathon is provided "as is" and "as available," without warranties of any kind. To the fullest extent permitted by law, the Organizer and its affiliates are not liable for any loss or damages of any kind arising from or related to the Hackathon, including technical issues, DoraHacks outages, testnet resets, lost data or funds, or changes in the value of GNOT. By participating, you release the Organizer and its affiliates from any such claims. This does not affect any prize awarded to you under these Terms, or any liability that cannot be excluded by law. You agree to indemnify the Organizer against claims arising from your submission or your breach of these Terms.

**11. Changes and Cancellation.** The Organizer may change the rules, timeline, prizes, or number of awards, or cancel the Hackathon, at its discretion. Changes will be posted on the DoraHacks page.

**12. Governing Law.** These Terms are governed by the laws of the British Virgin Islands, and disputes will be resolved by arbitration in the British Virgin Islands. Disputes will be resolved on an individual basis only, and not as a class or collective action.

**13. Contact.** GnoLand (BVI) Limited, 2nd Floor, Jayla Place, P.O. Box 216, Road Town, Tortola, British Virgin Islands VG1110. Email: [legal@newtendermint.org](mailto:legal@newtendermint.org)

**14. General.** If any part of these Terms is found unenforceable, the rest remains in effect. These Terms and the DoraHacks terms of service are the entire agreement about the Hackathon, and if they conflict, these Terms apply to the Hackathon. If these Terms are translated, the English version controls. Nothing in these Terms creates a partnership, employment, or agency relationship between you and the Organizer.

</details>

**Risk:** Onyx or its faucet may falter, and public chain history cannot certify physical work. Fund early, use chain receipts and local rehearsal as supporting evidence (not a substitute for the required live link), and present clearance as an independent attestation rather than a safety guarantee.