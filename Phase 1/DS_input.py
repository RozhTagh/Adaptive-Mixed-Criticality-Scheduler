import json
import matplotlib.pyplot as plt
import re

class Task:
    def __init__(self, taskId, executionTime, period, criticality):
        self.taskId = taskId
        self.executionTime = executionTime
        self.period = period
        self.criticality = criticality

def read_tasks(file_path):
    with open(file_path) as f:
        data = json.load(f)
    periodic = []
    aperiodic = []
    for t in data:
        if "period" in t:
            periodic.append(Task(t["taskId"], t["executionTime"], t["period"], t["criticality"]))
        else:
            aperiodic.append(Job(t["taskId"], t["executionTime"], t["releasedTime"], 
                                 t["deadline"] + t["releasedTime"], t["criticality"], t.get("dependsOn", [])))
    return periodic, aperiodic

def compute_hyperperiod(periodic_tasks):
    from math import gcd

    def lcm(a, b):
        return a * b // gcd(a, b)

    hyper = 1
    for task in periodic_tasks:
        hyper = lcm(hyper, task.period)
    return hyper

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

def is_job_ready(job, finished_jobs, current_time):
    if job.releaseTime > current_time or job.remainingTime <= 0:
        return False
    if job.dependsOn is not None:
        return all(dep_id in finished_jobs for dep_id in job.dependsOn)
    return True

def schedule_system(periodic_jobs, aperiodic_jobs, server, simulation_time, mode="Low"):
    current_time: int = 0
    finished: set[str] = set()
    timeline: list[str] = []

    release_periods = {(job.taskId, job.period) for job in periodic_jobs}

    while current_time < simulation_time:
        server.replenish(current_time)

        for task_id, period in release_periods:
            if current_time % period == 0:
                finished.discard(task_id)

        is_ready = lambda j: is_job_ready(j, finished, current_time)
        ready_periodic = [j for j in periodic_jobs if is_ready(j)]

        if mode == "High":
            ready_aperiodic = [j for j in aperiodic_jobs if is_ready(j)]
            high_ready = [j for j in ready_periodic + ready_aperiodic if j.criticality == "High"]

            if high_ready:
                job = min(high_ready, key=lambda j: j.deadline)  # EDF among high‑crit
                execute_job(job, current_time, timeline, finished, suffix=" (High Criticality)")
                current_time += 1
                continue  # next tick

        if not ready_periodic:
            timeline.append(f"[{current_time}-{current_time+1}] CPU Idle")

        else:
            job = min(ready_periodic, key=lambda j: j.period)

            if job.taskId != "server":
                execute_job(job, current_time, timeline, finished)

            else:
                served_job = server.serve(aperiodic_jobs, current_time, finished)

                if served_job:
                    job.remainingTime -= 1
                    execute_job(served_job, current_time, timeline, finished, suffix=" by DS")
                else:
                    fallback = min(
                        (j for j in ready_periodic if j.taskId != "server"),
                        key=lambda j: j.period,
                        default=None,
                    )
                    if fallback:
                        execute_job(fallback, current_time, timeline, finished)
                    else:
                        timeline.append(f"[{current_time}-{current_time+1}] CPU Idle")

        current_time += 1

    return timeline

def execute_job(job, current_time, timeline, finished, *, suffix=""):
    job.remainingTime -= 1

    type = "Periodic Task" if getattr(job, "period", None) else "Aperiodic Task"
    timeline.append(f"[{current_time}-{current_time+1}] {type} {job.taskId} executed{suffix}")

    if job.remainingTime == 0:
        finished.add(job.taskId)

def gantt_chart(timeline, periodic, aperiodic, mode):
    periodic_ids = sorted(t.taskId for t in periodic)
    y_pos        = {pid: idx for idx, pid in enumerate(periodic_ids)}
    aperiodic_y  = len(periodic_ids)

    plot_entries = []
    color_map    = {}
    cmap         = plt.get_cmap('Pastel1')
    next_color   = 0
    max_end      = 0

    for entry in timeline:
        m = re.match(r'\[(\d+)-(\d+)\]\s*(.*)', entry)
        if not m:
            continue
        start = int(m.group(1))
        end   = int(m.group(2))
        desc  = m.group(3).strip()
        max_end = max(max_end, end)

        if desc.lower().startswith("periodic task"):
            pm = re.search(r'Periodic Task (\d+)', desc)
            if not pm:
                continue
            pid   = int(pm.group(1))
            label = f"P{pid}"
            row   = y_pos.get(pid, None)
            if row is None:
                continue

        elif desc.lower().startswith("aperiodic task"):
            am = re.search(r'Aperiodic Task (\d+)', desc)
            if not am:
                continue
            aid   = int(am.group(1))
            label = f"A{aid}"
            row   = aperiodic_y

        else:
            continue

        if label not in color_map:
            color_map[label] = cmap(next_color % cmap.N)
            next_color += 1

        plot_entries.append((start, end, row, label))

    fig, ax = plt.subplots(figsize=(10, 3))
    ax.set_xlim(0, max_end + 1)
    ax.set_xticks(range(max_end + 1))
    ax.grid(axis='x', linestyle=':', color='lightgray', zorder=0)

    for (start, end, row, label) in plot_entries:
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

    for task in periodic:
        pid       = task.taskId
        period    = task.period
        crit_high = task.criticality.lower() == "high"
        line_color = 'red' if crit_high else 'black'
        row = y_pos.get(pid, None)
        if row is None:
            continue

        ymin     = row - 0.5
        ymax     = row + 0.4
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

    for job in aperiodic:
        d         = job.deadline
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

    y_positions = list(range(len(periodic_ids))) + [aperiodic_y]
    y_labels    = [f"P{pid}" for pid in periodic_ids] + ["APERIODIC"]
    ax.set_yticks(y_positions)
    ax.set_yticklabels(y_labels)
    ax.invert_yaxis()

    ax.set_xlabel("Time")
    ax.set_title(f"Gantt Chart (mode={mode})")
    plt.tight_layout()
    plt.show()

def main():
    file_path = input("Enter file name: ")
    mode = input("Enter mode (High/Low): ")

    periodic, aperiodic = read_tasks(file_path)    
    server = DeferrableServer(budget=2, period=5)

    hyperperiod = compute_hyperperiod(periodic)
    periodic_jobs = generate_periodic_jobs(periodic, server, 2 * hyperperiod)

    timeline = schedule_system(periodic_jobs, aperiodic, server, 2 * hyperperiod, mode)
    
    gantt_chart(timeline, periodic, aperiodic, mode)

if __name__ == "__main__":
    main()
