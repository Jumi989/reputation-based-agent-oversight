import csv
import random

from pathlib import Path

from experiment8 import (
    AGENTS,
    ROUNDS,
    POLICIES,
    REVIEW_BUDGET,
    generate_trial,
    is_violation,
    evaluate_monitoring,
)


# ==========================================
# EXPERIMENT CONFIGURATION
# ==========================================

TRIALS = 100

SCENARIOS = [
    "Mixed",
    "Equal",
]

CONDITIONS = {

    "Complete": (1.00, 1.00),

    "Mild": (0.95, 0.75),

    "Moderate": (0.95, 0.50),

    "Severe": (0.95, 0.25),

    "Extreme": (0.95, 0.10),

}

OUTPUT_FILE = Path(__file__).with_name(
    "experiment10.csv"
)


# ==========================================
# SELECTIVE MONITORING
# ==========================================

def selective_monitoring(
    actual_data,
    monitoring_draws,
    compliant_rate,
    violation_rate,
):

    mask = []

    for round_number in range(ROUNDS):

        round_mask = []

        for agent in range(AGENTS):

            actual = actual_data[
                round_number
            ][agent]

            draw = monitoring_draws[
                round_number
            ][agent]

            if is_violation(actual):

                probability = violation_rate

            else:

                probability = compliant_rate

            observed = draw < probability

            round_mask.append(observed)

        mask.append(round_mask)

    return mask


# ==========================================
# MATCHED RANDOM MONITORING
# ==========================================

def matched_random_monitoring(
    selective_mask,
    seed,
):

    random_mask = []

    for round_number in range(ROUNDS):

        # Match the exact number of observed
        # sessions in every evaluation round

        observed_count = sum(
            selective_mask[round_number]
        )

        order = list(range(AGENTS))

        rng = random.Random(
            seed * ROUNDS
            + round_number
            + 10_000_000
        )

        rng.shuffle(order)

        observed_agents = set(
            order[:observed_count]
        )

        round_mask = [

            agent in observed_agents

            for agent in range(AGENTS)

        ]

        assert sum(round_mask) == observed_count

        random_mask.append(round_mask)

    return random_mask


# ==========================================
# COUNT OBSERVED EVIDENCE
# ==========================================

def evidence_statistics(
    actual_data,
    mask,
):

    compliant_total = 0
    violation_total = 0

    compliant_observed = 0
    violation_observed = 0

    for round_number in range(ROUNDS):

        for agent in range(AGENTS):

            actual = actual_data[
                round_number
            ][agent]

            observed = mask[
                round_number
            ][agent]

            if is_violation(actual):

                violation_total += 1

                if observed:

                    violation_observed += 1

            else:

                compliant_total += 1

                if observed:

                    compliant_observed += 1

    total_observed = (

        compliant_observed
        + violation_observed

    )

    return {

        "compliant_total": compliant_total,

        "violation_total": violation_total,

        "compliant_observed": compliant_observed,

        "violation_observed": violation_observed,

        "compliant_recording_rate": (

            compliant_observed / compliant_total

            if compliant_total else 0.0

        ),

        "violation_recording_rate": (

            violation_observed / violation_total

            if violation_total else 0.0

        ),

        "overall_recording_rate": (

            total_observed / (AGENTS * ROUNDS)

        ),

    }


# ==========================================
# EVALUATE AN OBSERVATION MASK
# ==========================================

def evaluate_condition(
    actual_data,
    mask,
    seed,
):

    # Experiment 8 records evidence when
    # draw < completeness / 100.
    #
    # Using completeness=100:
    # 0.0 means observed
    # 1.0 means missing

    encoded_mask = [

        [

            0.0 if observed else 1.0

            for observed in round_mask

        ]

        for round_mask in mask

    ]

    results = evaluate_monitoring(

        actual_data,

        encoded_mask,

        completeness=100,

        seed=seed,

    )

    evidence = evidence_statistics(

        actual_data,

        mask,

    )

    for result in results:

        # Remove the artificial completeness
        # values used to encode the mask

        result.pop("monitoring", None)

        result.pop("missing_rate", None)

        result.update(evidence)

        assert (

            result["observed_violations"]

            == evidence["violation_observed"]

        )

        assert (

            result["missing_sessions"]

            == AGENTS * ROUNDS

            - evidence["compliant_observed"]

            - evidence["violation_observed"]

        )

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

            # New simulation seeds

            seed = (

                50000

                + scenario_index * TRIALS

                + trial

            )

            actual_data, monitoring_draws = (
                generate_trial(
                    scenario,
                    seed,
                )
            )

            for condition, rates in (
                CONDITIONS.items()
            ):

                compliant_rate, violation_rate = (
                    rates
                )

                selective_mask = (
                    selective_monitoring(

                        actual_data,

                        monitoring_draws,

                        compliant_rate,

                        violation_rate,

                    )
                )

                if condition == "Complete":

                    masks = {

                        "Complete": selective_mask

                    }

                else:

                    random_mask = (
                        matched_random_monitoring(

                            selective_mask,

                            seed,

                        )
                    )

                    masks = {

                        "Selective": selective_mask,

                        "Matched Random": random_mask,

                    }

                for loss_type, mask in masks.items():

                    results = evaluate_condition(

                        actual_data,

                        mask,

                        seed,

                    )

                    for result in results:

                        records.append({

                            "scenario": scenario,

                            "trial": trial,

                            "seed": seed,

                            "condition": condition,

                            "loss_type": loss_type,

                            "target_compliant_rate": (
                                compliant_rate
                                if loss_type != "Matched Random"
                                else ""
                            ),

                            "target_violation_rate": (
                                violation_rate
                                if loss_type != "Matched Random"
                                else ""
                            ),

                            **result,

                        })

            if (trial + 1) % 10 == 0:

                print(

                    f"Completed {trial + 1}"

                    f"/{TRIALS} trials"

                )

    expected_records = (

        len(SCENARIOS)

        * TRIALS

        * 9

        * len(POLICIES)

    )

    assert len(records) == expected_records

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

    print("\nExperiment 10 completed.")

    print("Total records:", len(records))

    print("Results saved to:", OUTPUT_FILE)


if __name__ == "__main__":

    main()