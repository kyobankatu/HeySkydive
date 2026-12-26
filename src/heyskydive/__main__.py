import sys

from heyskydive import windows
from heyskydive.app import App

FLAGS = ("--paused", "--settings", "--background")


def main():
    flags = set(sys.argv[1:])
    if flags.difference(FLAGS):
        return 2
    if getattr(sys, "frozen", False) and not windows.same_session_user():
        windows.show_account_error()
        return 1
    show = "--background" not in flags
    if windows.single_instance(show):
        app = App("--paused" in flags, manual=show)
        if show:
            app.root.after(100, app.settings)
        app.root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
