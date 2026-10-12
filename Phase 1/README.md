# Phase 1 — Baseline Mixed-Criticality Scheduling

This phase implements Deferrable Server-based scheduling and Gantt-chart visualization for periodic and aperiodic tasks. It supports a user-selected `High` or `Low` scheduling mode, synthetic workload generation, and task precedence constraints.

## Run with example inputs

From the `Phase 1/` directory (after installing the repository's `requirements.txt`):

```bash
python DS_input.py
```

Enter a JSON file name such as `input1.json`, then a mode (`High` or `Low`) when prompted. The JSON files have the following intent:

- `input1.json`: Example with similar behavior across High and Low modes.
- `input2.json`: Example showing how the chosen criticality mode can change the schedule.
- `input3.json`: Jobs with precedence constraints.
- `input4.json`: Similar workload without those precedence constraints.

To generate synthetic tasks and compare the High and Low mode schedules:

```bash
python DS_generate.py
```

This produces Gantt chart files in the current working directory.

See the [root README](../README.md) for the full project overview, or [Document.pdf](Document.pdf) for this phase's technical report.
