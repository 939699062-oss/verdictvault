/* Deploy + live-check VerdictVault on GenLayer Studionet (chain 61999).
 * Usage: node deploy-studionet.mjs [schema|deploy|check|all]
 * Agent wallet key read from ~/.arguedotfun/.privkey, never printed.
 * Only test GEN. Results -> deploy-result-studionet.json (no secrets).
 */
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { homedir } from "node:os";
import { createClient, createAccount } from "genlayer-js";
import { studionet } from "genlayer-js/chains";
import { ExecutionResult } from "genlayer-js/types";

const WALLET_ADDRESS = "0x98D18249C80B2b928C8961C44d315E1470acbeE1";
const CONTRACT_PATH = new URL("./contracts/verdictvault-studionet.py", import.meta.url);
const RESULT_PATH = new URL("./deploy-result-studionet.json", import.meta.url);

// Live case #0: a factual dispute with two independent public sources.
const CASE = {
  title: "Is ETH the native token of Ethereum?",
  claim:
    "ETH (ether) is the native cryptocurrency of the Ethereum blockchain, " +
    "used to pay transaction fees (gas) on the network. The respondent " +
    "claims ETH is merely an ERC-20 token issued by a company.",
  respondent: "0x1111111111111111111111111111111111111111",
  evidence:
    "https://en.wikipedia.org/wiki/Ethereum\n" +
    "https://ethereum.org/en/what-is-ethereum/",
};

function loadAccount() {
  const raw = readFileSync(`${homedir()}/.arguedotfun/.privkey`, "utf8").trim();
  const account = createAccount(raw.startsWith("0x") ? raw : `0x${raw}`);
  if (account.address.toLowerCase() !== WALLET_ADDRESS.toLowerCase())
    throw new Error("private key does not match expected wallet");
  return account;
}
const loadResult = () =>
  existsSync(RESULT_PATH)
    ? JSON.parse(readFileSync(RESULT_PATH, "utf8"))
    : { network: "studionet", chain_id: 61999, wallet: WALLET_ADDRESS };
const saveResult = (r) => writeFileSync(RESULT_PATH, JSON.stringify(r, null, 2) + "\n");
const feesFor = (e) => ({
  distribution: e.distribution,
  ...(e.messageAllocations ? { messageAllocations: e.messageAllocations } : {}),
  feeValue: e.feeValue,
});

async function waitFinal(client, hash, label) {
  console.log(`[${label}] waiting for finalization of ${hash} ...`);
  const receipt = await client.waitForFinalization({ hash, interval: 10000, retries: 180 });
  const ok = receipt.txExecutionResultName === ExecutionResult.FINISHED_WITH_RETURN;
  console.log(`[${label}] execution: ${receipt.txExecutionResultName} (success=${ok})`);
  return { receipt, ok };
}

async function write(client, account, address, functionName, args, nondet = false) {
  const estimate = nondet
    ? await client.estimateTransactionFees({
        leaderTimeunitsAllocation: 300n,
        validatorTimeunitsAllocation: 500n,
      })
    : await client.estimateTransactionFeesForWrite({
        account, address, functionName, args,
      });
  const hash = await client.writeContract({
    account, address, functionName, args, fees: feesFor(estimate),
  });
  console.log(`[${functionName}] tx:`, hash);
  const { receipt, ok } = await waitFinal(client, hash, functionName);
  if (!ok) {
    console.log(JSON.stringify(receipt, null, 2).slice(0, 4000));
    throw new Error(`${functionName} did not execute successfully`);
  }
  return hash;
}

async function main() {
  const step = process.argv[2] || "all";
  const account = loadAccount();
  console.log("wallet:", account.address);
  const client = createClient({ chain: studionet, account });
  const result = loadResult();
  const code = readFileSync(CONTRACT_PATH);

  if (step === "schema" || step === "all") {
    const schema = await client.getContractSchemaForCode(code);
    console.log("[schema] OK:", JSON.stringify(schema).slice(0, 2000));
    result.schema_checked_at = new Date().toISOString();
    saveResult(result);
  }

  if (step === "deploy" || step === "all") {
    const estimate = await client.estimateTransactionFees({
      leaderTimeunitsAllocation: 100n,
      validatorTimeunitsAllocation: 200n,
    });
    const hash = await client.deployContract({
      account, code, args: [], fees: feesFor(estimate),
    });
    console.log("[deploy] tx:", hash);
    result.deploy_tx_hash = hash;
    saveResult(result);
    const { receipt, ok } = await waitFinal(client, hash, "deploy");
    const address = receipt?.data?.contract_address || receipt?.contract_address || null;
    console.log("[deploy] contract:", address);
    result.contract_address = address;
    result.deploy_success = ok;
    saveResult(result);
    if (!ok || !address) throw new Error("deployment failed");
  }

  if (step === "check" || step === "all") {
    const address = result.contract_address;
    if (!address) throw new Error("deploy first");
    const countBefore = await client.readContract({
      address, functionName: "get_case_count", args: [],
    });
    const caseId = Number(countBefore);
    console.log("[check] new case id:", caseId);
    result.create_case_tx_hash = await write(client, account, address,
      "create_case", [CASE.title, CASE.claim, CASE.respondent, CASE.evidence]);
    saveResult(result);
    result.adjudicate_tx_hash = await write(client, account, address,
      "adjudicate", [BigInt(caseId)], true);
    saveResult(result);
    const verdict = await client.readContract({
      address, functionName: "get_case", args: [caseId],
    });
    console.log("[check] case:", JSON.stringify(verdict, null, 2));
    result.accept_tx_hash = await write(client, account, address,
      "accept_verdict", [BigInt(caseId)]);
    const finalCase = await client.readContract({
      address, functionName: "get_case", args: [caseId],
    });
    const reputation = await client.readContract({
      address, functionName: "get_reputation", args: [WALLET_ADDRESS],
    });
    const stats = await client.readContract({
      address, functionName: "get_stats", args: [],
    });
    console.log("[check] final:", JSON.stringify({ finalCase, reputation, stats }, null, 2));
    result.live_check = { case_id: caseId, ...CASE, verdict: finalCase, reputation, stats };
    saveResult(result);
  }
  console.log("DONE. Result saved to deploy-result-studionet.json");
}

main().catch((err) => {
  console.error("ERROR:", err?.message || err);
  process.exit(1);
});
