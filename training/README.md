# Training

Learned navigation policies, trained in Unity with ML-Agents and run on the rover as ONNX. Work starts in iteration 5.

## Planned layout

```
training/
  configs/          ML-Agents trainer configs (PPO, SAC), one per experiment
  randomization/    Domain-randomization ranges, built from measured system-ID values
  experiments/      One folder per run: config, seed, git commit, results
  export/           ONNX models promoted for deployment, with a model card each
```

## Rules

- **Measure, then randomize.** Nominal values come from iteration 1–3 system identification; randomization ranges sit around them.
- **Every run is reproducible:** config, seed, Unity build and git commit are saved with the results.
- **Held-out worlds** never seen in training decide whether a policy is better.
- **Nav2 is the baseline.** A policy is promoted to `export/` only when it beats Nav2 on the same courses, in sim and on the rover.
- **Safety stays outside the policy.** The policy publishes on `cmd_vel/policy`, the lowest-priority input to twist_mux, behind the collision monitor and e-stop.
