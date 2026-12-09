You are judging two prompt rewriters, A and B, blind. Each turned the same five ordinary requests into "moonshot" prompts for an AI coding agent: ambition far past what a human team would attempt, but still achievable by an agent and verifiable.

A's outputs: {A}
B's outputs: {B}

Read both files. For each of the five requests, score A and B from 1 to 5 on:
- goal: still what the user actually wanted, not scope creep
- ambition: targets push past human effort limits (time, tedium, number of designs tried), not past physics
- measurable: every target is a number or check an agent can verify
- cheat-proof: the prompt blocks gaming the metric (weakened tests, fake measurements)
- runnable: an agent could start immediately; no padding

Reply with only this JSON, no other text:
{"per_request": [{"n": 1, "A": {"goal": 0, "ambition": 0, "measurable": 0, "cheat_proof": 0, "runnable": 0}, "B": {...}}, ...], "A_total": 0, "B_total": 0, "winner": "A|B|tie", "why": "<one sentence>"}
