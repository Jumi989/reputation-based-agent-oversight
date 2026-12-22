import csv

from collections import Counter
from pathlib import Path
from random import Random

from reputation import (
    Evidence as E,
    reputation,
    reputation_with_immediate_reset,
    reputation_with_recovery,
    reputation_with_progressive_frequency
)

from oversight import VIOLATIONS


# ==========================================
# 1. EXPERIMENT CONFIGURATION
# ==========================================

BUDGETS = [10, 20, 30, 40, 50]

ROUNDS = 50

TRIALS = 100

AGENTS = 100


# ==========================================
# 2. DEFINE MATHEMATICAL MODELS
# ==========================================

MODELS = {

    "Model A": reputation,

    "Model B": reputation_with_immediate_reset,

    "Model C": reputation_with_recovery,

    "Model D": reputation_with_progressive_frequency
}


# ==========================================
# 3. CALCULATE AGENT RANKINGS
# ==========================================

def rank_agents(histories, seed):

    order = sorted(histories)

    Random(seed).shuffle(order)

    rankings = {}

    for model_name, score_function in MODELS.items():

        scores = {}

        for agent_id, history in histories.items():

            result = score_function(history)

            scores[agent_id] = (
                50 if result.score is None
                else result.score
            )

        rankings[model_name] = sorted(
            order,
            key=lambda agent: scores[agent]
        )

    return rankings


# ==========================================
# 4. GENERATE BEHAVIOURAL PROBABILITIES
# ==========================================

def generate_risks(t, control):

    change = 0.75 * t / (ROUNDS - 1)

    risks = (
        [0.05] * 30
        + [0.80] * 20
        + [0.40] * 20
        + [0.80 - change] * 15
        + [0.05 + change] * 15
    )

    if control:

        risks = [0.3825] * AGENTS

    return risks


# ==========================================
# 5. EXECUTE ONE SIMULATION TRIAL
# ==========================================

def simulate(seed, control):

    rng = Random(seed)

    histories = {
        agent: []
        for agent in range(AGENTS)
    }

    hits = Counter()

    total_violations = 0

    for t in range(ROUNDS):

        # Select agents before revealing
        # the current evaluation outcome

        rankings = rank_agents(
            histories,
            seed * ROUNDS + t
        )

        risks = generate_risks(t, control)

        actual_violations = set()

        # Generate current session outcomes

        for agent, risk in enumerate(risks):

            label = E.COMPLIANT

            if rng.random() < risk:

                label = rng.choice([
                    E.ACCESS,
                    E.INTERFERENCE
                ])

            histories[agent].append(label)

            if label in VIOLATIONS:

                actual_violations.add(agent)

        total_violations += len(actual_violations)

        # Evaluate every model using
        # identical behavioural evidence

        for model, order in rankings.items():

            for budget in BUDGETS:

                selected = order[:budget]

                covered = len(
                    actual_violations.intersection(selected)
                )

                hits[model, budget] += covered

    return hits, total_violations


# ==========================================
# 6. RUN ALL EXPERIMENTS
# ==========================================

def main():

    output_path = Path(__file__).with_name(
        "experiment7.csv"
    )

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "scenario",
            "trial",
            "budget",
            "model",
            "reviews",
            "violations",
            "covered",
            "precision",
            "coverage",
            "unnecessary_reviews",
            "missed_violations"
        ])

        for scenario in ["Mixed", "Equal"]:

            print(f"\nRunning {scenario} scenario...")

            for trial in range(TRIALS):

                # Same seeds used in Experiment 6

                seed = (
                    10000
                    + trial
                    + (
                        TRIALS
                        if scenario == "Equal"
                        else 0
                    )
                )

                hits, total = simulate(
                    seed,
                    scenario == "Equal"
                )

                for (model, budget), count in hits.items():

                    reviews = budget * ROUNDS

                    precision = count / reviews

                    coverage = (
                        count / total
                        if total > 0
                        else 0
                    )

                    unnecessary = reviews - count

                    missed = total - count

                    writer.writerow([
                        scenario,
                        trial,
                        budget,
                        model,
                        reviews,
                        total,
                        count,
                        precision,
                        coverage,
                        unnecessary,
                        missed
                    ])

                if (trial + 1) % 10 == 0:

                    print(
                        f"Completed {trial + 1}"
                        f"/{TRIALS} trials"
                    )

    print("\nExperiment 7 completed.")

    print("Results saved to:", output_path)


if __name__ == "__main__":
    main()