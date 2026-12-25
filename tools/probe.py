import threading

from synthetic import synthetic

from heyskydive.speech import listen

stop = threading.Event()
timer = threading.Timer(6, stop.set)
timer.start()
try:
    listen("", print, stop, lambda: print("ready"), synthetic("ヘイ スカイダイブ"))
finally:
    timer.cancel()
