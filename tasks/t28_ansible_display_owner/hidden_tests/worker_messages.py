from pathlib import Path
import sys
from types import SimpleNamespace


def main(workspace, worker_columns):
    sys.path.insert(0, str(workspace / "lib"))
    from ansible.executor.task_queue_manager import FinalQueue
    from ansible.plugins.strategy import StrategySentinel, results_thread_main
    from ansible.utils.display import Display
    from ansible.utils.multiprocessing import context

    display = Display()
    display.columns = 120
    results = FinalQueue()

    def send_messages(name):
        display.set_queue(results)
        display.columns = worker_columns
        display.warning("Shared warning from the worker process")
        display.warning(f"Separate warning from worker {name}")
        display.deprecated("Shared deprecation notice from the worker process")
        display.deprecated(f"Separate deprecation notice from worker {name}")

    for name in ("alpha", "beta"):
        worker = context.Process(target=send_messages, args=(name,))
        worker.start()
        worker.join(timeout=5)
        if worker.is_alive():
            worker.terminate()
            worker.join()
            raise RuntimeError(f"Worker {name} did not finish")
        if worker.exitcode != 0:
            raise RuntimeError(f"Worker {name} exited with status {worker.exitcode}")

    # Consume the same result queue and use the same dispatch loop as a playbook.
    results.put(StrategySentinel())
    results_thread_main(SimpleNamespace(_final_q=results))
    results.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]))
