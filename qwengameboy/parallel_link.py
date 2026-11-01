"""Opt-in parallel arithmetic at isolated peers' shared commit clock.

Isolated arithmetic can run in two workers. Hardware inputs/writes, peripheral
ticks, cable edges and completion delivery stay on the scheduler's owner.
Snapshots contain the same deterministic state as serial dispatch, no threads.
"""

from concurrent.futures import ThreadPoolExecutor, wait

from .async_link import COMMAND_STAGES, PhasedLinkedMachines
from .native_backend import NativeExecutor, parallel_numeric_region


class ParallelCommitMachines(PhasedLinkedMachines):
    def __init__(self, left, right):
        if (
            not all(isinstance(m.backend, NativeExecutor) for m in (left, right))
            or left.backend is right.backend
        ):
            raise ValueError("parallel commits require two isolated native tensor executors")
        super().__init__(left, right)
        self.pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="qgb-tensor")
        self.closed = False
        self.parallel_commits = 0

    def step(self):
        if self.closed:
            raise RuntimeError("parallel commit workers are closed")
        # Admission precedes any model/host mutation. Profiling is incompatible
        # because its C counters are process-global, unlike all model state.
        with parallel_numeric_region():
            try:
                return super().step()
            except BaseException:
                self.failed = True
                raise

    def at_clock(self, now):
        completed, commits = [], []
        for i, state in enumerate(self.states):
            # Drain ordinary host/bus stages first. No shared time/cable edge
            # occurs between these independent peers' same-clock transitions.
            while not state["finished"] and state["due"] == now:
                if state["stage"] == "commit":
                    commits.append(i)
                    break
                result = self.transition(i)
                if result is not None:
                    completed.append(result)
                    break
        if len(commits) == 2:
            futures = []
            try:
                for i in commits:
                    futures.append(self.pool.submit(self.transition, i))
                for future in futures:
                    if future.result() is not None:
                        raise RuntimeError("parallel commit unexpectedly delivered a completion")
            finally:
                # Even a worker error/interrupt must settle both workers before
                # the owning scheduler exposes failure or releases admission.
                wait(futures)
            self.parallel_commits += 1
        elif commits:
            self.transition(commits[0])
        for i in commits:
            state = self.states[i]
            while not state["finished"] and state["due"] == now:
                result = self.transition(i)
                if result is not None:
                    completed.append(result)
                    break
        return sorted(completed, key=lambda row: row[0])

    def close(self):
        if not self.closed:
            self.pool.shutdown(wait=True)
            self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()


class ParallelPhaseMachines(ParallelCommitMachines):
    """Parallel isolated phase commands; all hardware writes/clocks stay owned.

    Like commit parallelism, each worker touches only one model's arithmetic and
    trace buffers. The owner prepares hardware inputs and applies generated bus
    writes after joining both workers. No pending future enters a snapshot.
    """

    def __init__(self, left, right):
        super().__init__(left, right)
        self.parallel_phases = 0

    def tensor_command(self, i, inputs):
        for tokens in inputs:
            self.machines[i].feed(tokens)

    def at_clock(self, now):
        completed, reported = [], set()
        while True:
            eligible = [
                i
                for i, state in enumerate(self.states)
                if i not in reported and not state["finished"] and state["due"] == now
            ]
            if not eligible:
                return sorted(completed, key=lambda row: row[0])
            jobs = []
            for i in eligible:
                if self.states[i]["stage"] in COMMAND_STAGES:
                    command = self.prepare_command(i)
                    if command is not None:
                        inputs = tuple(
                            self.machines[i].injection_inputs(
                                [self.command_event(i, command.token)]
                            )
                        )
                        jobs.append((i, command, inputs))
                elif self.states[i]["stage"] == "commit":
                    jobs.append((i, None, None))
                else:
                    result = self.transition(i)
                    if result is not None:
                        completed.append(result)
                        reported.add(i)
            if len(jobs) == 2:
                futures = []
                try:
                    for i, command, inputs in jobs:
                        futures.append(
                            self.pool.submit(
                                self.tensor_command if command is not None else self.transition,
                                i,
                                *([inputs] if command is not None else []),
                            )
                        )
                    for future in futures:
                        if future.result() is not None:
                            raise RuntimeError(
                                "parallel arithmetic unexpectedly delivered a completion"
                            )
                finally:
                    wait(futures)
                if any(command is not None for _, command, _ in jobs):
                    self.parallel_phases += 1
                else:
                    self.parallel_commits += 1
            elif jobs:
                i, command, inputs = jobs[0]
                if command is not None:
                    self.tensor_command(i, inputs)
                elif self.transition(i) is not None:
                    raise RuntimeError("parallel commit unexpectedly delivered a completion")
            for i, command, _ in jobs:
                if command is not None:
                    self.finish_command(i, command)
