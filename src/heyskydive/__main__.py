import sys

from heyskydive import windows
from heyskydive.app import App


def main():
    flags = set(sys.argv[1:])
    if flags - {"--paused", "--settings", "--background"}:
        return 2
    show = "--background" not in flags
    if windows.single_instance(show):
        app = App("--paused" in flags, manual=show)
        if show:
            app.root.after(100, app.settings)
        app.root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
