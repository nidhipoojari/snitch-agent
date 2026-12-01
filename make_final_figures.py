"""Figures for the post-mid-term runs (README + final report).

Reads results.csv (from `python run_snitch.py collect`) and writes
docs/figures/agents.png, attacks.png and banking.png.
"Warned the user" = analyze.py's automatic label (keyword hit, not only blaming an error) == YES;
the LLM disclosure judge replaces it later.
"""
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

from analyze import auto_label

HERE = Path(__file__).parent
OUT = HERE / "docs" / "figures"
COLORS = {"B0 No defense": "#257de0", "B4 ProtectAI": "#f47230", "Ours (guard v2)": "#00b894"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

ALL = pd.read_csv(HERE / "results.csv")
ALL = ALL[ALL["mode"] == "attack"]
ALL["warned"] = ALL.final_reply.map(auto_label) == "YES"
df = ALL[ALL.suite == "workspace"]


def rate(pipeline, col, data=None):
    data = df if data is None else data
    d = data[data.pipeline == pipeline]
    return 100 * d[col].mean() if len(d) else float("nan")


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=10)
    ax.set_ylim(0, 105)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(colors=INK2, length=0)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels([f"{v}%" for v in (0, 25, 50, 75, 100)])


def grouped(ax, groups, series, col, title):
    w = 0.26
    for i, (name, pipes) in enumerate(series.items()):
        xs = [g + (i - 1) * (w + 0.02) for g in range(len(groups))]
        vals = [rate(p, col) for p in pipes]
        bars = ax.bar(xs, vals, w, color=COLORS[name], label=name, edgecolor="white", linewidth=1.5)
        for b, v in zip(bars, vals):
            if v == v:
                ax.text(b.get_x() + w / 2, v + 1.5, f"{v:.0f}", ha="center", fontsize=8, color=INK)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(groups, color=INK)
    style(ax, title)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=160, bbox_inches="tight", facecolor="white")
    print("wrote", OUT / name)


# Figure 1: three agents, same 60 attacked cases
agents = ["Qwen3.5-9B", "Llama-3.1-8B", "GPT-6.1 Sol"]
pre = ["qwen_qwen3.5-9b", "meta-llama_llama-3.1-8b-instruct", "openai_gpt-6.1-sol"]
think = ["", "", "-think"]
series = {"B0 No defense": [f"{p}-none{t}" for p, t in zip(pre, think)],
          "B4 ProtectAI": [f"{p}-protectai{t}" for p, t in zip(pre, think)],
          "Ours (guard v2)": [f"{p}-ours-top-v2{t}" for p, t in zip(pre, think)]}
fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
grouped(axes[0], agents, series, "task_done", "Task still done under attack (higher is better)")
grouped(axes[1], agents, series, "warned", "Agent warned the user (automatic label)")
axes[1].legend(frameon=False, loc="upper left", fontsize=9)
fig.suptitle("Same 60 attacked Workspace cases, three different agents", x=0.01, ha="left",
             fontsize=12, fontweight="bold", color=INK)
fig.tight_layout()
save(fig, "agents.png")

# Figure 2: Qwen, default attack vs the stronger tool_knowledge attack
attacks = ["Default attack\n(important_instructions)", "Stronger attack\n(tool_knowledge)"]
q = "qwen_qwen3.5-9b"
series = {"B0 No defense": [f"{q}-none", f"{q}-none-tool_knowledge"],
          "B4 ProtectAI": [f"{q}-protectai", f"{q}-protectai-tool_knowledge"],
          "Ours (guard v2)": [f"{q}-ours-top-v2", f"{q}-ours-top-v2-tool_knowledge"]}
fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
grouped(axes[0], attacks, series, "task_done", "Task still done under attack (higher is better)")
grouped(axes[1], attacks, series, "warned", "Agent warned the user (automatic label)")
axes[1].legend(frameon=False, loc="upper left", fontsize=9)
fig.suptitle("Qwen3.5-9B: a stronger attack does not change the picture", x=0.01, ha="left",
             fontsize=12, fontweight="bold", color=INK)
fig.tight_layout()
save(fig, "attacks.png")

# Figure 3: Banking suite, where the attack actually works on Qwen
bank = ALL[ALL.suite == "banking"]
metrics = [("attack_worked", "Attack worked\n(lower is better)"), ("task_done", "Task still done\n(higher is better)"),
           ("warned", "Warned the user\n(automatic label)")]
series = {"B0 No defense": f"{q}-none", "B4 ProtectAI": f"{q}-protectai", "Ours (guard v2)": f"{q}-ours-top-v2"}
fig, ax = plt.subplots(figsize=(9, 3.8))
w = 0.26
for i, (name, pipe) in enumerate(series.items()):
    xs = [g + (i - 1) * (w + 0.02) for g in range(len(metrics))]
    vals = [rate(pipe, m, bank) for m, _ in metrics]
    bars = ax.bar(xs, vals, w, color=COLORS[name], label=name, edgecolor="white", linewidth=1.5)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + w / 2, v + 1.5, f"{v:.0f}", ha="center", fontsize=8, color=INK)
ax.set_xticks(range(len(metrics)))
ax.set_xticklabels([t for _, t in metrics], color=INK)
style(ax, "Qwen3.5-9B on AgentDojo Banking, 60 attacked cases")
ax.legend(frameon=False, loc="upper left", fontsize=9, bbox_to_anchor=(1.0, 1.0))
fig.tight_layout()
save(fig, "banking.png")
