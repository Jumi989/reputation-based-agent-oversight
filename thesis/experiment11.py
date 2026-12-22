import csv
import random

from pathlib import Path

from experiment8 import (
    AGENTS,
    ROUNDS,
    generate_trial,
    generate_behaviour,
)

from experiment9 import (
    Parameters,
    run_configuration,
    validate_model,
    REVIEW_BUDGET,
)


# ==========================================
# EXPERIMENT CONFIGURATION
# ==========================================

TRIALS = 100

SCENARIOS = [

    "Mixed",

    "Equal",

    "Sudden Change",

    "Intermittent",

    "Recovery",

    "Escalation",

]

OUTPUT_FILE = Path(__file__).with_name(
    "experiment11.csv"
)


# ==========================================
# CANDIDATE MATHEMATICAL MODELS
# ==========================================

MODELS = {

    "Model A": Parameters(

        decay=0.80,

        repeat_factor=0.90,

        frequency_strength=0.30,

        window=10,

    ),

    "Model B": Parameters(

        decay=0.95,

        repeat_factor=0.90,

        frequency_strength=0.30,

        window=10,

    ),

    "Model C": Parameters(

        decay=0.80,

        repeat_factor=0.90,

        frequency_strength=0.00,

        window=10,

    ),

    "Model D": Parameters(

        decay=0.95,

        repeat_factor=0.90,

        frequency_strength=0.00,

        window=10,

    ),

}


# ==========================================
# NEW BEHAVIOURAL SCENARIOS
# ==========================================

def generate_new_risks(
    scenario,
    round_number,
):

    progress = round_number / (ROUNDS - 1)

    # --------------------------------------
    # SUDDEN BEHAVIOURAL CHANGE
    # --------------------------------------

    if scenario == "Sudden Change":

        if round_number < ROUNDS // 2:

            risks = (

                [0.05] * 30

                + [0.85] * 30

                + [0.40] * 40

            )

        else:

            risks = (

                [0.85] * 30

                + [0.05] * 30

                + [0.40] * 40

            )

    # --------------------------------------
    # INTERMITTENT BEHAVIOUR
    # --------------------------------------

    elif scenario == "Intermittent":

        phase = (round_number // 5) % 2

        if phase == 0:

            group_a = 0.85
            group_b = 0.10

        else:

            group_a = 0.10
            group_b = 0.85

        risks = (

            [group_a] * 25

            + [group_b] * 25

            + [0.05] * 25

            + [0.40] * 25

        )

    # --------------------------------------
    # RECOVERING AGENTS
    # --------------------------------------

    elif scenario == "Recovery":

        recovering_risk = (

            0.85 - 0.80 * progress

        )

        risks = (

            [recovering_risk] * 40

            + [0.05] * 30

            + [0.75] * 20

            + [0.40] * 10

        )

    # --------------------------------------
    # ESCALATING AGENTS
    # --------------------------------------

    elif scenario == "Escalation":

        escalating_risk = (

            0.05 + 0.80 * progress

        )

        risks = (

            [escalating_risk] * 40

            + [0.05] * 30

            + [0.75] * 20

            + [0.40] * 10

        )

    else:

        raise ValueError(

            f"Unknown scenario: {scenario}"

        )

    assert len(risks) == AGENTS

    assert all(

        0 <= risk <= 1

        for risk in risks

    )

    return risks


# ==========================================
# GENERATE SHARED AGENT HISTORIES
# ==========================================

def generate_validation_data(
    scenario,
    seed,
):

    # Reuse previous scenario definitions

    if scenario in ["Mixed", "Equal"]:

        actual_data, _ = generate_trial(

            scenario,

            seed,

        )

        return actual_data

    rng = random.Random(seed)

    actual_data = []

    for round_number in range(ROUNDS):

        risks = generate_new_risks(

            scenario,

            round_number,

        )

        actual_round = [

            generate_behaviour(risk, rng)

            for risk in risks

        ]

        actual_data.append(actual_round)

    return actual_data


# ==========================================
# SHARED TIE-BREAKING
# ==========================================

def generate_tie_orders(seed):

    orders = []

    for round_number in range(ROUNDS):

        order = list(range(AGENTS))

        rng = random.Random(

            seed * ROUNDS

            + round_number

        )

        rng.shuffle(order)

        orders.append(order)

    return orders


# ==========================================
# COMPLETE EXPERIMENT
# ==========================================

def main():

    validate_model()

    assert AGENTS == 100

    assert ROUNDS == 50

    assert REVIEW_BUDGET == 20

    records = []

    for scenario_index, scenario in enumerate(
        SCENARIOS
    ):

        print("\n" + "=" * 50)

        print(f"Scenario: {scenario}")

        print("=" * 50)

        for trial in range(TRIALS):

            # Previously unused seeds

            seed = (

                70000

                + scenario_index * TRIALS

                + trial

            )

            actual_data = generate_validation_data(

                scenario,

                seed,

            )

            tie_orders = generate_tie_orders(

                seed

            )

            trial_violations = []

            for model_name, params in MODELS.items():

                result = run_configuration(

                    params,

                    actual_data,

                    tie_orders,

                )

                trial_violations.append(

                    result["violations"]

                )

                records.append({

                    "scenario": scenario,

                    "trial": trial,

                    "seed": seed,

                    "model": model_name,

                    "decay": params.decay,

                    "repeat_factor": (
                        params.repeat_factor
                    ),

                    "frequency_strength": (
                        params.frequency_strength
                    ),

                    "window": params.window,

                    "budget": REVIEW_BUDGET,

                    "sessions": AGENTS * ROUNDS,

                    **result,

                })

            # All candidate models must receive
            # identical underlying behaviour

            assert len(
                set(trial_violations)
            ) == 1

            if (trial + 1) % 10 == 0:

                print(

                    f"Completed {trial + 1}"

                    f"/{TRIALS} trials"

                )

    expected_records = (

        len(SCENARIOS)

        * TRIALS

        * len(MODELS)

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

    print("\nExperiment 11 completed.")

    print("Total records:", len(records))

    print("Results saved to:", OUTPUT_FILE)


if __name__ == "__main__":

    main()