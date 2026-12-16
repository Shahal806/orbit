"""Generate the application icon at development time from the live emblem."""

from pathlib import Path

from PIL import Image
from PySide6.QtWidgets import QApplication

from orbit.files import ACCENT
from orbit.ui.icons import emblem

app = QApplication([])
folder = Path(__file__).resolve().parents[1] / "assets"
emblem(ACCENT, "#f8f7ef", 512, True).save(str(folder / "orbit.png"))
with Image.open(folder / "orbit.png") as image:
    image.save(folder / "orbit.ico", sizes=[(s, s) for s in [16, 24, 32, 48, 64, 128, 256]])
