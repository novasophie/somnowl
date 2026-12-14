import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from somnowl.pet.app import PetWindow
from somnowl.pet.tour import Tour
from somnowl.store import Log

app = QApplication.instance() or QApplication([])


def test_tour_pages_through_to_done():
    t = Tour()
    assert t.back.text() == "Skip" and t.next.text() == "Next"
    for _ in range(t.n - 1):
        t.next.click()
    assert t.i == t.n - 1 and t.next.text() == "Done"
    t.back.click()
    assert t.i == t.n - 2
    t._show(t.n - 1)
    t.next.click()  # on the last page the button is Done
    assert t.result() == Tour.Accepted


def test_menus_offer_to_replay_the_tour():
    win = PetWindow(Log())
    texts = lambda m: [a.text() for a in m.actions()]
    assert "&Basics tour…" in texts(win._context_menu())
    win._fill_tray_menu()
    assert "&Basics tour…" in texts(win._tray_menu)
