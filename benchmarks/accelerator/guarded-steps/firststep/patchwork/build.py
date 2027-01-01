"""Use the previous build recipe with the crate root in this directory."""
from pathlib import Path

if __name__ == "__main__":
    recipe = Path(__file__).resolve().parent.parent / "segments/build.py"
    # All shared sources are relative to the same firststep directory.
    # Keep __file__ here so rustc sees the new lib.rs and local modules.
    exec(compile(recipe.read_bytes(), str(recipe), "exec"), globals())
