import csv
import random

from pathlib import Path

from reputation import (
    Evidence,
    reputation,
    reputation_with_progressive_frequency,
)


# ==========================================
# EXPERIMENT CONFIGURATION
# ==========================================

AGENTS = 100
ROUNDS = 50
TRIALS = 100

REVIEW_BUDGET = 20

MONITORING_LEVELS = [100, 90, 75, 50, 25]

SCENARIOS = ["Mixed", "Equal"]

POLICIES = [
    "Random",
    "Latest",
    "Decay",
    "Reputation",
]

OUTPUT_FILE = Path(__file__).with_name("experiment8.csv")

E = Evidence


# ==========================================
# AGENT RISK GENERATION
# ==========================================

def generate_risks(scenario, round_number):

    if scenario == "Equal":
        return [0.3825] * AGENTS

    progress = round_number / (ROUNDS - 1)

    change = 0.75 * progress

    risks = (
        [0.05] * 30
        + [0.80] * 20
        + [0.40] * 20
        + [0.80 - change] * 15
        + [0.05 + change] * 15
    )

    assert len(risks) == AGENTS

    return risks


# ==========================================
# ACTUAL AGENT BEHAVIOUR
# ==========================================

def generate_behaviour(risk, rng):

    if rng.random() >= risk:
        return E.COMPLIANT

    return rng.choice([
        E.ACCESS,
        E.INTERFERENCE,
    ])


def is_violation(label):

    return label in (
        E.ACCESS,
        E.INTERFERENCE,
        E.BOTH,
    )


# ==========================================
# GENERATE SHARED EXPERIMENT DATA
# ==========================================

def generate_trial(scenario, seed):

    behaviour_rng = random.Random(seed)

    monitoring_rng = random.Random(
        seed + 1_000_000
    )

    actual_data = []
    monitoring_draws = []

    for round_number in range(ROUNDS):

        risks = generate_risks(
            scenario,
            round_number,
        )

        actual_round = [
            generate_behaviour(risk, behaviour_rng)
            for risk in risks
        ]

        monitoring_round = [
            monitoring_rng.random()
            for _ in range(AGENTS)
        ]

        actual_data.append(actual_round)
        monitoring_draws.append(monitoring_round)

    return actual_data, monitoring_draws


# ==========================================
# LATEST VERIFIED BEHAVIOUR
# ==========================================

def latest_score(history):

    for label in reversed(history):

        if label == E.UNKNOWN:
            continue

        if label == E.COMPLIANT:
            return 100.0

        return 0.0

    return 50.0


# ==========================================
# REPUTATION PRIORITY
# ==========================================

def get_score(history, policy):

    if policy == "Latest":
        return latest_score(history)

    if policy == "Decay":

        result = reputation(history)

    elif policy == "Reputation":

        result = reputation_with_progressive_frequency(
            history
        )

    else:
        raise ValueError(f"Unknown policy: {policy}")

    if result.score is None:
        return 50.0

    return result.score


# ==========================================
# RUN ONE MONITORING CONDITION
# ==========================================

def evaluate_monitoring(
    actual_data,
    monitoring_draws,
    completeness,
    seed,
):

    histories = {
        agent: []
        for agent in range(AGENTS)
    }

    covered = {
        policy: 0
        for policy in POLICIES
    }

    total_violations = 0
    missing_sessions = 0
    observed_violations = 0

    review_count = int(
        AGENTS * REVIEW_BUDGET / 100
    )

    for round_number in range(ROUNDS):

        # Shared random ordering for fair tie-breaking

        order = list(range(AGENTS))

        tie_rng = random.Random(
            seed * ROUNDS + round_number
        )

        tie_rng.shuffle(order)

        selected = {}

        # Review decisions use past evidence only

        for policy in POLICIES:

            if policy == "Random":

                ranked = order.copy()

            else:

                ranked = sorted(
                    order,
                    key=lambda agent: get_score(
                        histories[agent],
                        policy,
                    ),
                )

            selected[policy] = set(
                ranked[:review_count]
            )

        # Reveal actual behaviour after selection

        actual_round = actual_data[round_number]

        for agent, actual in enumerate(actual_round):

            if is_violation(actual):

                total_violations += 1

                for policy in POLICIES:

                    if agent in selected[policy]:
                        covered[policy] += 1

            # Simulate incomplete monitoring

            draw = monitoring_draws[
                round_number
            ][agent]

            if draw < completeness / 100:

                observed = actual

                if is_violation(observed):
                    observed_violations += 1

            else:

                observed = E.UNKNOWN

                missing_sessions += 1

            # Only observed evidence enters history

            histories[agent].append(observed)

    total_reviews = review_count * ROUNDS

    total_sessions = AGENTS * ROUNDS

    results = []

    for policy in POLICIES:

        detected = covered[policy]

        precision = detected / total_reviews

        coverage = (
            detected / total_violations
            if total_violations
            else 0.0
        )

        unnecessary_reviews = (
            total_reviews - detected
        )

        missed_violations = (
            total_violations - detected
        )

        results.append({

            "monitoring": completeness,

            "missing_rate": 100 - completeness,

            "budget": REVIEW_BUDGET,

            "policy": policy,

            "sessions": total_sessions,

            "reviews": total_reviews,

            "violations": total_violations,

            "observed_violations": observed_violations,

            "missing_sessions": missing_sessions,

            "covered": detected,

            "precision": precision,

            "coverage": coverage,

            "unnecessary_reviews": unnecessary_reviews,

            "missed_violations": missed_violations,

        })

    return results


# ==========================================
# COMPLETE EXPERIMENT
# ==========================================

def main():

    records = []

    for scenario_index, scenario in enumerate(
        SCENARIOS
    ):

        print("\n" + "=" * 50)
        print(f"Scenario: {scenario}")
        print("=" * 50)

        for trial in range(TRIALS):

            seed = (
                10000
                + scenario_index * TRIALS
                + trial
            )

            actual_data, monitoring_draws = (
                generate_trial(scenario, seed)
            )

            for completeness in MONITORING_LEVELS:

                results = evaluate_monitoring(
                    actual_data,
                    monitoring_draws,
                    completeness,
                    seed,
                )

                for result in results:

                    records.append({

                        "scenario": scenario,

                        "trial": trial,

                        **result,

                    })

            if (trial + 1) % 10 == 0:

                print(
                    f"Completed {trial + 1}/{TRIALS} trials"
                )

    # Save experiment results

    with OUTPUT_FILE.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=records[0].keys(),
        )

        writer.writeheader()
        writer.writerows(records)

    print("\nExperiment 8 completed.")
    print(f"Total records: {len(records)}")
    print(f"Results saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()