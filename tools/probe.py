import threading

from synthetic import synthetic

from heyskydive.speech import PHRASES, listen

stop = threading.Event()
timer = threading.Timer(6, stop.set)
timer.start()
try:
    listen("", print, stop, lambda: print("ready"), synthetic(PHRASES[0]))
finally:
    timer.cancel()
