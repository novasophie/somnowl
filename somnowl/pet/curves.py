"""'Show my curves': last 36 h from the log + next 12 h as predicted. Styled as variation B (Night Glass)."""

from __future__ import annotations

from datetime import datetime, timedelta

import matplotlib
import matplotlib.dates as mdates
matplotlib.use("QtAgg")
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .. import engine
from ..model import simulate
from ..model.simulate import state_at
from ..plotting import plot_states
from ..store import Log, reference_midnight
from ..summary import clock
from .theme import chart_colors


def _qss(c: dict) -> str:
    return f"""
* {{ font-family: "Segoe UI Variable Text", "Segoe UI"; font-size: 13px; color: {c['ink']}; }}
QDialog {{ background: {c['bg']}; }}
QLabel[role="title"] {{ font-size: 18px; font-weight: 600; }}
QLabel[role="stat"] {{ font-size: 18px; font-weight: 600; }}
QLabel[role="hint"] {{ font-size: 12px; color: {c['text']}; }}
QWidget#Card {{ background: {c['grid']}; border-radius: 14px; }}
"""


class CurvesDialog(QDialog):
    def __init__(self, log: Log, parent=None):
        super().__init__(parent)
        c = chart_colors()
        self.setWindowTitle("Somnowl · your sleep pressure")
        self.setStyleSheet(_qss(c))  # overrides the app-wide pixel style for this window only
        self.resize(900, 600)
        self.setWindowFlag(Qt.WindowStaysOnTopHint)  # the owl is always-on-top; don't hide behind it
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

        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(16)
        title = QLabel("Your sleep pressure")
        title.setProperty("role", "title")
        lay.addWidget(title)
        lay.addLayout(self._stats(engine.read(log, now), c))
        if not log.drinks and not log.sleeps:
            hint = QLabel(f"No drinks or nights logged yet. This curve uses your usual schedule "
                          f"({clock(log.settings.usual_bedtime)} to {clock(log.settings.usual_wake)}).")
            hint.setProperty("role", "hint")
            lay.addWidget(hint)

        palette = {"s": c["felt"] + "73", "felt": c["felt"], "gate": c["ink"] + "b3",
                   "sleep": c["sleep"] + "59", "caf": c["hidden"]}
        rc = {"axes.facecolor": c["bg"], "figure.facecolor": c["bg"], "axes.edgecolor": c["grid"],
              "axes.labelcolor": c["text"], "xtick.color": c["text"], "ytick.color": c["text"],
              "text.color": c["text"], "grid.color": c["grid"], "legend.labelcolor": c["text"],
              "font.family": ["Segoe UI", "DejaVu Sans"], "lines.linewidth": 2.5}
        with matplotlib.rc_context(rc):
            fig = Figure(figsize=(9, 5), tight_layout=True)
            ax = fig.add_subplot()
            ax.grid(True, axis="y", lw=1)
            to_dt = lambda t: ref + timedelta(hours=t)
            plot_states(ax, past, to_dt, doses=doses, legend=False, colors=palette)
            handles = ax.get_legend_handles_labels()  # the dashed prediction repeats these labels
            plot_states(ax, future, to_dt, predicted=True, legend=False, colors=palette)
            for d in doses:
                if past[0].t <= d.t <= future[-1].t:
                    ax.annotate(f"{d.mg:g} mg", (to_dt(d.t), 1.0), color=c["hidden"], fontsize=8,
                                ha="center", va="bottom")
            ax.axvline(now, color=c["accent"], lw=1.5)
            ax.text(now, 1.02, " now", color=c["accent"], fontsize=8)
            # below the plot: inside it the legend covered the dose labels and the curves
            ax.legend(*handles, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=8,
                      frameon=False)
            loc = mdates.AutoDateLocator(maxticks=7)
            ax.xaxis.set_major_locator(loc)
            fmt = mdates.ConciseDateFormatter(loc, offset_formats=[""] * 6)  # "12-12 18" labels overlapped
            ax.xaxis.set_major_formatter(fmt)
            lay.addWidget(FigureCanvasQTAgg(fig), 1)

    def _stats(self, r: engine.Reading, c: dict) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(12)
        fmt = lambda dt: dt.strftime("%H:%M") if dt else "–"
        for name, value, color in (("Sleep gate opens", fmt(r.gate_opens), c["ink"]),
                                   ("Hidden by caffeine now", f"{r.state.hidden:.2f}", c["hidden"]),
                                   ("Caffeine below 10%", fmt(r.caffeine_clear), c["ink"])):
            card = QWidget(objectName="Card")
            card.setAttribute(Qt.WA_StyledBackground)
            v = QVBoxLayout(card)
            v.setContentsMargins(16, 12, 16, 12)
            n = QLabel(name)
            n.setProperty("role", "hint")
            val = QLabel(value)
            val.setProperty("role", "stat")
            val.setStyleSheet(f"color: {color};")
            v.addWidget(n)
            v.addWidget(val)
            row.addWidget(card)
        return row
