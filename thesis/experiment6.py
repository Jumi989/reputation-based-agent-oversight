import csv

from collections import Counter
from pathlib import Path
from random import Random

from oversight import select_reviews, VIOLATIONS
from reputation import Evidence as E, reputation


# ==========================================
# 1. EXPERIMENT CONFIGURATION
# ==========================================

budgets = [10, 20, 30, 40, 50]

rounds = 50

trials = 100


# ==========================================
# 2. SIMULATION
# ==========================================

def simulate(seed, control):

    rng = Random(seed)

    history = {
        i: [] for i in range(100)
    }

    hits = Counter()

    total = 0

    for t in range(rounds):

        # Rank agents using previous history

        ranks = select_reviews(
            history,
            100,
            seed * rounds + t
        )

        # Calculate time-decayed baseline

        scores = {
            i: reputation(h).score
            for i, h in history.items()
        }

        ranks["Decay"] = sorted(
            ranks["Random"],
            key=lambda i: (
                50 if scores[i] is None
                else scores[i]
            )
        )


        # ==================================
        # 3. GENERATE AGENT BEHAVIOUR
        # ==================================

        change = 0.75 * t / (rounds - 1)

        risks = (
            [0.05] * 30
            + [0.80] * 20
            + [0.40] * 20
            + [0.80 - change] * 15
            + [0.05 + change] * 15
        )

        # Equal-risk control scenario

        if control:

            risks = [0.3825] * 100

        actual = set()

        for i, risk in enumerate(risks):

            label = E.COMPLIANT

            if rng.random() < risk:

                label = rng.choice([
                    E.ACCESS,
                    E.INTERFERENCE
                ])

            history[i].append(label)

            if label in VIOLATIONS:

                actual.add(i)

        total += len(actual)


        # ==================================
        # 4. EVALUATE REVIEW POLICIES
        # ==================================

        for policy, order in ranks.items():

            for k in budgets:

                hits[policy, k] += len(
                    actual.intersection(order[:k])
                )

    return hits, total


# ==========================================
# 5. RUN EXPERIMENTS
# ==========================================

if __name__ == "__main__":

    path = Path(__file__).with_name(
        "experiment6.csv"
    )

    with path.open("w", newline="") as file:

        writer = csv.writer(file)

        writer.writerow([
            "scenario",
            "trial",
            "budget",
            "policy",
            "reviews",
            "violations",
            "covered",
            "precision",
            "coverage"
        ])

        for scenario in ["Mixed", "Equal"]:

            sums = Counter()

            for trial in range(trials):

                seed = (
                    10000
                    + trial
                    + (trials if scenario == "Equal" else 0)
                )

                hits, total = simulate(
                    seed,
                    scenario == "Equal"
                )

                for (policy, k), count in hits.items():

                    reviews = k * rounds

                    writer.writerow([
                        scenario,
                        trial,
                        k,
                        policy,
                        reviews,
                        total,
                        count,
                        count / reviews,
                        count / total
                    ])

                    sums[policy, k] += count


            # ==============================
            # 6. DISPLAY RESULTS
            # ==============================

            print("\n", scenario, "mean precision")

            for k in budgets:

                print(f"\nReview budget: {k}%")

                for policy in [
                    "Random",
                    "Latest",
                    "Decay",
                    "Reputation"
                ]:

                    precision = (
                        sums[policy, k]
                        / (trials * rounds * k)
                    )

                    print(
                        f"{policy}: {precision:.2%}"
                    )

    print("\nResults saved to:", path)