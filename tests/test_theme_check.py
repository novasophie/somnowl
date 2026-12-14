import os
import re
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication  # noqa: E402

from somnowl.pet import theme  # noqa: E402


def test_checked_indicators_point_at_real_check_images():
    app = QApplication.instance() or QApplication([])
    theme.apply(app)
    qss = app.styleSheet()
    urls = re.findall(r"image: url\(([^)]+)\)", qss)
    assert len(urls) == 2 and "QMenu::indicator:checked" in qss
    for u in urls:
        for suffix in ("", "@2x", "@3x"):
            p = Path(u)
            assert p.with_name(p.stem + suffix + ".png").is_file()
