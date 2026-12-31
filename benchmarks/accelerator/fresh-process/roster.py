"""Load a named contender from this directory. Names come from the local roster."""
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

HERE = Path(__file__).resolve().parent
PYTHON = {"rect": ["D", "AA", "AS", "BJ", "BT", "CI"],
          "text": ["G", "AE", "AY", "BO", "BU", "CJ"],
          "reach": ["R", "AM", "BD", "BP", "BW", "CO"],
          "span": ["V", "AN", "BH", "BQ", "BY", "CR"]}
APPS = {"rect": ["CR", "V", "AN", "BH", "BQ", "BY"],
        "text": ["CI", "D", "AA", "AS", "BJ", "BT"],
        "reach": ["CJ", "G", "AE", "AY", "BO", "BU"],
        "span": ["CO", "R", "AM", "BD", "BP", "BW"]}


def get(section, kind, code):
    roster, filename, func = {
        "algorithms": (PYTHON, "candidate.py", "solve"),
        "applications": (APPS, "workload.py", "generate"),
    }[section]
    if code not in roster[kind]:
        raise ValueError("unknown module")
    path = HERE / section / kind / code / filename
    spec = spec_from_file_location(section + "_" + kind + "_" + code, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, func)
