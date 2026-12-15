/* Live check: mixed-case respondent is stored lowercase and reputation
 * queries agree across spellings. Test GEN only, key never printed. */
import { readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { createClient, createAccount } from "genlayer-js";
import { studionet } from "genlayer-js/chains";
import { ExecutionResult } from "genlayer-js/types";

const result = JSON.parse(readFileSync(new URL("./deploy-result-studionet.json", import.meta.url), "utf8"));
const address = result.contract_address;
const raw = readFileSync(`${homedir()}/.arguedotfun/.privkey`, "utf8").trim();
const account = createAccount(raw.startsWith("0x") ? raw : `0x${raw}`);
const client = createClient({ chain: studionet, account });
const MIXED = "0xAbCdEf0123456789AbCdEf0123456789AbCdEf01";

const count = Number(await client.readContract({ address, functionName: "get_case_count", args: [] }));
const estimate = await client.estimateTransactionFeesForWrite({
  account, address, functionName: "create_case",
  args: ["Address case check", "Normalization check case.", MIXED, "https://en.wikipedia.org/wiki/Ethereum"],
});
const hash = await client.writeContract({
  account, address, functionName: "create_case",
  args: ["Address case check", "Normalization check case.", MIXED, "https://en.wikipedia.org/wiki/Ethereum"],
  fees: { distribution: estimate.distribution, feeValue: estimate.feeValue,
    ...(estimate.messageAllocations ? { messageAllocations: estimate.messageAllocations } : {}) },
});
const receipt = await client.waitForFinalization({ hash, interval: 10000, retries: 180 });
if (receipt.txExecutionResultName !== ExecutionResult.FINISHED_WITH_RETURN)
  throw new Error("create_case failed: " + receipt.txExecutionResultName);
const kase = await client.readContract({ address, functionName: "get_case", args: [count] });
const repMixed = await client.readContract({ address, functionName: "get_reputation", args: [MIXED] });
const repLower = await client.readContract({ address, functionName: "get_reputation", args: [MIXED.toLowerCase()] });
const out = { contract: address, case_id: count, tx: hash, respondent_stored: kase.respondent,
  claimant_stored: kase.claimant, rep_mixed: repMixed, rep_lower: repLower,
  ok: kase.respondent === MIXED.toLowerCase() && JSON.stringify(repMixed) === JSON.stringify(repLower) };
writeFileSync(new URL("./case-fix-check.json", import.meta.url),
  JSON.stringify(out, (k, v) => (typeof v === "bigint" ? v.toString() : v), 2) + "\n");
console.log(JSON.stringify(out, (k, v) => (typeof v === "bigint" ? v.toString() : v), 2));
if (!out.ok) process.exit(1);
