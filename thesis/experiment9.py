import csv
import random
import math

from pathlib import Path
from dataclasses import dataclass, replace

from reputation import (
    Evidence,
    reputation_with_progressive_frequency,
)

from experiment8 import (
    generate_trial,
    is_violation,
    AGENTS,
    ROUNDS,
)


# ==========================================
# EXPERIMENT CONFIGURATION
# ==========================================

E = Evidence

TRIALS = 100
REVIEW_BUDGET = 20

SCENARIOS = ["Mixed", "Equal"]

OUTPUT_FILE = Path(__file__).with_name(
    "experiment9.csv"
)


# ==========================================
# MATHEMATICAL PARAMETERS
# ==========================================

@dataclass(frozen=True)
class Parameters:

    decay: float = 0.80

    repeat_factor: float = 0.90

    frequency_strength: float = 0.30

    window: int = 10


DEFAULT = Parameters()


PARAMETER_VALUES = {

    "decay": [
        0.50, 0.65, 0.80, 0.90, 0.95
    ],

    "repeat_factor": [
        0.70, 0.80, 0.90, 0.95, 1.00
    ],

    "frequency_strength": [
        0.00, 0.15, 0.30, 0.45, 0.60
    ],

    "window": [
        5, 10, 15, 20
    ],
}


# ==========================================
# BEHAVIOURAL SCORES
# ==========================================

BEHAVIOUR_SCORES = {

    E.COMPLIANT: 100.0,

    E.ACCESS: 60.0,

    E.INTERFERENCE: 40.0,

    E.BOTH: 0.0,

}


# ==========================================
# PARAMETERISED REPUTATION MODEL
# ==========================================

class ReputationState:

    def __init__(self, params):

        self.params = params

        self.weighted_sum = 0.0
        self.weight_total = 0.0

        self.penalty_level = 0

        self.previous_violation = False

        self.recent = []


    def update(self, label):

        p = self.params

        # Apply time decay

        self.weighted_sum *= p.decay
        self.weight_total *= p.decay

        # Missing evidence provides no credit

        if label == E.UNKNOWN:
            return

        self.weighted_sum += (
            BEHAVIOUR_SCORES[label]
        )

        self.weight_total += 1.0

        violation = is_violation(label)

        # Repeat penalty and gradual recovery

        if violation:

            if self.previous_violation:
                self.penalty_level += 1

            self.previous_violation = True

        else:

            self.penalty_level = max(
                0,
                self.penalty_level - 1
            )

            self.previous_violation = False

        # Maintain frequency window

        self.recent.append(int(violation))

        if len(self.recent) > p.window:
            self.recent.pop(0)


    def score(self):

        if self.weight_total == 0:
            return None

        p = self.params

        # Time-decayed reputation

        baseline = (
            self.weighted_sum
            / self.weight_total
        )

        # Repeat penalty

        repeat_multiplier = (
            p.repeat_factor
            ** self.penalty_level
        )

        # Progressive frequency penalty

        frequency_multiplier = (
            1.0
            - p.frequency_strength
            * sum(self.recent)
            / p.window
        )

        # Final reputation

        final_score = (
            baseline
            * repeat_multiplier
            * frequency_multiplier
        )

        return final_score


# ==========================================
# VALIDATE AGAINST ORIGINAL MODEL
# ==========================================

def validate_model():

    rng = random.Random(987654)

    labels = [
        E.COMPLIANT,
        E.ACCESS,
        E.INTERFERENCE,
        E.BOTH,
    ]

    for _ in range(30):

        state = ReputationState(DEFAULT)

        history = []

        for _ in range(50):

            label = rng.choice(labels)

            history.append(label)

            state.update(label)

            original = (
                reputation_with_progressive_frequency(
                    history
                ).score
            )

            experimental = state.score()

            if not math.isclose(
                original,
                experimental,
                rel_tol=1e-9,
                abs_tol=1e-9,
            ):

                raise ValueError(

                    "Model validation failed.\n"

                    f"History: {history}\n"

                    f"Original score: {original}\n"

                    f"Experimental score: "
                    f"{experimental}"

                )

    print(
        "Model validation passed."
    )


# ==========================================
# GENERATE UNIQUE CONFIGURATIONS
# ==========================================

def generate_configurations():

    configurations = {

        DEFAULT: "Default"

    }

    for parameter, values in (
        PARAMETER_VALUES.items()
    ):

        for value in values:

            params = replace(

                DEFAULT,

                **{parameter: value}

            )

            if params not in configurations:

                configurations[params] = (
                    parameter
                )

    return configurations


# ==========================================
# RUN ONE CONFIGURATION
# ==========================================

def run_configuration(
    params,
    actual_data,
    tie_orders,
):

    states = [

        ReputationState(params)

        for _ in range(AGENTS)

    ]

    review_count = int(

        AGENTS
        * REVIEW_BUDGET
        / 100

    )

    total_violations = 0

    covered = 0

    for round_number in range(ROUNDS):

        order = tie_orders[round_number]

        scores = []

        # Calculate reputation before
        # observing current behaviour

        for state in states:

            score = state.score()

            if score is None:
                score = 50.0

            scores.append(score)

        # Lower reputation receives
        # higher review priority

        ranked = sorted(

            order,

            key=lambda agent: round(
                scores[agent], 10
            )

        )

        selected = set(
            ranked[:review_count]
        )

        # Reveal current behaviour

        actual_round = actual_data[
            round_number
        ]

        for agent, label in enumerate(
            actual_round
        ):

            if is_violation(label):

                total_violations += 1

                if agent in selected:

                    covered += 1

            # Update reputation for
            # the following round

            states[agent].update(label)

    reviews = review_count * ROUNDS

    precision = covered / reviews

    coverage = (

        covered / total_violations

        if total_violations

        else 0.0

    )

    return {

        "reviews": reviews,

        "violations": total_violations,

        "covered": covered,

        "precision": precision,

        "coverage": coverage,

        "unnecessary_reviews": (
            reviews - covered
        ),

        "missed_violations": (
            total_violations - covered
        ),

    }


# ==========================================
# COMPLETE EXPERIMENT
# ==========================================

def main():

    validate_model()

    configurations = (
        generate_configurations()
    )

    print(

        "Unique configurations:",

        len(configurations)

    )

    assert len(configurations) == 16

    records = []

    for scenario_index, scenario in enumerate(
        SCENARIOS
    ):

        print("\n" + "=" * 50)

        print(f"Scenario: {scenario}")

        print("=" * 50)

        for trial in range(TRIALS):

            # New independent simulation seeds

            seed = (

                30000

                + scenario_index * TRIALS

                + trial

            )

            actual_data, _ = generate_trial(

                scenario,

                seed,

            )

            # Shared tie-breaking across
            # all parameter configurations

            tie_orders = []

            for round_number in range(ROUNDS):

                order = list(range(AGENTS))

                rng = random.Random(

                    seed * ROUNDS

                    + round_number

                )

                rng.shuffle(order)

                tie_orders.append(order)

            for config_id, item in enumerate(
                configurations.items()
            ):

                params, parameter = item

                result = run_configuration(

                    params,

                    actual_data,

                    tie_orders,

                )

                records.append({

                    "scenario": scenario,

                    "trial": trial,

                    "seed": seed,

                    "config_id": config_id,

                    "parameter": parameter,

                    "decay": params.decay,

                    "repeat_factor": (
                        params.repeat_factor
                    ),

                    "frequency_strength": (
                        params.frequency_strength
                    ),

                    "window": params.window,

                    "budget": REVIEW_BUDGET,

                    **result,

                })

            if (trial + 1) % 10 == 0:

                print(

                    f"Completed {trial + 1}"

                    f"/{TRIALS} trials"

                )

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

    print("\nExperiment 9 completed.")

    print("Total records:", len(records))

    print("Results saved to:", OUTPUT_FILE)


if __name__ == "__main__":

    main()