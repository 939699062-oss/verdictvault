# Portal submission packet — VerdictVault (Projects type, 20–4,000 pts)

Built 2026-12-14. Deployed and live-checked on Studionet. **Not submitted**
— the user submits himself in Portal (OKX wallet login). Field limits below
follow the 7-section Project form verified for PriceCheck.

## Section 01 — Identity
- **Logo:** upload `submission/verdictvault-logo.png` (1024×1024 PNG, scales icon)
- **Project name:** `VerdictVault`

## Section 02 — One-liner (301 chars, limit 1000)
`VerdictVault is an AI-arbitrated dispute court on GenLayer: two parties file statements and public evidence, validators fetch every source and reach consensus on a structured verdict (winner, confidence, award split), the loser may appeal once, and final outcomes update an on-chain reputation ledger.`

## Section 03 — Expected result (151 chars, limit 180)
`Case #0 live on Studionet: validators weighed Wikipedia + ethereum.org, verdict claimant, confidence 97, award 100%, status final, reputation credited.`

## Section 04 — Demo video URL (YouTube/X HTTPS only)
- File ready: `submission/verdictvault-demo.mp4` (48 s, 1280×720, 6 slides).
- Upload to YouTube (unlisted OK) or post on X, paste the link. Local paths are rejected.

## Section 05 — How it works (steps)
1. **Title:** `Open a case and file evidence`
   **Description:** `The claimant calls create_case(title, claim, respondent, evidence_urls) with up to 3 public evidence URLs. The named respondent — and only the respondent — files a defense statement with up to 3 counter-evidence URLs via submit_defense. Roles and the five-state lifecycle (open, defended, adjudicated, appealed, final) are enforced on-chain.`
2. **Title:** `Validators adjudicate from all sources`
   **Description:** `adjudicate(case_id) makes validators fetch every evidence page from both sides and ask an LLM to weigh them. Consensus (Equivalence Principle, comparative) requires the same winner and the same 25-point award band. The stored verdict is structured: winner, confidence 0-100, award_percent 0-100 for partial awards, reasoning, and the single most decisive key evidence.`
3. **Title:** `Appeal once, then reputation`
   **Description:** `The losing party may appeal once with grounds and up to 3 new evidence URLs; final_adjudicate re-runs the court with the first verdict in context. Either party may instead accept the verdict. When a case becomes final, wins/losses/appeals-won are credited exactly once to an on-chain reputation ledger readable via get_reputation.`

## Section 06 — Verification outcome (233 chars, limit 500) + deployment
`Deployed on Studionet (61999): 0xB8F3cCEfDAa1C5178ED2c7ce4b954e677a6b8935. Case #0 adjudicated from 2 evidence sources: winner claimant, confidence 97, award 100%, accepted to final, reputation wins=1. Direct-mode tests 11/11 passed.`
- **Deployment URL (environment: studio):** `https://explorer-studio.genlayer.com/address/0xB8F3cCEfDAa1C5178ED2c7ce4b954e677a6b8935`
- **Contract link (Studio import):**
  `https://studio.genlayer.com/?import-contract=0xB8F3cCEfDAa1C5178ED2c7ce4b954e677a6b8935`

## Section 07 — Project links
- **Website (required):** GitHub repo URL once pushed (structure is GitHub-ready;
  suggested name `verdictvault` under the user's account). Until then, do not
  submit — the form requires a website link.
- **GitHub:** same repo URL. X/Discord/Telegram optional.

## Evidence URLs (Intelligent Contracts type, if used instead)
1. Studio: `https://studio.genlayer.com/?import-contract=0xB8F3cCEfDAa1C5178ED2c7ce4b954e677a6b8935`
2. Explorer: `https://explorer-studio.genlayer.com/address/0xB8F3cCEfDAa1C5178ED2c7ce4b954e677a6b8935`
3. GitHub repo (once pushed)

## Live evidence (Studionet, chain 61999, only test GEN)
| Item | Value |
|---|---|
| Contract | `0xB8F3cCEfDAa1C5178ED2c7ce4b954e677a6b8935` |
| Deploy tx | `0x2eda6dab02df67b86ab1585a19f22fce4f6194e9fc9a525eda016e0983c2d92d` |
| create_case tx | `0x150f8e66974b494c3c4bb0afac804f15286a311d37b7c1458ba4dd3e83ce23df` |
| adjudicate tx | `0x390a0ad65a321e38b9230e99129fb587a4e4cd911c0e93f9f978fcc0f2ea0be1` |
| accept_verdict tx | `0x5b126104ba60b958cd181b0e4ffd8ef0223d69558d8c7ddd8478205368870b1f` |
| Deployer/claimant | `0x98D18249C80B2b928C8961C44d315E1470acbeE1` |

Case #0 — "Is ETH the native token of Ethereum?" Evidence: Wikipedia +
ethereum.org. Verdict: **winner claimant, confidence 97, award_percent 100**,
key evidence quotes both sources; accepted → status `final`;
`get_reputation(claimant)` = wins 1; `get_stats()` = 1 total / 1 final.
Full record: `../deploy-result-studionet.json`.

## Why this should score above FactCheck (50) / PriceCheck (240)
Complete application, not a template checker: multi-party roles, guarded
five-state lifecycle, up to 6+3 evidence sources weighed together,
structured partial-award verdicts, an appeal round, a persistent reputation
ledger, a frontend reading live chain data, 10 direct-mode tests, demo
video and logo. Suggested tags: primary as in form; topics: dispute
resolution / arbitration, reputation, escrow infrastructure (pick closest
available in the form).

## Files
`contracts/verdictvault-studionet.py` · `frontend/index.html` ·
`deploy-studionet.mjs` · `deploy-result-studionet.json` ·
`tests/test_verdictvault_direct.py` (10/10) · `README.md` ·
`submission/verdictvault-logo.png` · `submission/verdictvault-demo.mp4`

## Remaining user steps
1. Push repo to GitHub (website field), upload demo mp4 to YouTube/X.
2. Portal → Projects form → paste sections above, upload logo, check reCAPTCHA, submit.
