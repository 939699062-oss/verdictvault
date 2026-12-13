# VerdictVault — AI-Arbitrated On-Chain Dispute Court

A complete GenLayer **Projects**-type application: an Intelligent Contract
that runs a two-party dispute court on Studionet, plus a static frontend
that reads the live court record from chain.

## Why this exists

Escrow, freelance milestones, and prediction markets all break on the same
question: *who decides what actually happened off-chain?* A plain smart
contract cannot read the web or weigh evidence. VerdictVault turns
GenLayer validators into the court: both sides file statements and public
evidence URLs, validators fetch every source, an LLM weighs them, and
consensus produces a structured, appealable verdict — with a reputation
ledger that makes outcomes portable across applications.

## Architecture

```
frontend/index.html          static UI, reads cases via genlayer-js (esm.sh)
contracts/
  verdictvault-studionet.py  the Intelligent Contract (pinned v0.2.5 runner)
deploy-studionet.mjs         schema / deploy / live-check (genlayer-js 2.2.0)
tests/                       direct-mode tests (stub genlayer, mocked web+LLM)
submission/SUBMISSION.md     paste-ready Portal Project-form packet
```

### Case lifecycle (state machine, role-guarded)

```
open ──submit_defense (respondent only)──▶ defended
  └────────────── adjudicate ────────────────┘
                       ▼
                  adjudicated ──appeal (loser only, once)──▶ appealed
                       │                                        │
                accept_verdict                          final_adjudicate
                       └──────────────▶ final ◀─────────────────┘
```

### Advanced features (vs. a single-question checker)

- **Multi-party roles** enforced on-chain (claimant / respondent / loser-only appeal).
- **Multi-source evidence**: up to 3 URLs per side (+3 on appeal), all fetched
  and weighed together, per-source truncation, untrusted-data prompt framing.
- **Structured verdict**: `winner` + `confidence` 0–100 + `award_percent`
  0–100 (partial awards), `reasoning`, `key_evidence`.
- **Appeal round**: new evidence, prior verdict + grounds in context.
- **Reputation ledger**: wins / losses / appeals-won per address, credited
  exactly once at `final`; inconclusive verdicts credit neither side.
- **Consensus**: `gl.eq_principle.prompt_comparative` — validators must agree
  on the winner and on the award's 25-point band; off-list winners and
  out-of-range numbers raise `UserError` and are never stored.

## Contract API

| Method | Type | Description |
|---|---|---|
| `create_case(title, claim, respondent, evidence_urls)` | write | Open a case (≤3 URLs, newline-separated) |
| `submit_defense(case_id, defense, evidence_urls)` | write | Respondent-only defense |
| `adjudicate(case_id)` | write | Round-1 verdict (web + LLM consensus) |
| `appeal(case_id, grounds, evidence_urls)` | write | Loser-only, once |
| `final_adjudicate(case_id)` | write | Appeal verdict → final + reputation |
| `accept_verdict(case_id)` | write | Party accepts round-1 verdict → final |
| `get_case(case_id)` / `list_cases()` / `get_case_count()` | view | Case record(s) |
| `get_reputation(address)` / `get_stats()` | view | Trust score / court totals |

## Run it

```bash
python3 tests/test_verdictvault_direct.py   # 10 direct-mode tests
node deploy-studionet.mjs all               # schema + deploy + live case
# frontend: set window.VERDICTVAULT_CONTRACT, serve frontend/ statically
```

Deployment evidence (address, tx hashes, live verdict) is recorded in
`deploy-result-studionet.json` and summarized in `submission/SUBMISSION.md`.
Only test GEN on Studionet (chain 61999); no real funds anywhere.
