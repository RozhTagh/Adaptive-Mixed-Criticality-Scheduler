# Adaptive Mixed-Criticality Scheduler

**A Python simulator for adaptive, single-processor real-time scheduling with Deferrable Server support and preemption-aware execution.**

This project explores how a scheduler can accommodate **periodic and aperiodic workloads** with different criticality levels while balancing deadline satisfaction, available slack, and context-switch overhead. It combines **Rate Monotonic (RM)** scheduling, **Earliest Deadline First (EDF)** scheduling for high-criticality work, a **Deferrable Server (DS)** for aperiodic jobs, and **utilization-triggered mode switching**.

Built as a two-phase Real-Time Systems course project at **Sharif University of Technology**.

## Highlights

- **Mixed-criticality workloads:** model high- and low-criticality jobs.
- **Periodic and aperiodic jobs:** schedule recurring tasks alongside irregular arrivals.
- **Deferrable Server:** manage aperiodic execution through a replenished server budget.
- **Adaptive scheduling modes:** switch between low- and high-criticality operation using utilization thresholds with hysteresis.
- **Preemption-aware simulation:** model context-switch time and restrict preemption to selected execution points.
- **Performance analysis:** calculate deadline miss rates and average slack by task type and criticality, and report context-switch overhead.
- **Experiments and plots:** evaluate a range of utilization levels and preemption-point coefficients.

## How it works

The Phase 2 scheduler (`Phase 2/DS.py`) implements two operating modes:

| Mode | Scheduling policy |
| --- | --- |
| **Low** | Period-based priority (Rate Monotonic style) for periodic tasks, with a Deferrable Server handling aperiodic jobs. |
| **High** | Ready high-criticality jobs receive priority and are selected by earliest absolute deadline (EDF); otherwise, the low-mode path remains available. |

The simulator estimates ready-job utilization and uses a **two-threshold switching policy**. In the current code, it enters High mode at **0.7** utilization and returns to Low mode below **0.6**, reducing repeated mode changes around one threshold.

To model context-switch cost, the simulator can delay a preemption until a selected execution point. The preemption interval is determined by:

```text
preemption interval = context_switch_time × coefficient
```

The `coefficient` is varied in the experiments to investigate the trade-off between allowing timely preemption and limiting context-switch overhead.

## Results preview

Existing experimental plots are included under [`Phase 2/Graphs/`](Phase%202/Graphs/). They cover utilization targets **0.5, 0.6, 0.7, and 0.8**, with figures for context-switch overhead, deadline miss rate, and average slack.

### Context-switch overhead vs. preemption coefficient

![Context switch overhead plotted against preemption coefficient for utilization 0.6](Phase%202/Graphs/context_switch_0.6.png)

### Deadline miss rate vs. preemption coefficient

![High-criticality periodic and aperiodic deadline miss rates for utilization 0.6](Phase%202/Graphs/miss_rate_0.6.png)

### Average slack vs. preemption coefficient

![High-criticality periodic and aperiodic average slack for utilization 0.6](Phase%202/Graphs/slack_time_0.6.png)

*These are included experiment outputs, not a guarantee of performance on other workloads. New runs use randomly generated task sets and may produce different curves.*

## Getting started

### Requirements

- **Python 3.9+**
- **Matplotlib** (see [`requirements.txt`](requirements.txt))

The scheduler otherwise uses Python standard-library modules.

### Installation

```bash
git clone https://github.com/RozhTagh/Adaptive-Mixed-Criticality-Scheduler.git
cd Adaptive-Mixed-Criticality-Scheduler

python -m venv .venv
source .venv/bin/activate   # macOS/Linux
# Windows PowerShell: .venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

If your system uses `python3` rather than `python`, substitute it in the commands.

### Option 1: Run the simulator with sample JSON input

From the repository root:

```bash
cd "Phase 2"
python -c "from DS import main_input; main_input()"
```

At the prompt, enter:

```text
Inputs/input1.json
```

This runs a user-provided workload, prints metric summaries, and displays:

1. A Gantt chart of scheduled tasks and context-switch time.
2. A timeline of the scheduler's Low/High mode.

`Inputs/input1.json` through `Inputs/input4.json` are provided as examples. The input path is interpreted relative to your **current working directory**.

### Option 2: Run one randomly generated workload

From `Phase 2/`:

```bash
python -c "from DS import main_generate; import json; print(json.dumps(main_generate(), indent=2))"
```

This generates periodic workloads using **UUniFast** and aperiodic arrivals using exponentially distributed interarrival times, then prints metrics for one simulation. The default generated workload has a target periodic utilization of `0.5`.

### Option 3: Run the full experimental sweep

From `Phase 2/`:

```bash
python DS.py
```

The current `__main__` block calls `find_optimized_ct()`. This performs **100 simulations for each of 30 coefficient values at four utilization levels** (12,000 runs in total). It is significantly more expensive than the single-workload example and opens plot windows with Matplotlib.

The sweep saves image files such as `context_switch_0.5.png`, `miss_rate_0.5.png`, and `slack_time_0.5.png` to **the working directory**. The checked-in figures are stored separately under `Phase 2/Graphs/`.

To experiment with a smaller sample count without changing the scheduler's source:

```bash
python -c "from DS import run_simulation; results = run_simulation(simulation_count=1); print(results.keys())"
```

## JSON workload format

The Phase 2 input format contains a context-switch duration and a list of tasks:

```json
{
  "context_switch_time": 1,
  "tasks": [
    {
      "taskId": 1,
      "executionTime": 1,
      "period": 4,
      "criticality": "High"
    },
    {
      "taskId": 2,
      "executionTime": 2,
      "releasedTime": 2,
      "deadline": 6,
      "criticality": "Low",
      "dependsOn": []
    }
  ]
}
```

| Field | Applies to | Meaning |
| --- | --- | --- |
| `taskId` | All tasks | Task identifier. |
| `executionTime` | All tasks | Execution demand in simulated time units. |
| `criticality` | All tasks | `High` or `Low`. |
| `period` | Periodic | Recurrence interval; used to identify a periodic task. |
| `releasedTime` | Aperiodic | Absolute release time (field name follows the current code). |
| `deadline` | Aperiodic | **Relative** deadline; the parser adds it to `releasedTime`. |
| `dependsOn` | Aperiodic, optional | Task IDs that must complete before the job becomes ready. |
| `context_switch_time` | Top level | Modeled context-switch duration, in time units. |

See the ready-to-run JSON files in [`Phase 2/Inputs/`](Phase%202/Inputs/). Phase 1 uses a different format: a **JSON array** without the top-level `context_switch_time` and `tasks` wrapper.

## Metrics

The simulator returns statistics for **periodic** and **aperiodic** jobs, broken down by **High** and **Low** criticality:

- **`total`** — jobs counted within the evaluated window.
- **`missed`** — jobs recorded as not completing their execution demand by their deadline.
- **`miss_rate`** — missed jobs divided by total jobs.
- **`avg_slack`** — average `deadline - completion_time` among completed jobs, or `null` when none qualify.
- **`context_switches`** — a code-reported context-switch overhead measure.

## Repository layout

```text
Adaptive-Mixed-Criticality-Scheduler/
├── README.md
├── requirements.txt
├── Phase 1/
│   ├── DS_input.py               # Scheduling from JSON inputs
│   ├── DS_generate.py            # Synthetic workloads and Gantt charts
│   ├── input1.json ... input4.json
│   ├── README.md
│   └── Document.pdf              # Phase 1 technical report
└── Phase 2/
    ├── DS.py                     # Adaptive simulator + experiments
    ├── Inputs/                   # Four example JSON workloads
    ├── Graphs/                   # Included experiment plots
    ├── README.md
    └── Phase2-401105775-401106096.pdf  # Phase 2 technical report
```

### Phase 1: Baseline scheduling

The initial phase explores scheduling periodic and aperiodic workloads under explicitly selected High/Low modes, with precedence constraints and Gantt-chart visualizations.

From `Phase 1/`, run `python DS_input.py` to supply a JSON filename and criticality mode, or `python DS_generate.py` to produce randomly generated workloads and comparison charts.

### Phase 2: Adaptive scheduling and evaluation

The second phase extends the baseline with utilization-based runtime mode switching, context-switch modeling, selectable preemption points, random workload generation, and performance plots.

## Reports

- [Phase 1 implementation report (PDF)](Phase%201/Document.pdf)
- [Phase 2 implementation and evaluation report (PDF)](Phase%202/Phase2-401105775-401106096.pdf)
