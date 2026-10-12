# Phase 2 — Adaptive Mixed-Criticality Scheduler

This phase extends the baseline simulation with **runtime switching between Low and High modes**, **context-switch overhead**, **preemption-point selection**, and **experimental analysis**.

For installation, detailed algorithm documentation, the input schema, and result plots, see the [main project README](../README.md).

## Quick start

Run the following commands from `Phase 2/`, after installing the root `requirements.txt`:

**Custom JSON workload and Gantt/mode plots**

```bash
python -c "from DS import main_input; main_input()"
```

When prompted, enter `Inputs/input1.json` (or any of `input2.json` through `input4.json`).

**Single generated workload and metrics**

```bash
python -c "from DS import main_generate; import json; print(json.dumps(main_generate(), indent=2))"
```

**Full randomized experiment sweep** (12,000 simulation runs at the current defaults):

```bash
python DS.py
```

The experiment writes new PNG files to the current working directory. The existing plots are in [`Graphs/`](Graphs/), and the technical report is [Phase2-401105775-401106096.pdf](Phase2-401105775-401106096.pdf).

> There is currently no `--plot` CLI flag, `utils/` package, or `results/` directory in this implementation.
