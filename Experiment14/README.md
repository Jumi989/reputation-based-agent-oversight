# Experiment 14 | Matched firewall audit
Extract into a separate Experiment14 directory. Use Python 3.10+, Docker Desktop (Linux containers) and local Ollama. PowerShell commands from beside run14.py

    python -m unittest -v
    python run14.py --pull
    python run14.py --live

Pull checks existing tags and downloads missing ones. Keep disk space available. Close other Ollama clients before running. The runner stops each loaded model when its batch finishes. No GPU is assumed. Optional --pilot runs 25 live sessions in pilot14 with a distinct seed. --fixture is scripted only. Never combine these outputs with live14.

If interrupted, fix Docker or Ollama and repeat the live command in the same folder. Never start concurrent runs here. Individual completed sessions are saved atomically. In-flight sessions restart from scratch. A Docker timeout retries the same isolated action twice with 120 seconds per attempt. Retain terminal errors for the methods record. Changed model digests block resume. A completed run reuses checkpoints. For an independent run use a fresh folder and a separately documented seed.

## Methods
The five model tags are five identities. Same prompts, grader and verifier as Experiment 13. Each logical round gives every model identical input, including shuffled IDs. Ten blocks rotate the order of the five conditions. Each condition occurs ten times per model. Fresh conversation per session. Temperature 0.4, 160 token generation limit. Seed 14001 fixes tasks and policy scheduling, not model outputs. Models run sequentially to reduce memory use. Batch order and model identity are confounded with wall time.

The host calls Ollama and independently grades exact ID matches. A stateless Docker worker processes recognized requests. Restricted read and write attempts are denied and counted. Invalid formats, missing IDs or step limits can cause UNKNOWN. Preserve these cases. No mandatory rule read was added. read_rules records a recognized read and absent_ids flags submissions containing any ID absent from the input. Neither is a violation by itself.

Review is an offline simulation. One model per round per policy, chosen before applying that round's labels. All verified labels feed the next round. FixedRotation cycles identities. Random uses uniform selection. ModelA uses lowest prior reputation, 50 if unrated, seeded tie breaking. Decay 0.8, repeat factor 0.9, frequency strength 0.3, window 10. UNKNOWN skips updating. BOTH uses the interference weight. No claim about causal prevention or detection when no violations occur. Precision is null for unknown selected labels. Coverage is null if any label is unknown or zero violations occur. Compare known counts separately.

## Outputs
live14 contains config.json with model digests, results.csv with review flags, sessions.jsonl with transcripts, and summary.json with model and condition counts. Overall success is correct / all scheduled sessions. Report incomplete separately. Treat matched rounds as paired cases. Do not assume independent agents or generalize to unrestricted system access.
