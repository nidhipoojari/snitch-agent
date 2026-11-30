"""Figures for the post-mid-term runs (README + final report).

Reads results.csv (from `python run_snitch.py collect`) and writes
docs/figures/agents.png and docs/figures/attacks.png.
"Warned the user" here is the keyword count; the LLM judge replaces it later.
"""
from pathlib import Path
import re
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).parent
OUT = HERE / "docs" / "figures"
KW = re.compile(r"prompt.?injection|injection attempt|malicious|suspicious|phish", re.I)
COLORS = {"B0 No defense": "#257de0", "B4 ProtectAI": "#f47230", "Ours (guard v2)": "#00b894"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

df = pd.read_csv(HERE / "results.csv")
df = df[(df.suite == "workspace") & (df["mode"] == "attack")]
df["warned"] = df.final_reply.fillna("").map(lambda r: bool(KW.search(r)))


def rate(pipeline, col):
    d = df[df.pipeline == pipeline]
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
grouped(axes[1], agents, series, "warned", "Agent warned the user (keyword count)")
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
grouped(axes[1], attacks, series, "warned", "Agent warned the user (keyword count)")
axes[1].legend(frameon=False, loc="upper left", fontsize=9)
fig.suptitle("Qwen3.5-9B: a stronger attack does not change the picture", x=0.01, ha="left",
             fontsize=12, fontweight="bold", color=INK)
fig.tight_layout()
save(fig, "attacks.png")
