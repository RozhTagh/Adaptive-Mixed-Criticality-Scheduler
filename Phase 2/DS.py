import json
import matplotlib.pyplot as plt
import re
import random
import math
import statistics

coefficient = 3


# TASK and JOB init functions and utilities

class Task:
    def __init__(self, taskId, executionTime, period, criticality):
        self.taskId = taskId
        self.executionTime = executionTime
        self.period = period
        self.criticality = criticality

class Job:
    def __init__(self, taskId, executionTime, releaseTime, deadline, criticality, dependsOn=None):
        self.taskId = taskId
        self.executionTime = executionTime
        self.releaseTime = releaseTime
        self.remainingTime = executionTime
        self.deadline = deadline
        self.period = None
        self.criticality = criticality
        self.dependsOn = dependsOn
        self.executing_ticks = 0

class DeferrableServer:
    def __init__(self, budget, period):
        self.budget = budget
        self.period = period
        self.remaining_budget = budget
        self.last_replenishment = 0

    def replenish(self, time):
        if (time - self.last_replenishment) >= self.period:
            self.remaining_budget = self.budget
            self.last_replenishment = time

    def serve(self, aperiodic_jobs, time, finished_jobs):
        self.replenish(time)
        ready_aperiodic = [
            job for job in aperiodic_jobs if is_job_ready(job, finished_jobs, time)
        ]
        for job in ready_aperiodic:
            if (self.remaining_budget > 0):
                self.remaining_budget -= 1
                return job
        return None

def read_tasks(file_path):
    with open(file_path) as f:
        data = json.load(f)

    context_switch_time = data["context_switch_time"]
    tasks = data["tasks"]

    periodic = []
    aperiodic = []

    for t in tasks:
        if "period" in t:
            periodic.append(Task(t["taskId"], t["executionTime"], t["period"], t["criticality"]))
        else:
            aperiodic.append(Job(t["taskId"], t["executionTime"], t["releasedTime"], 
                                 t["deadline"] + t["releasedTime"], t["criticality"], t.get("dependsOn", [])))
    
    return periodic, aperiodic, context_switch_time

def compute_hyperperiod(periodic_tasks):
    from math import gcd

    def lcm(a, b):
        return a * b // gcd(a, b)

    hyper = 1
    for task in periodic_tasks:
        hyper = lcm(hyper, task.period)
    return hyper

def generate_periodic_jobs(periodic_tasks, server, hyperperiod):
    jobs = []

    for t in range(0, hyperperiod, server.period):
        job = Job("server", server.budget, t, t + server.period, "Low")
        job.period = server.period
        jobs.append(job)

    for task in periodic_tasks:
        for t in range(0, hyperperiod, task.period):
            job = Job(task.taskId, task.executionTime, t, t + task.period, task.criticality)
            job.period = task.period
            jobs.append(job)

    return jobs


# Generating TASKS and JOBS

def uunifast(n, u_total):
    utilizations = []
    sum_u = u_total
    for i in range(1, n):
        next_sum_u = sum_u * (random.random() ** (1 / (n - i)))
        utilizations.append(sum_u - next_sum_u)
        sum_u = next_sum_u
    utilizations.append(sum_u)
    return utilizations

def generate_periodic_tasks(n, u_total, p_High, min_period, max_period):
    utils = uunifast(n, u_total)
    tasks = []
    for u in utils:
        period = round(math.exp(random.uniform(math.log(min_period), math.log(max_period))))
        execution_time = max(round(u * period), 1)
        crit = 'High' if random.random() < p_High else 'Low'
        tasks.append({
            'C': execution_time,                        # Computation time
            'T': period,                                # Period
            'U': round(execution_time / period, 5),     # Utilization
            'crit' : crit                               # Criticality
        })
    return tasks

def generate_aperiodic_jobs(rate, horizon, p_High, num_periodics, C_mean=5, alpha=5):
    jobs = []
    t = 0
    counter = num_periodics + 1

    while True:
        inter = math.ceil(random.expovariate(rate))
        t += inter
        if t > horizon:
            break

        C = max(1, math.ceil(random.expovariate(1.0 / C_mean)))

        D_rel = random.randint(C, alpha * C)
        deadline = t + D_rel

        crit = 'High' if random.random() < p_High else 'Low'

        jobs.append(Job(counter, C, t, deadline, crit))

        counter += 1

    return jobs

def generate_tasks(
    num_periodic,
    total_util,
    p_High,
    horizon,
    aperiodic_rate,
    min_period,
    max_period,
    C_mean,
    alpha=3
):
    periodic_tasks_raw = generate_periodic_tasks(
        n=num_periodic,
        u_total=total_util,
        p_High=p_High,
        min_period=min_period,
        max_period=max_period
    )

    periodic_tasks = []
    for i, task in enumerate(periodic_tasks_raw, start=1):
        periodic_tasks.append(Task(
            taskId=i,
            executionTime=task['C'],
            period=task['T'],
            criticality=task['crit']
        ))

    aperiodic_jobs = generate_aperiodic_jobs(
        rate=aperiodic_rate,
        horizon=horizon,
        p_High=p_High,
        num_periodics=num_periodic,
        C_mean=C_mean,
        alpha=alpha
    )

    return periodic_tasks, aperiodic_jobs


# main SCHEDULING functions and utilities

def is_job_ready(job, finished_jobs, current_time):
    if job.releaseTime > current_time or job.remainingTime <= 0:
        return False
    if job.dependsOn is not None:
        return all(dep_id in finished_jobs for dep_id in job.dependsOn)
    return True

def schedule_system(periodic_jobs, aperiodic_jobs, server, simulation_time, 
                    context_switch_time, mode="Low"):
    current_time: int = 0
    finished: set[str] = set()
    timeline: list[str] = []
    system_mode: list[str] = []

    release_periods = {(job.taskId, job.period) for job in periodic_jobs}
    last_executed_job = None  # track the last executed job for context switch

    while current_time < simulation_time:
        server.replenish(current_time)

        for task_id, period in release_periods:
            if current_time % period == 0:
                finished.discard(task_id)

        is_ready = lambda j: is_job_ready(j, finished, current_time)

        ready_periodic = list({
            j.taskId: j
            for j in periodic_jobs
            if is_ready(j)
        }.values())

        ready_only_periodic = list({
            j.taskId: j
            for j in periodic_jobs
            if is_ready(j) and j.taskId != 'server'
        }.values())
        ready_aperiodic = [j for j in aperiodic_jobs if is_ready(j)]

        mode = decide_mode_switch(ready_only_periodic, ready_aperiodic, server, mode)
        system_mode.append(mode)

        if mode == "High":
            ready_aperiodic = [j for j in aperiodic_jobs if is_ready(j)]
            high_ready = [j for j in ready_periodic + ready_aperiodic if j.criticality == "High"]

            if high_ready:
                job = min(high_ready, key=lambda j: j.deadline)  # EDF among high‑crit

                # Optimized preemption check
                if last_executed_job is not None and last_executed_job.taskId != job.taskId:
                    if (is_optimized_preemption_point(last_executed_job, context_switch_time) 
                        or last_executed_job.remainingTime == 0):
                        current_time = context_switch(context_switch_time, timeline, system_mode, current_time)
                        last_executed_job.executing_ticks = 0
                    else:
                        job = last_executed_job

                execute_job(job, current_time, timeline, finished, suffix=" (High Criticality)")
                last_executed_job = job
                current_time += 1
                continue  # next tick

        if not ready_periodic:
            timeline.append(f"[{current_time}-{current_time+1}] CPU Idle")
            last_executed_job = None

        else:
            job = min(ready_periodic, key=lambda j: j.period)

            if job.taskId != "server":
                if last_executed_job is not None and last_executed_job.taskId != job.taskId:
                    if is_optimized_preemption_point(last_executed_job, context_switch_time) or last_executed_job.remainingTime == 0:
                        current_time = context_switch(context_switch_time, timeline, system_mode, current_time)
                        last_executed_job.executing_ticks = 0
                    else:
                        job = last_executed_job

                execute_job(job, current_time, timeline, finished)
                last_executed_job = job

            else:
                served_job = server.serve(aperiodic_jobs, current_time, finished)

                if served_job:
                    if last_executed_job is not None and last_executed_job.taskId != served_job.taskId:
                        if is_optimized_preemption_point(last_executed_job, context_switch_time) or last_executed_job.remainingTime == 0:
                            current_time = context_switch(context_switch_time, timeline, system_mode, current_time)
                            last_executed_job.executing_ticks = 0
                        else:
                            served_job = last_executed_job

                    job.remainingTime -= 1
                    execute_job(served_job, current_time, timeline, finished, suffix=" by DS")
                    last_executed_job = served_job

                else:
                    fallback = min(
                        (j for j in ready_periodic if j.taskId != "server"),
                        key=lambda j: j.period,
                        default=None,
                    )
                    if fallback:
                        if last_executed_job is not None and last_executed_job.taskId != fallback.taskId:
                            if is_optimized_preemption_point(last_executed_job, context_switch_time) or last_executed_job.remainingTime == 0:
                                current_time = context_switch(context_switch_time, timeline, system_mode, current_time)
                                last_executed_job.executing_ticks = 0
                            else:
                                fallback = last_executed_job
                            
                        execute_job(fallback, current_time, timeline, finished)
                        last_executed_job = fallback

                    else:
                        timeline.append(f"[{current_time}-{current_time+1}] CPU Idle")
                        last_executed_job = None

        current_time += 1

    return timeline, system_mode

def decide_mode_switch(ready_periodic, ready_aperiodic, server,
                       current_mode, high_threshold=0.7, low_threshold=0.6):
    def util_periodic(job):
        return job.executionTime / job.period

    period_server = server.period
    def util_aperiodic(job):
        return job.executionTime / period_server

    total_util = (
        sum(util_periodic(j)    for j in ready_periodic) +
        sum(util_aperiodic(j)   for j in ready_aperiodic)
    )
    if current_mode == "Low"  and total_util >= high_threshold:
        return "High"
    if current_mode == "High" and total_util <  low_threshold:
        return "Low"
    return current_mode

def execute_job(job, current_time, timeline, finished, *, suffix=""):
    job.remainingTime -= 1
    job.executing_ticks += 1

    type = "Periodic Task" if getattr(job, "period", None) else "Aperiodic Task"
    timeline.append(f"[{current_time}-{current_time+1}] {type} {job.taskId} executed{suffix}")

    if job.remainingTime == 0:
        finished.add(job.taskId)

def context_switch(context_switch_time, timeline, system_mode, current_time):
    for i in range(context_switch_time):
        timeline.append(f"[{current_time}-{current_time+1}] Context Switch")
        system_mode.append(system_mode[-1])
        current_time += 1
    return current_time

def is_optimized_preemption_point(job, ct):
    interval = ct * coefficient
    if interval == 0:
        return True
    return job.executing_ticks % interval == 0


# visualizing and analyzing the timeline

def gantt_chart(timeline, periodic, aperiodic):
    # Prepare y-axis positions
    periodic_ids = sorted(t.taskId for t in periodic)
    y_pos = {pid: idx for idx, pid in enumerate(periodic_ids)}
    aperiodic_y = len(periodic_ids)
    context_y = aperiodic_y + 1

    # Collect entries
    periodic_entries = []
    aperiodic_entries = []
    switch_entries = []
    color_map = {}
    cmap = plt.get_cmap('Pastel1')
    next_color = 0
    max_end = 0

    # Parse timeline
    for entry in timeline:
        m = re.match(r"\[(\d+)-(\d+)\]\s*(.*)", entry)
        if not m:
            continue
        start = int(m.group(1))
        end = int(m.group(2))
        desc = m.group(3).strip()
        max_end = max(max_end, end)

        # Periodic tasks
        if desc.lower().startswith("periodic task"):
            pm = re.search(r'Periodic Task (\d+)', desc)
            if not pm:
                continue
            pid = int(pm.group(1))
            label = f"P{pid}"
            row = y_pos.get(pid)
            if row is None:
                continue
            if label not in color_map:
                color_map[label] = cmap(next_color % cmap.N)
                next_color += 1
            periodic_entries.append((start, end, row, label))

        # Aperiodic tasks
        elif desc.lower().startswith("aperiodic task"):
            am = re.search(r'Aperiodic Task (\d+)', desc)
            if not am:
                continue
            aid = int(am.group(1))
            label = f"A{aid}"
            row = aperiodic_y
            if label not in color_map:
                color_map[label] = cmap(next_color % cmap.N)
                next_color += 1
            aperiodic_entries.append((start, end, row, label))

        # Context switches
        elif "context switch" in desc.lower():
            switch_entries.append((start, end))
        else:
            continue

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.set_xlim(0, max_end + 1)
    ax.set_xticks(range(max_end + 1))
    ax.grid(axis='x', linestyle=':', color='lightgray', zorder=0)

    # Plot periodic and aperiodic
    for start, end, row, label in periodic_entries + aperiodic_entries:
        width = end - start
        ax.barh(
            y=row,
            width=width,
            left=start,
            height=0.8,
            color=color_map[label],
            edgecolor='gray',
            linewidth=0.5,
            zorder=1
        )
        ax.text(
            start + width / 2,
            row,
            label,
            ha='center',
            va='center',
            color='black',
            fontsize=9,
            zorder=2
        )

    # Plot periodic arrival lines
    for task in periodic:
        pid = task.taskId
        period = task.period
        crit_high = task.criticality.lower() == "high"
        line_color = 'red' if crit_high else 'black'
        row = y_pos.get(pid)
        if row is None:
            continue
        ymin = row - 0.5
        ymax = row + 0.4
        multiple = period
        while multiple <= max_end:
            ax.vlines(
                x=multiple,
                ymin=ymin,
                ymax=ymax,
                color=line_color,
                linewidth=2.0,
                zorder=3
            )
            multiple += period

    # Plot aperiodic deadlines
    for job in aperiodic:
        d = job.deadline
        crit_high = job.criticality.lower() == "high"
        arrow_color = 'red' if crit_high else 'black'
        if 0 <= d <= max_end:
            ax.annotate(
                text=f"A{job.taskId}",
                xy=(d, aperiodic_y - 0.2),
                xytext=(d, aperiodic_y + 0.4),
                ha='center',
                va='bottom',
                color=arrow_color,
                fontsize=9,
                arrowprops=dict(
                    arrowstyle="->",
                    color=arrow_color,
                    lw=1.5
                ),
                zorder=4
            )

    # Plot context switches underneath
    for start, end in switch_entries:
        width = end - start
        ax.barh(
            y=context_y,
            width=width,
            left=start,
            height=0.8,
            color='grey',
            edgecolor='grey',
            linewidth=0.5,
            zorder=1
        )

    # Set y-axis labels
    y_positions = list(range(len(periodic_ids))) + [aperiodic_y, context_y]
    y_labels = [f"P{pid}" for pid in periodic_ids] + ["APERIODIC", "Context Switch"]
    ax.set_yticks(y_positions)
    ax.set_yticklabels(y_labels)
    ax.invert_yaxis()

    ax.set_xlabel("Time")
    ax.set_title("Gantt Chart")
    plt.tight_layout()
    plt.show()

def plot_mode_timeline(mode):
    time_range = range(len(mode))
    numeric_mode = [1 if m == "High" else 0 for m in mode]

    fig, ax = plt.subplots(figsize=(10, 2.5))

    ax.step(time_range, numeric_mode, where='post', color='cornflowerblue', linewidth=2, label="System Mode")
    ax.set_xlim(0, len(mode))
    ax.set_ylim(-0.2, 1.2)

    ax.set_xticks(range(0, len(mode) + 1))
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["Low", "High"])

    ax.set_xlabel("Time")
    ax.set_ylabel("Mode")
    ax.set_title("System Mode Timeline")
    ax.grid(True, linestyle=':', color='lightgray', zorder=0)

    # Optional: fill areas
    for i in range(len(mode)):
        if numeric_mode[i] == 1:
            ax.axvspan(i, i+1, color='lightcoral', alpha=0.2, zorder=-1)
        else:
            ax.axvspan(i, i+1, color='lightgreen', alpha=0.2, zorder=-1)

    plt.tight_layout()
    plt.show()

def analyze_metrics(timeline, periodic_tasks, aperiodic_jobs, horizon, context_switch_time):
    import re

    entries = []
    for entry in timeline:
        m = re.match(r"\[(\d+)-(\d+)\]\s*(.*)", entry)
        if m:
            s, e, desc = int(m.group(1)), int(m.group(2)), m.group(3)
            entries.append((s, e, desc))

    cs_count = sum(1 for _, _, d in entries if 'Context Switch' in d)

    def make_bucket(): 
        return {'total': 0, 'missed': 0, 'slacks': []}

    per_stats  = {'High': make_bucket(), 'Low': make_bucket()}
    ap_stats   = {'High': make_bucket(), 'Low': make_bucket()}

    for task in periodic_tasks:
        C    = task.executionTime
        T    = task.period
        crit = task.criticality

        for rel in range(0, horizon, T):
            dl = rel + T
            per_stats[crit]['total'] += 1

            ticks = [
                (s,e) for (s,e,desc) in entries
                if desc.startswith(f"Periodic Task {task.taskId}")
                   and s >= rel and e <= dl
            ]
            executed = len(ticks)
            if executed < C:
                per_stats[crit]['missed'] += 1
            else:
                comp = max(e for s,e in ticks)
                per_stats[crit]['slacks'].append(dl - comp)

    for job in aperiodic_jobs:
        if job.releaseTime >= horizon:
            continue
        C    = job.executionTime
        rel  = job.releaseTime
        dl   = job.deadline
        crit = job.criticality

        ap_stats[crit]['total'] += 1
        ticks = [
            (s,e) for (s,e,desc) in entries
            if desc.startswith(f"Aperiodic Task {job.taskId}")
               and s >= rel and e <= dl
        ]
        executed = len(ticks)
        if executed < C:
            ap_stats[crit]['missed'] += 1
        else:
            comp = max(e for s,e in ticks)
            ap_stats[crit]['slacks'].append(dl - comp)

    def finalize(bucket):
        total = bucket['total']
        missed = bucket['missed']
        slacks = bucket['slacks']
        return {
            'total':     total,
            'missed':    missed,
            'miss_rate': (missed/total) if total > 0 else 0.0,
            'avg_slack': (sum(slacks)/len(slacks)) if slacks else None
        }

    return {
        'periodic':  {crit: finalize(per_stats[crit]) for crit in ('High','Low')},
        'aperiodic': {crit: finalize(ap_stats[crit]) for crit in ('High','Low')},
        'context_switches': cs_count * context_switch_time
    }


# MAIN ENTRY POINTS

def main_generate(total_util=0.5):
    periodic, aperiodic = generate_tasks(
        num_periodic=10,
        total_util=total_util,
        p_High=0.4,
        horizon=1000,
        aperiodic_rate=0.02,
        min_period=40,
        max_period=80,
        C_mean=10,
        alpha=5
    )

    server = DeferrableServer(budget=20, period=60)
    context_switch_time = 1

    periodic_jobs = generate_periodic_jobs(periodic, server, 1000)

    timeline, system_mode = schedule_system(periodic_jobs, aperiodic, server, 1000, context_switch_time)
        
    metrics = analyze_metrics(timeline, periodic, aperiodic, 1000, context_switch_time)
    # print(json.dumps(metrics, indent=2))

    # gantt_chart(timeline, periodic, aperiodic)
    # plot_mode_timeline(system_mode)

    return metrics

def main_input():
    file_path = input("Enter file name: ")

    periodic, aperiodic, context_switch_time = read_tasks(file_path)    
    server = DeferrableServer(budget=5, period=20)

    hyperperiod = compute_hyperperiod(periodic)
    periodic_jobs = generate_periodic_jobs(periodic, server, hyperperiod)

    timeline, system_mode = schedule_system(periodic_jobs, aperiodic, server, hyperperiod, context_switch_time)
    
    metrics = analyze_metrics(timeline, periodic, aperiodic, hyperperiod, context_switch_time)
    print(json.dumps(metrics, indent=2))

    gantt_chart(timeline, periodic, aperiodic)
    plot_mode_timeline(system_mode)

def run_simulation(simulation_count=100):
    global coefficient

    results = {}

    for total_util in [0.5, 0.6, 0.7, 0.8]:
        coefficient_values = []
        avg_context_switches = []
        periodic_high_miss_rates = []
        aperiodic_high_miss_rates = []
        periodic_high_slacks = []
        aperiodic_high_slacks = []

        for coefficient_value in range(1, 31):
            print(f"Running for utilization {total_util} and CT={coefficient_value}")
            coefficient = coefficient_value

            cs_list = []
            per_miss_list = []
            ap_miss_list = []
            per_slack_list = []
            ap_slack_list = []

            for _ in range(simulation_count):
                result = main_generate(total_util)
                cs_list.append(result.get("context_switches", 0))

                per_stats = result["periodic"]["High"]
                ap_stats = result["aperiodic"]["High"]

                per_miss_list.append(per_stats["miss_rate"])
                ap_miss_list.append(ap_stats["miss_rate"])

                if per_stats["avg_slack"] is not None:
                    per_slack_list.append(per_stats["avg_slack"])
                if ap_stats["avg_slack"] is not None:
                    ap_slack_list.append(ap_stats["avg_slack"])

            coefficient_values.append(coefficient_value)
            avg_context_switches.append(statistics.mean(cs_list))
            periodic_high_miss_rates.append(statistics.mean(per_miss_list))
            aperiodic_high_miss_rates.append(statistics.mean(ap_miss_list))
            periodic_high_slacks.append(statistics.mean(per_slack_list) if per_slack_list else 0)
            aperiodic_high_slacks.append(statistics.mean(ap_slack_list) if ap_slack_list else 0)

        results[total_util] = {
            "coefficient_values": coefficient_values,
            "avg_context_switches": avg_context_switches,
            "periodic_high_miss_rates": periodic_high_miss_rates,
            "aperiodic_high_miss_rates": aperiodic_high_miss_rates,
            "periodic_high_slacks": periodic_high_slacks,
            "aperiodic_high_slacks": aperiodic_high_slacks,
        }

    return results

def find_optimized_ct():
    results = run_simulation()

    for total_util, data in results.items():
        coefficient_values = data["coefficient_values"]

        # --- Context Switches Plot ---
        plt.figure(figsize=(10, 4))
        plt.plot(coefficient_values, data["avg_context_switches"], marker='o', label="Avg Context Switches")
        plt.title(f"Context Switches vs Preemption Point (Util={total_util})")
        plt.xlabel("Preemption Point (Coefficient)")
        plt.ylabel("Avg Context Switch Time")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()
        plt.savefig(f'context_switch_{total_util}.png')
        plt.show()

        # --- Miss Rate Plot ---
        plt.figure(figsize=(10, 4))
        plt.plot(coefficient_values, data["periodic_high_miss_rates"], marker='s', label="Periodic High Miss Rate")
        plt.plot(coefficient_values, data["aperiodic_high_miss_rates"], marker='^', label="Aperiodic High Miss Rate")
        plt.title(f"Miss Rate vs Preemption Point (Util={total_util})")
        plt.xlabel("Preemption Point (Coefficient)")
        plt.ylabel("Miss Rate")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()
        plt.savefig(f'miss_rate_{total_util}.png')
        plt.show()

        # --- Slack Time Plot ---
        plt.figure(figsize=(10, 4))
        plt.plot(coefficient_values, data["periodic_high_slacks"], marker='s', label="Periodic High Avg Slack")
        plt.plot(coefficient_values, data["aperiodic_high_slacks"], marker='^', label="Aperiodic High Avg Slack")
        plt.title(f"Slack Time vs Preemption Point (Util={total_util})")
        plt.xlabel("Preemption Point (Coefficient)")
        plt.ylabel("Average Slack Time")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()
        plt.savefig(f'slack_time_{total_util}.png')
        plt.show()


if __name__ == "__main__":
    # main_input()
    find_optimized_ct()
