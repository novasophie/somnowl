"""'Show my curves': last 36 h from the log + next 12 h as predicted."""

from __future__ import annotations

from datetime import datetime, timedelta

import matplotlib
matplotlib.use("QtAgg")
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtWidgets import QDialog, QVBoxLayout

from ..model import simulate
from ..model.simulate import state_at
from ..plotting import plot_states
from ..store import Log, reference_midnight


class CurvesDialog(QDialog):
    def __init__(self, log: Log, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Somnowl · your sleep pressure")
        self.resize(900, 520)
        now = datetime.now()
        ref = reference_midnight(now)
        t_now = (now - ref).total_seconds() / 3600
        person = log.person()
        schedule, doses = log.to_model(now, ref)
        start = state_at(person, t_now - 36, schedule, doses)
        past = simulate(person, t_now - 36, t_now, s0=start.s, doses=doses,
                        schedule=schedule, dt=1 / 30)
        future = simulate(person, t_now, t_now + 12, s0=past[-1].s, awake0=past[-1].awake,
                          doses=doses, dt=1 / 30)
        fig = Figure(figsize=(9, 5), tight_layout=True)
        ax = fig.add_subplot()
        to_dt = lambda t: ref + timedelta(hours=t)
        plot_states(ax, past, to_dt, doses=doses)
        plot_states(ax, future, to_dt, predicted=True, legend=False)
        ax.axvline(now, color="#888", lw=1)
        ax.text(now, 1.02, " now", color="#888", fontsize=8)
        lay = QVBoxLayout(self)
        lay.addWidget(FigureCanvasQTAgg(fig))
