"""Direct-mode tests for contracts/verdictvault-studionet.py.

Runs the real contract in plain Python against the stub genlayer module
(web fetch + LLM mocked). Covers: case creation validation, role
enforcement (respondent-only defense, loser-only appeal), the full
lifecycle open -> defended -> adjudicated -> appealed -> final,
reputation credited exactly once, consensus disagreement rejection,
off-list winner rejection, and view methods.

Run: python3 tests/test_verdictvault_direct.py
"""

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / "stubs"))

spec = importlib.util.spec_from_file_location(
    "verdictvault", ROOT / "contracts" / "verdictvault-studionet.py"
)
vv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vv)

import genlayer as gl  # noqa: E402

CLAIMANT = "0x98D18249C80B2b928C8961C44d315E1470acbeE1"
RESPONDENT = "0x1111111111111111111111111111111111111111"
STRANGER = "0x2222222222222222222222222222222222222222"
URLS = "https://en.wikipedia.org/wiki/Ethereum\nhttps://ethereum.org/en/what-is-ethereum/"

PASSED, FAILED = [], []


def check(name, fn):
    try:
        fn()
    except Exception as exc:
        FAILED.append((name, repr(exc)))
        print(f"FAIL {name}: {exc!r}")
    else:
        PASSED.append(name)
        print(f"PASS {name}")


def fresh():
    gl.nondet.web.render_result = "Ethereum is a blockchain; its native token is ETH."
    gl.nondet.web.calls.clear()
    gl.nondet.prompt_results.clear()
    gl.nondet.prompt_calls.clear()
    gl.message.sender_address = CLAIMANT
    c = vv.VerdictVault()
    for f in (
        "case_title", "case_claim", "case_claimant", "case_respondent",
        "case_claim_evidence", "case_defense", "case_defense_evidence",
        "case_status", "case_winner", "case_confidence",
        "case_award_percent", "case_reasoning", "case_key_evidence",
        "case_appeal_grounds", "case_appeal_evidence", "case_appealed_by",
        "case_rounds", "rep_wins", "rep_losses", "rep_appeals_won",
    ):
        setattr(c, f, vv.gl.storage.TreeMap())
    return c


def expect_raises(fn, fragment=""):
    try:
        fn()
    except Exception as exc:
        if fragment and fragment not in str(exc):
            raise AssertionError(f"error {exc!r} lacks {fragment!r}")
        return
    raise AssertionError("expected exception")


def verdict(winner="claimant", conf=90, award=100):
    return {"winner": winner, "confidence": conf, "award_percent": award,
            "reasoning": "Evidence supports the claimant.",
            "key_evidence": "Native token is ETH."}


def test_create_and_views():
    c = fresh()
    cid = c.create_case("ETH native token", "ETH is Ethereum's native token.",
                        RESPONDENT, URLS)
    assert cid == 0 and c.get_case_count() == 1
    got = c.get_case(0)
    assert got["status"] == "open" and got["claimant"] == CLAIMANT.lower()
    assert got["respondent"] == RESPONDENT
    assert c.list_cases() == {"0": "open/-"}
    assert c.get_stats() == {"total_cases": 1, "final_cases": 0}


def test_create_validation():
    c = fresh()
    expect_raises(lambda: c.create_case("", "x", RESPONDENT, URLS), "title")
    expect_raises(lambda: c.create_case("t", "", RESPONDENT, URLS), "claim")
    expect_raises(lambda: c.create_case("t", "x", CLAIMANT, URLS), "differ")
    expect_raises(lambda: c.create_case("t", "x", RESPONDENT, ""), "evidence")
    expect_raises(lambda: c.create_case("t", "x", RESPONDENT, "ftp://a.b"), "http")
    many = "\n".join(["https://a.example"] * 4)
    expect_raises(lambda: c.create_case("t", "x", RESPONDENT, many), "at most 3")
    assert c.get_case_count() == 0


def test_defense_role_enforcement():
    c = fresh()
    c.create_case("t", "claim", RESPONDENT, URLS)
    expect_raises(lambda: c.submit_defense(0, "no", ""), "respondent")
    gl.message.sender_address = RESPONDENT
    assert c.submit_defense(0, "ETH is not native.", "https://example.com/x") == "defended"
    expect_raises(lambda: c.submit_defense(0, "again", ""), "open")


def test_adjudicate_and_accept_reputation():
    c = fresh()
    c.create_case("t", "claim", RESPONDENT, URLS)
    gl.nondet.prompt_results = [verdict(), verdict()]
    assert c.adjudicate(0) == "claimant"
    got = c.get_case(0)
    assert got["status"] == "adjudicated" and got["award_percent"] == 100
    assert got["confidence"] == 90 and got["rounds"] == 1
    # 2 evidence URLs fetched by leader + validator
    assert len(gl.nondet.web.calls) == 4
    expect_raises(lambda: c.adjudicate(0), "not awaiting")
    gl.message.sender_address = STRANGER
    expect_raises(lambda: c.accept_verdict(0), "party")
    gl.message.sender_address = RESPONDENT
    assert c.accept_verdict(0) == "final"
    assert c.get_reputation(CLAIMANT)["wins"] == 1
    assert c.get_reputation(RESPONDENT)["losses"] == 1
    assert c.get_stats()["final_cases"] == 1
    expect_raises(lambda: c.accept_verdict(0), "adjudicated")


def test_appeal_flow_reverses_and_credits_once():
    c = fresh()
    c.create_case("t", "claim", RESPONDENT, URLS)
    gl.nondet.prompt_results = [verdict(), verdict()]
    c.adjudicate(0)
    # winner cannot appeal; loser can
    expect_raises(lambda: c.appeal(0, "unfair", ""), "losing")
    gl.message.sender_address = RESPONDENT
    assert c.appeal(0, "New evidence.", "https://example.com/new") == "appealed"
    gl.nondet.prompt_results = [
        verdict("respondent", 80, 0), verdict("respondent", 75, 10)]
    assert c.final_adjudicate(0) == "respondent"
    got = c.get_case(0)
    assert got["status"] == "final" and got["rounds"] == 2
    assert c.get_reputation(RESPONDENT)["wins"] == 1
    assert c.get_reputation(RESPONDENT)["appeals_won"] == 1
    assert c.get_reputation(CLAIMANT)["losses"] == 1
    assert c.get_stats()["final_cases"] == 1


def test_inconclusive_no_reputation_no_appeal():
    c = fresh()
    c.create_case("t", "claim", RESPONDENT, URLS)
    gl.nondet.prompt_results = [verdict("inconclusive", 40, 50)] * 2
    assert c.adjudicate(0) == "inconclusive"
    gl.message.sender_address = RESPONDENT
    expect_raises(lambda: c.appeal(0, "retry", ""), "inconclusive")
    assert c.accept_verdict(0) == "final"
    assert c.get_reputation(CLAIMANT)["wins"] == 0
    assert c.get_reputation(RESPONDENT)["losses"] == 0


def test_consensus_disagreement_rejected():
    c = fresh()
    c.create_case("t", "claim", RESPONDENT, URLS)
    gl.nondet.prompt_results = [verdict("claimant"), verdict("respondent", 80, 0)]
    expect_raises(lambda: c.adjudicate(0), "disagreed")
    assert c.get_case(0)["status"] == "open"


def test_award_band_disagreement_rejected():
    c = fresh()
    c.create_case("t", "claim", RESPONDENT, URLS)
    gl.nondet.prompt_results = [verdict("claimant", 90, 100),
                                verdict("claimant", 90, 30)]
    expect_raises(lambda: c.adjudicate(0), "band")
    assert c.get_case(0)["status"] == "open"


def test_off_list_winner_and_bad_ranges_rejected():
    c = fresh()
    c.create_case("t", "claim", RESPONDENT, URLS)
    gl.nondet.prompt_results = [verdict("nobody"), verdict("nobody")]
    expect_raises(lambda: c.adjudicate(0), "consensus failed")
    gl.nondet.prompt_results = [verdict("claimant", 101, 100)] * 2
    expect_raises(lambda: c.adjudicate(0), "consensus failed")
    gl.nondet.prompt_results = [verdict("claimant", 90, 150)] * 2
    expect_raises(lambda: c.adjudicate(0), "consensus failed")
    assert c.get_case(0)["status"] == "open"


def test_unknown_case_guards():
    c = fresh()
    expect_raises(lambda: c.get_case(7), "does not exist")
    expect_raises(lambda: c.adjudicate(7), "does not exist")
    expect_raises(lambda: c.appeal(7, "x", ""), "does not exist")



def test_mixed_case_respondent_reputation_not_split():
    """Reviewer regression: mixed-case respondent wins; lowercase query
    must see the win (one canonical lowercase identity)."""
    c = fresh()
    mixed = "0xAbCdEf0123456789AbCdEf0123456789AbCdEf01"
    c.create_case("t", "claim", mixed, URLS)
    assert c.get_case(0)["respondent"] == mixed.lower()
    gl.message.sender_address = mixed.lower()  # auth: any spelling
    assert c.submit_defense(0, "defense", "") == "defended"
    gl.nondet.prompt_results = [verdict("respondent", 90, 0)] * 2
    assert c.adjudicate(0) == "respondent"
    gl.message.sender_address = mixed  # accept, mixed spelling
    assert c.accept_verdict(0) == "final"
    for spelling in (mixed, mixed.lower(), mixed.upper().replace("0X", "0x")):
        rep = c.get_reputation(spelling)
        assert rep["wins"] == 1 and rep["losses"] == 0, (spelling, rep)
    assert c.get_reputation(CLAIMANT.lower())["losses"] == 1


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            check(name, fn)
    print(f"\n{len(PASSED)} passed, {len(FAILED)} failed")
    sys.exit(1 if FAILED else 0)
