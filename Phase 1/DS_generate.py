import json
import matplotlib.pyplot as plt
import re
import random
import math
import copy

class Task:
    def __init__(self, taskId, executionTime, period, criticality):
        self.taskId = taskId
        self.executionTime = executionTime
        self.period = period
        self.criticality = criticality



def print_schedule(schedule):
    for t, taskId in enumerate(schedule):
        label = taskId if taskId else "IDLE"
        print(f"time {t}-{t+1}:\t{label}")


def compute_hyperperiod(periodic_tasks):
    from math import gcd

    def lcm(a, b):
        return a * b // gcd(a, b)

    hyper = 1
    for task in periodic_tasks:
        hyper = lcm(hyper, task.period)
    return hyper


class Job:
    def __init__(self, taskId, executionTime, releaseTime, deadline, criticality):
        self.taskId = taskId
        self.executionTime = executionTime
        self.releaseTime = releaseTime
        self.remainingTime = executionTime
        self.deadline = deadline
        self.period = None
        self.criticality = criticality
        self.dependsOn = None


def generate_periodic_jobs(periodic_tasks, server, hyperperiod, p_High=0.5):
    jobs = []

    for t in range(0, hyperperiod, server.period):
        job = Job("server", server.budget, t, t + server.period, "Low")
        job.period = server.period
        jobs.append(job)

    for task in periodic_tasks:
        for t in range(0, hyperperiod, task.period):
            job = Job(
                task.taskId, task.executionTime, t, t + task.period, task.criticality
            )
            job.period = task.period
            jobs.append(job)

    return jobs


class DeferrableServer:
    def __init__(self, budget, period):
        self.budget = budget  # Q
        self.period = period  # T_s
        self.remaining_budget = budget
        self.last_replenishment = 0

    def replenish(self, time):
        if (time - self.last_replenishment) >= self.period:
            self.remaining_budget = self.budget
            self.last_replenishment = time

    def serve(self, aperiodic_jobs, time):
        self.replenish(time)
        for job in aperiodic_jobs:
            if (
                job.releaseTime <= time
                and job.remainingTime > 0
                and self.remaining_budget > 0
            ):
                self.remaining_budget -= 1
                return job
        return None



def is_job_ready(job, finished_jobs, current_time):
    if job.releaseTime > current_time or job.remainingTime <= 0:
        return False
    if job.dependsOn:
        return all(dep_id in finished_jobs for dep_id in job.dependsOn)
    return True

def schedule_system(periodic_jobs, aperiodic_jobs, server, simulation_time, mode="Low"):
    current_time: int = 0
    finished: set[str] = set()          # taskIds completed within their current period
    timeline: list[str] = []

    # Cache (taskId, period) pairs for cheap period‑boundary checks
    release_periods = {(job.taskId, job.period) for job in periodic_jobs}

    while current_time < simulation_time:
        server.replenish(current_time)
        for task_id, period in release_periods:
            if current_time % period == 0:
                finished.discard(task_id)

        is_ready = lambda j: is_job_ready(j, finished, current_time)
        ready_periodic = [j for j in periodic_jobs if is_ready(j)]
        ready_aperiodic = [j for j in aperiodic_jobs if is_ready(j)]

        # ---------------- High‑criticality first ------------------------------
        if mode == "High":
            high_ready = [j for j in ready_periodic + ready_aperiodic 
                          if j.criticality == "High"]

            if high_ready:
                job = min(high_ready, key=lambda j: j.deadline)  # EDF
                execute_job(job, current_time, timeline, finished, suffix=" (High Criticality)")
                current_time += 1
                continue

        # ---------------- Low‑criticality path --------------------------------
        if not ready_periodic:
            timeline.append(f"[{current_time}-{current_time+1}] CPU Idle")

        else:
            job = min(ready_periodic, key=lambda j: j.period)

            # --- Regular periodic job ----------------------------------------
            if job.taskId != "server":
                execute_job(job, current_time, timeline, finished)

            # --- Deferrable server path --------------------------------------
            else:
                served_job = server.serve(aperiodic_jobs, current_time)

                if served_job:
                    job.remainingTime -= 1  # consume one unit of server budget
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

    kind = "Periodic Task" if getattr(job, "period", None) else "Aperiodic Task"
    timeline.append(f"[{current_time}-{current_time+1}] {kind} {job.taskId} executed{suffix}")

    if job.remainingTime == 0:
        finished.add(job.taskId)








def uunifast(n, u_total):
    utilizations = []
    sum_u = u_total
    for i in range(1, n):
        next_sum_u = sum_u * (random.random() ** (1 / (n - i)))
        utilizations.append(sum_u - next_sum_u)
        sum_u = next_sum_u
    utilizations.append(sum_u)
    return utilizations

def generate_periodic_tasks(n, u_total, p_High, min_period=10, max_period=1000):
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
    min_period=4,
    max_period=20,
    C_mean=3,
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


def main():
    periodic, aperiodic = generate_tasks(
        num_periodic=3,
        total_util=0.4,
        p_High=0.5,
        horizon=30,
        aperiodic_rate=0.1
    )

    server1 = DeferrableServer(budget=2, period=6)
    periodic_jobs1 = generate_periodic_jobs(periodic, server1, 40)

    for task in periodic:
        print(f"id: {task.taskId}, exec: {task.executionTime}, period: {task.period}, criticality: {task.criticality}")
    
    for job in aperiodic:
        print(f"id: {job.taskId}, exec: {job.executionTime}, arrival: {job.releaseTime}, deadline: {job.deadline}, criticality: {job.criticality}")

    timeline_high = schedule_system(
        copy.deepcopy(periodic_jobs1),
        copy.deepcopy(aperiodic),
        copy.deepcopy(server1),
        simulation_time=40,
        mode="High"
    )
    gantt_chart(timeline_high, periodic, aperiodic, "High")

    plt.close('all')
    plt.gca().set_prop_cycle(None)

    server2 = DeferrableServer(budget=2, period=6)
    periodic_jobs2 = generate_periodic_jobs(periodic, server2, 40)
    timeline_low = schedule_system(
        copy.deepcopy(periodic_jobs2),
        copy.deepcopy(aperiodic),
        copy.deepcopy(server2),
        simulation_time=40,
        mode="Low"
    )
    gantt_chart(timeline_low, periodic, aperiodic, "Low")


def gantt_chart(timeline, periodic, aperiodic, criticality):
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

    fig, ax = plt.subplots(figsize=(10, 5))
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
    ax.set_title(f"Gantt Chart (mode={criticality})")
    plt.savefig(f"gantt_chart_{criticality}.png", dpi=300)  # you can change the filename/format
    plt.close()


if __name__ == "__main__":
    main()
