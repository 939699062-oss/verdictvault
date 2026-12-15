# Portal reply — address-case fix (paste into “你做了哪些更改？”)

Fixed and redeployed - thank you.

Root cause: authorization compared addresses case-insensitively, but party identities and reputation keys were stored as submitted, so a mixed-case respondent's win was credited under that spelling and a lowercase reputation query missed it.

Fix: one canonical identity everywhere - `_norm()` (strip + lowercase) is applied to the sender, the respondent before storage, `appealed_by`, every reputation credit, and `get_reputation(address)` queries. Mixed-case and lowercase spellings are now the same address for authorization, storage, and the reputation ledger.

New contract (Studionet): 0xB8F3cCEfDAa1C5178ED2c7ce4b954e677a6b8935
https://explorer-studio.genlayer.com/address/0xB8F3cCEfDAa1C5178ED2c7ce4b954e677a6b8935
Studio: https://studio.genlayer.com/?import-contract=0xB8F3cCEfDAa1C5178ED2c7ce4b954e677a6b8935
GitHub: https://github.com/939699062-oss/verdictvault

Verified: regression test reproduces your exact scenario (mixed-case respondent, defense filed with lowercase spelling, respondent win finalized, reputation queried mixed/lower/upper all show wins=1) - 11/11 tests pass. Live on the new contract: Case #0 adjudicated claimant win confidence 97, accepted to final, reputation wins=1; Case #1 opened with a mixed-case respondent is stored lowercase and mixed/lowercase reputation queries agree (case-fix-check.json in repo).

用户只需：1) 粘贴上面英文回复；2) 提交里合约/部署链接换新地址；3) 保存重交。其他字段不用改。
