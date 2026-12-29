from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import Mock

from celery.concurrency.thread import TaskPool


def test_feature_shutdown_cancels_pending_task_before_callbacks():
    running = Event()
    release = Event()
    pending_done = Event()
    pool = TaskPool(limit=1)
    pool.start()

    def hold_worker():
        running.set()
        release.wait(5)

    target = Mock()
    accepted = Mock()
    completed = Mock()

    with ThreadPoolExecutor(max_workers=1) as control:
        pool.apply_async(hold_worker, callback=Mock(), accept_callback=Mock())
        try:
            assert running.wait(5)
            pending = pool.apply_async(target, callback=completed, accept_callback=accepted)
            pending.f.add_done_callback(lambda future: pending_done.set())
            stopping = control.submit(pool.stop)
            assert pending_done.wait(1), "pending work still queued during shutdown"
            assert pending.f.cancelled()
        finally:
            release.set()
        stopping.result(timeout=5)

    target.assert_not_called()
    accepted.assert_not_called()
    completed.assert_not_called()
