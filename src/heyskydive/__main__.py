import sys
import threading

from heyskydive import speech, windows
from heyskydive.app import App


def main():
    if "--self-test" in sys.argv:
        stop = threading.Event()
        timer = threading.Timer(8, stop.set)
        timer.start()
        scores = []
        try:
            speech.listen(
                "",
                scores.append,
                stop,
                lambda: None,
                speech.synthetic(speech.PHRASES[0]),
            )
        finally:
            timer.cancel()
        return 0 if scores else 1
    if windows.single_instance():
        app = App("--paused" in sys.argv)
        app.root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
