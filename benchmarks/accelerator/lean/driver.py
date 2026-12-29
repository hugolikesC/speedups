"""Use the registered no-install controller with the seven-method study protocol."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study


def main():
    controller = study.component("driver.py")
    # This is a private module instance. Only the protocol and study folder change.
    controller.p = study
    controller.need = study.need
    controller.main()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        reason = str(error) if type(error) is ValueError else type(error).__name__
        raise SystemExit("Study stopped. " + reason) from None
