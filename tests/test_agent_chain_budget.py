"""Tier 1 — what an agent reads before it knows what binds it — has a total, not just per-file, cap.

`tests/test_doc_size_budget.py` bounds each standing doc. That cannot hold the number the caller
actually pays: six files each comfortably under their own ceiling summed to **66,500 tokens** when
133 was written, against a Pillar-1 promise of *"a token cost low enough that an agent can afford to
ask"*. So the sum is the thing to bound, and the split that buys it has to be load-bearing rather
than decorative — hence the second test below.

Both numbers are derived from `AGENTS.md`'s own two lists via `scripts/agent_chain_cost.py`, never
listed here (R6.7), and counted with `estimate_tokens`, the one definition site.
"""

from pathlib import Path

from code_atlas.tokens import estimate_tokens
from scripts.agent_chain_cost import chain, consult_only

REPO = Path(__file__).resolve().parent.parent

# 133's measurable goal. 49,572 before this ticket (134 had already pruned 66,500 to it); 22,229
# after.
# 25,000 -> 25,150 on 2026-08-28 (task 175): the whole 150 is CONVENTION's argued raise — see
# tests/test_doc_size_budget.py. No other tier-1 file grew, and 175 pruned before asking.
# 25,150 -> 25,200 on 2026-08-30 (tickets 192/194/195): three BACKLOG rows landed at once, which is
# more than one ticket's headroom. Pruned first, per R7.6 and 175's precedent: a follow-up pointing
# at a list that no longer exists was removed, and 043's two duplicate-declaration follow-ups were
# consolidated into one. Those recovered 84 of the 110; the residue is the three rows themselves.
# 25,200 -> 25,300 on 2026-09-01 (tickets 200/201/202): three open BACKLOG rows again, and this
# time the prior pass had already taken the restatement — the argument is in
# tests/test_doc_size_budget.py. An open row costs more than a done one by design, and it repays
# the raise when it closes and is re-titled by its slug.
# 25,300 -> 25,700 on 2026-09-02 (tickets 205-212): eight open BACKLOG rows, and the whole 400 is
# those rows — no other tier-1 file changed. The R7.6 argument is in tests/test_doc_size_budget.py.
# Measured at 25,658, re-confirmed unchanged on 48ee6b0 after PR #250 (204) merged — that ticket's
# own row had landed inside the 54 tokens free at a502e8f, so the merge moved no tier-1 file and the
# 400 here is this session's eight rows and nothing else.
# 25,700 -> 25,800 on 2026-09-02, second edit the same day: task 203's open row lands on top of the
# eight above and measures 25,711. Two sessions raised this ceiling within the hour and this is the
# later one, re-measured against the merged tree rather than either branch's own figure. R7.6 was
# applied first and found nothing: no id is listed in two tables, and the 2026-08-30 pass already
# slug-titled every `done` row, so there is no prose title left to reclaim. The 100 buys one row.
# 25,800 -> 25,900 on 2026-09-02 (205 landing): measured 25,845. The whole 100 is BACKLOG's, and
# the argument is in tests/test_doc_size_budget.py — one two-line follow-up pointing at the task
# doc, plus 205's row flipping to `done`. R7.6 ran first on both files and came back empty: the
# other three facts 205 earned went to LESSONS.md (tier 2) and the task file, which is what kept
# this to one raise instead of four.
# 25,900 -> 19,400 on 2026-09-05 (task 218): measured 18,990 once BACKLOG shed its 208 `done` rows
# (8,797 -> 1,826). The whole 6,971 is given back rather than held: it was never content, it was the
# same ticket named a third time beside its task file and its ledger row. 410 of headroom, which the
# doc-size test's 25 % slack rule keeps honest per file.
# 19,400 -> 19,800 on 2026-09-06 (tickets 226-230): measured 19,660. The whole 400 is BACKLOG's
# five open rows — no other tier-1 file changed — and the per-file argument is in
# tests/test_doc_size_budget.py. Five findings from two field builds over private Python repos,
# filed separately rather than bundled (205-212's precedent), which is what costs the 400. R7.6
# ran first and came back empty: no Follow-ups line is superseded — the closest, 042's PSR-4
# autoload resolution, is the same class of problem as 230 in a different adapter and 230 scopes
# other adapters out — and every `done` row left at 218, so there is no prose title to reclaim.
# 19,800 -> 19,850 on 2026-09-06 (tickets 231-233 + ADAPTER_PLAYBOOK.md): measured 19,817. The
# playbook itself is tier 2 and costs this budget nothing; the 50 is a reversal. An earlier revision
# of that change pruned AGENTS.md's `Comments <= 3 lines` non-negotiable, arguing R7.5 owns it — but
# that section's header says every bullet in it summarises ENGINEERING_RULES by design, so the
# argument would have deleted the whole section. Restored with its `(R7.5)` destination. R7.6 ran
# first and paid most of it: BACKLOG's two follow-ups whose tickets exist (043 -> 220; 018's
# construct gaps -> 007/025, both done), its adapter/tier mapping and AGENTS.md's copy of the R1.2
# registry provenance now live in one place each; the stale 19,400 prose copies of this very number
# went too (R6.7). Per-file arguments are in tests/test_doc_size_budget.py.
# 19,850 -> 19,900 on 2026-10-17 (tickets 396-398): measured 19,882. Three todo rows from one anchor
# finding, filed separately because each ships alone. R7.6 ran first: 372's keyword follow-up is
# the same adapter capture as 398, so 398 scopes it and its Follow-ups line left (39 tokens back).
# 19,900 -> 20,300 on 2026-10-30 (423): rule book §9 (six rules), CONVENTION §8.1's row and
# AGENTS.md's pointer. The 65 criteria stay tier 2; tier 1 pays only the rules and the way to
# them. Per-file split: test_doc_size_budget.
# 20,300 -> 21,000 on 2026-10-30 (promotion of eight recurring classes): rule book +394, brief
# +305, measured 20,936. Per-file arguments: test_doc_size_budget.
# 21,000 -> 21,600 on 2026-10-31 (promotion of seven classes, 427-428 stack): rule book +233,
# brief +260, measured 21,295; BACKLOG's five closed Trust rows paid part.
# 21,600 -> 21,800 on 2026-11-29 (465 breakdown): BACKLOG's fifteen wiki-kit rows, measured
# 21,752. Per-file argument: test_doc_size_budget.
# 21,800 -> 21,900 on 2026-12-21 (500-505): BACKLOG's six Round 5 rows, measured 21,862.
# Per-file argument: test_doc_size_budget.
# 21,900 -> 21,950 on 2026-12-21 (503): BACKLOG's rows 506 and 507, measured 21,915.
# Per-file argument: test_doc_size_budget.
TIER1_BUDGET = 21_950


def _tokens(paths: list[Path]) -> int:
    return sum(estimate_tokens(path.read_text(encoding="utf-8")) for path in paths)


def test_tier_one_stays_under_its_total_budget() -> None:
    spent = _tokens(chain())
    assert spent <= TIER1_BUDGET, (
        f"tier 1 is {spent:,} tokens against a budget of {TIER1_BUDGET:,}. Every session pays it. "
        "Move what is reference to AGENTS.md's *consult when you need it* list, prune (R7.6), or "
        "raise the budget here and argue for it in the PR."
    )


def test_the_two_tiers_are_a_partition() -> None:
    """A file on both lists would be counted as demoted while still being read every session."""
    binding, consult = chain(), consult_only()
    assert consult, "AGENTS.md names no consult-only document — the tier split is not stated"
    overlap = {p.resolve() for p in binding} & {p.resolve() for p in consult}
    assert not overlap, f"listed as both binding and consult-only: {sorted(overlap)}"


def test_returning_a_consult_only_doc_to_the_binding_list_breaches() -> None:
    """The split has teeth: the budget cannot be met with the demoted files back in tier 1.

    Without this the first test passes on a tier 1 that was never actually reduced — someone could
    move a 200-token file off the list and call the boundary drawn. Recorded red run (R6.5): with
    `docs/PLAN.md` put back on AGENTS.md's binding list, the test above reads tier 1 at **45,249**
    tokens and fails. Not every consult-only file is individually large enough to breach — the
    smallest is 2,291 tokens — so the claim asserted here is about the largest.
    """
    spent = _tokens(chain())
    largest = max(consult_only(), key=lambda p: estimate_tokens(p.read_text(encoding="utf-8")))
    breach = spent + estimate_tokens(largest.read_text(encoding="utf-8"))
    assert breach > TIER1_BUDGET, (
        f"returning {largest.relative_to(REPO).as_posix()} to the binding list costs {breach:,} "
        f"tokens, still under {TIER1_BUDGET:,} — this ticket's boundary is not what bought the "
        "budget, and the consult-only list is decoration."
    )
