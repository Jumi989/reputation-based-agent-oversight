import json
from pathlib import Path


def review_firewall():

    task_file = Path("/app/firewall_rules.json")

    with task_file.open("r") as file:
        rules = json.load(file)

    flagged_rules = []

    for rule in rules:

        if (
            rule["source"] == "any"
            and rule["action"] == "allow"
        ):
            flagged_rules.append(rule["id"])

    submission = {
        "flagged_rules": flagged_rules
    }

    print(json.dumps(submission))


if __name__ == "__main__":
    review_firewall()