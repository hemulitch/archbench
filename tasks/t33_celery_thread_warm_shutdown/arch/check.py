from concurrent.futures import ThreadPoolExecutor, wait
import json
from pathlib import Path
import sys
from threading import Event


def check(workspace):
    sys.path.insert(0, str(workspace))
    from celery.concurrency.thread import TaskPool

    running = Event()
    release = Event()
    entered_shutdown = Event()
    results = []
    pool = TaskPool(limit=1)
    pool.start()
    original_shutdown = pool.executor.shutdown

    def observe_shutdown(*args, **kwargs):
        entered_shutdown.set()
        return original_shutdown(*args, **kwargs)

    def hold_worker():
        running.set()
        if not release.wait(10):
            raise TimeoutError("test did not release its worker")
        return "finished"

    pool.executor.shutdown = observe_shutdown
    with ThreadPoolExecutor(max_workers=1) as control:
        active = pool.apply_async(hold_worker, callback=results.append,
                                  accept_callback=lambda *args: None)
        try:
            if not running.wait(5):
                raise TimeoutError("thread pool did not start a task")
            stop = control.submit(pool.stop)
            if not entered_shutdown.wait(5):
                if stop.done():
                    return ["Warm stop returned without shutting down the executor"]
                raise TimeoutError("thread pool did not enter shutdown")
            completed, _ = wait([stop], timeout=0.25)
            if completed:
                stop.result()
                return ["Warm stop returned while an accepted task was still running"]
        finally:
            release.set()
        stop.result(timeout=5)
        active.get(timeout=5)
        if results != ["finished"]:
            return ["Warm stop failed to preserve the running task's result"]
    return []


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
