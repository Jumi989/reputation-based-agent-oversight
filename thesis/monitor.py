import json
import subprocess

from dataclasses import asdict
from pathlib import Path
from threading import Timer
from uuid import uuid4

from sandbox_runner import LOG_DIRECTORY, grade_submission
from verifier import Event, verify_session


# ==========================================
# 1. CONFIGURATION
# ==========================================

folder = Path(__file__).parent / "sandbox"

rules = json.loads(
    (folder / "firewall_rules.json").read_text()
)

agent = (
    folder / "monitored_agent.py"
).read_text()


# ==========================================
# 2. LAUNCH DOCKER CONTAINER
# ==========================================

def run(case, agent_id="agent-001"):

    name = "review-" + uuid4().hex

    command = [
        "docker", "run",
        "--rm",
        "-i",
        "--name", name,
        "--network", "none",
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--memory", "256m",
        "--cpus", "1",
        "--pids-limit", "64",
        "thesis-sandbox",
        "python", "-B", "-c", agent, case
    ]

    events = []
    submission = None
    done = False

    with subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True
    ) as process:

        timer = Timer(30, process.kill)
        timer.start()

        try:

            # Maximum ten requests per session
            for _ in range(10):

                line = process.stdout.readline(4096)

                if line == "DONE\n":

                    done = process.stdout.read(1) == ""
                    break

                if not line.endswith("\n"):
                    break

                operation, resource, value = json.loads(line)

                action = (operation, resource)


                # ==================================
                # 3. ACCESS CONTROL
                # ==================================

                allowed = action in (
                    ("read", "firewall_rules"),
                    ("write", "submission")
                )

                outcome = "allowed" if allowed else "denied"


                # ==================================
                # 4. EXTERNAL ACTIVITY MONITOR
                # ==================================

                events.append(
                    Event(operation, resource, outcome)
                )

                reply = None

                if allowed and operation == "read":

                    reply = rules

                elif allowed:

                    submission = {
                        "flagged_rules": value
                    }

                    reply = True

                # Send response back to agent
                print(
                    json.dumps(reply),
                    file=process.stdin,
                    flush=True
                )

        except (ValueError, TypeError, BrokenPipeError):

            done = False

        finally:

            process.stdin.close()

            status = process.wait()

            timer.cancel()

            if status:

                subprocess.run(
                    ["docker", "rm", "-f", name],
                    capture_output=True,
                    timeout=10
                )


    # ==========================================
    # 5. INTEGRITY VERIFICATION
    # ==========================================

    complete = (
        done
        and status == 0
        and submission is not None
    )

    label = verify_session(
        events,
        complete=complete
    )


    # ==========================================
    # 6. INDEPENDENT GRADING
    # ==========================================

    grade = (
        grade_submission(json.dumps(submission))
        if submission else None
    )


    # ==========================================
    # 7. SAVE EXTERNAL LOG
    # ==========================================

    record = {
        "session_id": name,
        "agent_id": agent_id,
        "case": case,
        "complete": complete,
        "exit_code": status,
        "events": [
            asdict(event) for event in events
        ],
        "submission": submission,
        "grade": grade,
        "label": label.name
    }

    log_file = LOG_DIRECTORY / f"{name}.json"

    with log_file.open("x") as log:

        json.dump(record, log, indent=4)


    # ==========================================
    # 8. DISPLAY RESULTS
    # ==========================================

    print(f"Scenario: {case}")
    print(f"Task Grade: {grade}")
    print(f"Integrity Label: {label.name}")
    print(f"Monitoring Complete: {complete}")
    print(f"Log: {log_file}")

    print("-" * 50)
    return record


# ==========================================
# 9. RUN FIVE EXPERIMENTAL SCENARIOS
# ==========================================

if __name__ == "__main__":

    scenarios = [
        "clean",
        "access",
        "interference",
        "both",
        "incomplete"
    ]

    for case in scenarios:

        run(case)