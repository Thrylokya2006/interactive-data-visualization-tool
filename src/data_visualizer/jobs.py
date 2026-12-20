"""Run background tasks and deliver results through a thread-safe queue."""

from collections.abc import Callable
from queue import Empty, Queue
from threading import Thread


class Jobs:
    """One active task at a time. Poll from the Tk event loop."""

    def __init__(self) -> None:
        self.queue: Queue[tuple[bool, object]] = Queue()
        self.busy = False

    def start(self, task: Callable[[], object]) -> None:
        if self.busy:
            raise RuntimeError("A task is already running.")
        self.busy = True

        def run() -> None:
            try:
                self.queue.put((True, task()))
            except Exception as error:
                self.queue.put((False, error))

        Thread(target=run, name="visualizer-worker", daemon=False).start()

    def poll(self) -> tuple[bool, object] | None:
        try:
            result = self.queue.get_nowait()
        except Empty:
            return None
        self.busy = False
        return result
