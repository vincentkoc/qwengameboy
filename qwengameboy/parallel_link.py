"""Opt-in parallel arithmetic at isolated peers' shared commit clock.

Only generated-record consumption runs in two workers. Bus phases, peripheral
ticks, cable edges and completion delivery stay on the scheduler's owner.
Snapshots contain the same deterministic state as serial dispatch, no threads.
"""

from concurrent.futures import ThreadPoolExecutor, wait

from .async_link import PhasedLinkedMachines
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
