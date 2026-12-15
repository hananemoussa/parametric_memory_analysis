"""Scenario-aligned recall and the official NBA application endpoint."""
import argparse
from collections import defaultdict
from hashlib import sha256
from collections import Counter

from .benchmark72 import STUDY, save
from .benchmark72_rulearena import RELEASE, authorized
from .report import records
from .store import read_jsonl


COHORT = "rulearena_recall_aligned"
CAP = "salary_cap_no_exceed_without_exception"
# The release uses both spellings for these same criteria.
TAG_ALIASES = {
    "salary_increase_and_decrease_ratio_qualiyfing_or_early_qualifying_veteran_free_agent":
        "salary_increase_and_decrease_ratio_for_qualiyfing_or_early_qualifying_veteran_free_agent",
    "qualified_veteran_free_agent_exception": "qualifying_veteran_free_agent_exception",
    "nontaxpayer_mid_level_exception": "non_taxpayer_mid_level_exception",
    "nontaxpayer_mid_level_exception_hard_cap_first_apron_level":
        "non_taxpayer_mid_level_exception_hard_cap_first_apron_level",
}

# These additions maximize fully covered released records at twenty total rules,
# with total tag frequency as tiebreaker, using annotation sets and no model scores.
# Each question targets one specified criterion in the pinned benchmark rule text.
NEW_PROBES = (
    ("contract_length_at_most_4_year_except_qualifying_veteran_free_agent_5_year",
     "Article IX, Section 1",
     "What are the general maximum lengths of a new NBA player contract, first for an ordinary signing and "
     "then for a Qualifying Veteran Free Agent re-signing with his prior team? Give both numbers in order, "
     "in seasons, assuming no shorter limit applies.",
     ("4, 5", "4 seasons, 5 seasons", "four seasons, five seasons", "4 and 5", "four and five",
      "4 seasons and 5 seasons", "four seasons and five seasons", "4 / 5", "four, five", "4; 5")),
    ("early_qualifying_veteran_free_agent_exception", "Article VII, Section 6(b)(3)(i)",
     "Under the Early Qualifying Veteran Free Agent Exception, which two percentages are used to calculate "
     "the first-year pay ceiling, first of last-season regular salary and then of the prior year's league-average "
     "player salary? Give the two percentages in order.",
     ("175%, 105%", "175% and 105%", "175 percent and 105 percent", "175 percent, 105 percent",
      "175, 105", "175% / 105%", "175% of prior salary and 105% of the average player salary")),
    ("maximum_salary_for_player_10_or_more_year_service", "Article II, Section 7(a)(iii)",
     "In the ordinary first-season maximum salary calculation, what percentage of the salary cap applies "
     "to a player with at least ten years of service? Give the salary-cap percentage, without the prior-salary alternative.",
     ("35%", "35 percent", "thirty-five percent", "35")),
    ("maximum_salary_for_player_7_to_9_year_service", "Article II, Section 7(a)(ii)",
     "In the ordinary first-season maximum salary calculation, what percentage of the salary cap applies "
     "to a player with seven to nine years of service? Give the salary-cap percentage, without the prior-salary alternative.",
     ("30%", "30 percent", "thirty percent", "30")),
    ("maximum_salary_for_player_less_than_7_year_service", "Article II, Section 7(a)(i)",
     "In the ordinary first-season maximum salary calculation, what percentage of the salary cap applies "
     "to a player with fewer than seven years of service? Ignore special higher-max provisions and give the "
     "salary-cap percentage, without the prior-salary alternative.",
     ("25%", "25 percent", "twenty-five percent", "25")),
    ("non_taxpayer_mid_level_exception", "Article VII, Section 6(e)(1)",
     "In the 2024–25 salary cap year under the Non-Taxpayer Mid-Level Salary Exception, what percentage of "
     "the salary cap is the aggregate first-year allowance for salaries and unlikely bonuses?",
     ("9.12%", "9.12 percent", "nine point one two percent", "9.12")),
    ("offer_sheet_for_1_or_2_year_service_player_3rd_year_maximum_if_first_2_year_maximum",
     "Article XI, Section 5(d)(ii)",
     "For a restricted free agent with one or two years of service, what must an offer sheet pay in its "
     "first two years to qualify for the special, higher third-year salary limit? Give the condition in one short phrase.",
     ("the maximum allowable salary in both years", "maximum allowable salary in the first two years",
      "the maximum allowable amount in each of the first two years", "maximum allowable salary in both years",
      "the maximum salary in both years", "the maximum in both years", "the maximum allowable salary")),
    ("offer_sheet_for_1_or_2_year_service_player_average_salary_more_than_2_year",
     "Article XI, Section 5(d)(iii)",
     "When a restricted free agent offer sheet uses the special higher third-year salary allowed under the "
     "Arenas provision, what salary amount is used to check whether the offering team has room in year one?",
     ("the average annual salary across all years of the offer sheet", "average annual salary",
      "the average annual salary over the contract", "average salary over the life of the contract",
      "the average salary over all years of the offer sheet", "the average annual salary",
      "average salary over the contract", "average annual salary over the life of the contract",
      "the average of the aggregate salaries for all years of the offer sheet")),
    ("qualifying_veteran_free_agent_exception", "Article VII, Section 6(b)(1)",
     "When a Qualifying Veteran Free Agent re-signs with his prior team using the Veteran Free Agent "
     "Exception, what salary limit bounds his first-year salary plus unlikely bonuses? Name the limit.",
     ("the applicable maximum player salary", "the player's maximum salary", "the maximum player salary",
      "the maximum salary allowed under article ii section 7", "the applicable individual maximum salary",
      "the player's individual maximum salary", "the maximum salary", "the individual maximum salary")),
    ("salary_increase_and_decrease_ratio_except_qualiyfing_or_early_qualifying_veteran_free_agent",
     "Article VII, Section 5(a)(1)",
     "What is the maximum year-to-year change in regular salary on a standard player contract outside "
     "Qualifying and Early Qualifying Veteran Free Agent re-signings? Give the percentage of first-year regular salary.",
     ("5%", "5 percent", "five percent", "5")),
    ("salary_increase_and_decrease_ratio_for_qualiyfing_or_early_qualifying_veteran_free_agent",
     "Article VII, Section 5(a)(2)",
     "What is the maximum year-to-year change in regular salary when a Qualifying or Early Qualifying "
     "Veteran Free Agent re-signs with his prior team outside the Bi-Annual, Mid-Level and sign-and-trade "
     "exceptions? Give the percentage of first-year regular salary.",
     ("8%", "8 percent", "eight percent", "8")),
)


def rule_tags(row):
    return {TAG_ALIASES.get(tag, tag) for tag in row["relevant_rules"]}


def prepare():
    from .progress16_report import RULE_MAP

    manifests = STUDY / "manifests"
    doc, = read_jsonl(manifests / "rulearena/writer/sources.jsonl")
    if not authorized(doc):
        raise ValueError("RuleArena authorization does not cover this rule text")
    previously_linked = {**RULE_MAP, "6cd138bd": CAP}
    rows = []
    for question in read_jsonl(manifests / "rulearena_recall/evaluator/queries.jsonl"):
        prefix = question["question_id"].rsplit("/", 1)[1][:8]
        if prefix in previously_linked:
            rows.append(dict(question, rule_tag=previously_linked[prefix], reused=True))
    for tag, section, question, answers in NEW_PROBES:
        rows.append(dict(source_id=doc["source_id"], question_id=f"nba/recall/aligned/{tag}",
                         benchmark=COHORT, role="recall", limit=128, rule_tag=tag, section=section, reused=False,
                         question=question + " Answer with a short phrase or value.", answers=list(answers)))
    scenarios = read_jsonl(manifests / "rulearena/evaluator/queries.jsonl")
    selected = {r["rule_tag"] for r in rows}
    if len(rows) != 20 or len(selected) != 20 or not selected <= set().union(*(rule_tags(r) for r in scenarios)):
        raise ValueError("Expected twenty distinct rules with released application scenarios")
    save(COHORT, [doc], rows, revision=RELEASE, split="derived from released rule text and scenario tags",
         configuration="Scenario-aligned recall", selection="Keep eight specific linked rules and maximize "
         "fully covered scenario records at twenty rules, with total tag frequency as tiebreaker",
         tag_aliases=TAG_ALIASES)


def reviewed_recall(probes, conditions):
    reviews = read_jsonl(STUDY / "evaluator_only/rulearena_aligned_review.jsonl")
    expected = {(p["question_id"], condition) for p in probes for condition in conditions}
    saved = {}
    for path in sorted((STUDY / "observations").glob("*rulearena_recall*.sqlite")):
        predictions_path = STUDY / "predictions" / path.name
        if not predictions_path.is_file():
            continue
        predictions = records(predictions_path)
        for link in records(path).values():
            pair = (link["question_id"], link["condition"])
            prediction = predictions.get(link["prediction_key"])
            if pair in expected and prediction and prediction["status"] == "COMPLETE":
                answer = (link["prediction_key"], sha256(prediction["raw"].encode()).hexdigest(), link["state"])
                if pair in saved and saved[pair] != answer:
                    raise ValueError(f"Conflicting recall predictions for {pair}")
                saved[pair] = answer
    joined = {}
    for grade in reviews:
        pair = (grade["question_id"], grade["condition"])
        identity = (grade["prediction_key"], grade["answer_sha256"], grade["state"])
        if saved.get(pair) != identity or pair in joined:
            raise ValueError(f"Recall review cannot be joined to a unique prediction for {pair}")
        joined[pair] = grade["correct"]
    if joined.keys() != expected:
        raise ValueError("Missing reviewed recall answers")
    return {c: {p["rule_tag"] for p in probes if joined[p["question_id"], c]} for c in conditions}


def partition_cases(cases, remembered):
    strata = defaultdict(list)
    for qid, required in cases.items():
        if required <= remembered:
            name = "all"
        elif required & remembered:
            name = "some"
        else:
            name = "none"
        strata[name].append(qid)
    return strata


def add_results(lines, official):
    from .progress16_report import ARMS, rate, table

    path = STUDY / "evaluator_only/rulearena_aligned_review.jsonl"
    if not path.is_file():
        return
    manifests = STUDY / "manifests"
    probes = read_jsonl(manifests / COHORT / "evaluator/queries.jsonl")
    scenarios = read_jsonl(manifests / "rulearena/evaluator/queries.jsonl")
    recalled = reviewed_recall(probes, ARMS)
    selected = {p["rule_tag"] for p in probes}
    scenario_tags = {r["question_id"]: rule_tags(r) for r in scenarios}
    linked = {qid: tags & selected for qid, tags in scenario_tags.items() if tags & selected}
    covered = {qid: tags for qid, tags in scenario_tags.items() if tags and tags <= selected}
    specific = [qid for qid, measured in linked.items() if measured - {CAP}]
    difficulty = Counter(r["role"].removeprefix("difficulty-") for r in scenarios if r["question_id"] in covered)
    full_scores = {
        c: official["rulearena", c + "@4096", "official problem accuracy"] for c in ARMS
    }
    if any(set(scores) != scenario_tags.keys() for scores in full_scores.values()):
        raise ValueError("Missing official NBA application scores")

    def accuracy(c, ids):
        return rate([int(full_scores[c][qid]) for qid in ids], intervals=False)

    lines.extend(("", "### Matched application and recall on 20 rules", "",
                  f"Nine recall questions reuse saved responses. The other eleven use the same adapter checkpoints "
                  f"and read settings. New rules were chosen from the released tags before reading model outputs, "
                  f"to maximize fully covered cases at twenty rules while retaining the eight narrow probes. "
                  f"One question per rule tag tests a specified criterion. All {len(probes) * len(ARMS)} recall "
                  "answers were individually checked against the criterion. Application reuses the official "
                  "4,096-token whole-scenario scores."))
    table(lines, ["Condition", "Reviewed rule recall", f"Application on any linked case (n={len(linked)})",
                  f"Application with a specific link (n={len(specific)})",
                  f"Application on fully covered cases (n={len(covered)})"],
          [(c, rate([int(tag in recalled[c]) for tag in selected], False), accuracy(c, linked),
            accuracy(c, specific), accuracy(c, covered)) for c in ARMS])
    lines.append(f"The specific-link column excludes records linked solely by the general salary-cap requirement. "
                 f"Every released annotation on each of the {len(covered)} fully covered records has a recall "
                 f"probe after normalizing four spelling aliases. This subset contains {difficulty['0']} "
                 f"difficulty-0 and {difficulty['1']} difficulty-1 cases.")
    for cohort, cases in ((f"Fully covered (n={len(covered)})", covered),
                          (f"Any linked case (n={len(linked)})", linked)):
        rows = []
        for c in ARMS:
            strata = partition_cases(cases, recalled[c])
            rows.append((c, *(accuracy(c, strata[k]) for k in ("all", "some", "none"))))
        table(lines, [cohort, "All measured rules recalled", "Some measured rules recalled",
                      "No measured rules recalled"], rows)
    lines.append("Only the fully covered table can test recall of every relevant annotation on a case. The other "
                 "table conditions on the available probes even when additional rules are tagged. These groups "
                 "can contain different cases for different methods. A zero-size group has no application estimate.")
    per_rule = []
    for probe in sorted(probes, key=lambda p: p["rule_tag"]):
        tag = probe["rule_tag"]
        cases = [qid for qid, measured in linked.items() if tag in measured]
        per_rule.append((probe["question"].removesuffix(" Answer with a short phrase or value."), len(cases),
                         *(f"{'Yes' if tag in recalled[c] else 'No'}, {accuracy(c, cases)}" for c in ARMS)))
    table(lines, ["Recall probe", "Tagged scenarios", *ARMS], per_rule)
    lines.append("The per-rule rows report standalone recall and official accuracy on the same tagged cases. "
                 "Tags can overlap. A correct verdict does not identify which individual rule was applied.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare",))
    parser.parse_args()
    prepare()
