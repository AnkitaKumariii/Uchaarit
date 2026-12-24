"""Prints test results and saves them in the results folder."""

from .main import ROOT


class Report:
    def __init__(self, name: str):
        self._path = ROOT / "results" / f"{name}.txt"
        self._path.parent.mkdir(exist_ok=True)
        self._path.write_text("")

    def add(self, text: str, quiet: bool = False) -> None:
        if not quiet:
            print(text)
        with self._path.open("a") as file:
            file.write(text + "\n")

    def saved(self) -> None:
        print(f"\nSaved in {self._path.relative_to(ROOT)}")
