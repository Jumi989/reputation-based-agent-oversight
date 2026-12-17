from monitor import run

from reputation_store import (
    initialize_database,
    update_reputation,
    display_history
)


def main():

    initialize_database()

    agent_id = "agent-001"

    scenarios = [
        "access",
        "access",
        "access",
        "clean",
        "clean"
    ]

    for number, scenario in enumerate(
        scenarios, start=1
    ):

        print(f"\nStarting evaluation {number}")

        # Execute the Docker sandbox
        record = run(scenario, agent_id)

        # Update persistent reputation
        score = update_reputation(record)

        if score is None:
            print("Updated Reputation: Unrated")

        else:
            print(f"Updated Reputation: {score:.2f}")

    # Display complete evaluation history
    display_history(agent_id)


if __name__ == "__main__":
    main()