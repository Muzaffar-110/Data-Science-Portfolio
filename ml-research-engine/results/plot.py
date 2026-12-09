"""Draw both panels from the verified RC1 benchmark table."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

folder = Path(__file__).resolve().parent
with (folder / "benchmark.csv").open() as f:
    rows = {(r["dataset"], r["arm"]): r for r in csv.DictReader(f)}
tasks = ["wine", "wdbc", "digits"]
arms = ["direct", "adaptive", "random"]
labels = ["Fixed logistic", "Adaptive", "Random search"]
colors = ["#25476a", "#008577", "#b66621"]
plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "rc1", "font.size": 10})
fig, (loss, cost) = plt.subplots(1, 2, figsize=(9, 3.6), width_ratios=[1.65, 1], layout="constrained")
for i, (arm, label, color) in enumerate(zip(arms, labels, colors)):
    values = [float(rows[t, arm]["log_loss"]) for t in tasks]
    loss.bar(np.arange(3) + (i - 1) * .24, values, .22, color=color, label=label)
    fits = sum(int(rows[t, arm]["fits"]) for t in tasks)
    cost.barh(i, fits, color=color)
    cost.text(fits + .5, i, str(fits), va="center")
loss.set(xticks=range(3), xticklabels=["Wine", "WDBC", "Digits"], ylabel="Held-out log loss", title="Prediction error by dataset")
loss.legend(frameon=False, fontsize=8)
cost.set(yticks=range(3), yticklabels=labels, xlim=(0, 30), xlabel="Completed fits", title="Total training effort")
cost.invert_yaxis()
for ax in (loss, cost):
    ax.spines[["top", "right"]].set_visible(False)
fig.savefig(folder / "benchmark.svg", metadata={"Date": None})
