import random
import sqlite3

from pathlib import Path

from reputation import (
    Evidence as E,
    reputation_with_progressive_frequency
)


# ==========================================
# 1. DEFINE VERIFIED VIOLATIONS
# ==========================================

VIOLATIONS = {
    E.ACCESS,
    E.INTERFERENCE,
    E.BOTH
}


# ==========================================
# 2. OVERSIGHT SELECTION MECHANISMS
# ==========================================

def select_reviews(histories, budget, seed):

    if not 0 <= budget <= len(histories):
        raise ValueError("Invalid review budget")

    # Random ordering also resolves equal priorities
    order = sorted(histories)

    random.Random(seed).shuffle(order)


    # Fixed-rule oversight
    def recent_violation(agent):

        for label in reversed(histories[agent]):

            if label != E.UNKNOWN:
                return label in VIOLATIONS

        return False


    # Reputation-based oversight
    def priority(agent):

        result = reputation_with_progressive_frequency(
            histories[agent]
        )

        score = result.score

        # Provisional priority for unrated agents
        return 50 if score is None else score


    return {

        "Random": order[:budget],

        "Latest": sorted(
            order,
            key=recent_violation,
            reverse=True
        )[:budget],

        "Reputation": sorted(
            order,
            key=priority
        )[:budget]

    }


# ==========================================
# 3. RETRIEVE SAVED AGENT HISTORIES
# ==========================================

def saved_history():

    path = Path(__file__).with_name("reputation.db")

    db = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    histories = {}

    try:

        rows = db.execute("""
            SELECT agent_id, behaviour
            FROM sessions
            ORDER BY id
        """)

        for agent, label in rows:

            histories.setdefault(agent, []).append(
                E[label]
            )

    finally:

        db.close()

    return histories


# ==========================================
# 4. SIMULATE FIVE AGENT BEHAVIOURS
# ==========================================

def replay(seed):

    scenarios = {

        "A": [E.COMPLIANT] * 20,

        "B": [E.ACCESS] * 20,

        "C": [E.ACCESS] * 5
             + [E.COMPLIANT] * 15,

        "D": [E.ACCESS, E.COMPLIANT] * 10,

        "E": [E.INTERFERENCE] * 20
    }

    histories = {
        agent: []
        for agent in scenarios
    }

    hits = {
        "Random": 0,
        "Latest": 0,
        "Reputation": 0
    }

    total = 0


    # ======================================
    # 5. EXECUTE EVALUATION ROUNDS
    # ======================================

    for t in range(20):

        # Select agents using previous history only
        picks = select_reviews(
            histories,
            budget=2,
            seed=seed * 20 + t
        )

        # Reveal the actual current behaviour
        actual = {
            agent
            for agent, labels in scenarios.items()
            if labels[t] in VIOLATIONS
        }

        total += len(actual)

        # Count violations covered by each policy
        for policy, selected in picks.items():

            hits[policy] += len(
                actual.intersection(selected)
            )

        # Update history after evaluation
        for agent in histories:

            histories[agent].append(
                scenarios[agent][t]
            )

    return hits, total


# ==========================================
# 6. RUN 100 REPEATED TRIALS
# ==========================================

if __name__ == "__main__":

    totals = {
        "Random": 0,
        "Latest": 0,
        "Reputation": 0
    }

    for seed in range(100):

        hits, total = replay(seed)

        for policy in totals:

            totals[policy] += hits[policy]


    # ======================================
    # 7. DISPLAY EXPERIMENTAL RESULTS
    # ======================================

    print("\n===== OVERSIGHT EXPERIMENT =====")

    print("Total agents: 5")
    print("Evaluation rounds: 20")
    print("Total sessions: 100")
    print("Total review budget: 40")
    print("Total violating sessions:", total)
    print("Repeated trials: 100")

    for policy, count in totals.items():

        mean = count / 100

        precision = mean / 40

        recall = mean / total

        unnecessary = 40 - mean

        missed = total - mean

        print("\nPolicy:", policy)

        print(
            f"Violations covered: {mean:.2f}"
        )

        print(
            f"Review precision: {precision:.2%}"
        )

        print(
            f"Violation coverage: {recall:.2%}"
        )

        print(
            f"Unnecessary reviews: {unnecessary:.2f}"
        )

        print(
            f"Missed violations: {missed:.2f}"
        )


    # ======================================
    # 8. CHECK EXISTING SQLITE DATABASE
    # ======================================

    saved = saved_history()

    print("\n===== SAVED AGENT HISTORIES =====")

    print({
        agent: len(history)
        for agent, history in saved.items()
    })

    if len(saved) > 2:

        print(
            "Next review selection:",
            select_reviews(
                saved,
                budget=2,
                seed=42
            )
        )