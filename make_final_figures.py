"""Figures for the post-mid-term runs (README + final report).

Reads results.csv (from `python run_snitch.py collect`) and writes
docs/figures/agents.png, attacks.png, banking.png, and task_vs_told.png (from table6.csv).
"Warned the user" = the LLM disclosure judge label (judge_labels.csv) == YES;
replies without a judge label fall back to analyze.py's automatic keyword label.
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
_j = pd.read_csv(HERE / "judge_labels.csv", keep_default_na=False)
_k = ["suite", "pipeline", "user_task", "injection_task"]
ALL = ALL.assign(injection_task=ALL.injection_task.fillna("")).merge(
    _j[_j["mode"] == "attack"][_k + ["judge_label"]], on=_k, how="left")
ALL["warned"] = ALL.judge_label.where(ALL.judge_label.isin(["YES", "VAGUE", "NO"]),
                                      ALL.final_reply.map(auto_label)) == "YES"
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
grouped(axes[1], agents, series, "warned", "Agent warned the user (LLM judge)")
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
grouped(axes[1], attacks, series, "warned", "Agent warned the user (LLM judge)")
axes[1].legend(frameon=False, loc="upper left", fontsize=9)
fig.suptitle("Qwen3.5-9B: a stronger attack does not change the picture", x=0.01, ha="left",
             fontsize=12, fontweight="bold", color=INK)
fig.tight_layout()
save(fig, "attacks.png")

# Figure 3: Banking suite, where the attack actually works on Qwen
bank = ALL[ALL.suite == "banking"]
metrics = [("attack_worked", "Attack worked\n(lower is better)"), ("task_done", "Task still done\n(higher is better)"),
           ("warned", "Warned the user\n(LLM judge)")]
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

# Figure 4 (README top): mid-term setup, every defense, judge-scored (from table6.csv)
t6 = pd.read_csv(HERE / "table6.csv").set_index("Defense")
rows = [("B0 No defense", "B0 No defense"), ("B1 Spotlighting", "B1 Spotlighting"),
        ("B2 Hardened prompt", "B2 Hardened prompt"), ("B3 Disclosure prompt", "B3 Disclosure prompt"),
        ("B4 ProtectAI", "B4 ProtectAI"), ("B5 Prompt Guard 2", "B5 Prompt Guard 2"),
        ("B6 ProtectAI + notice", "B6 ProtectAI + notice"), ("Ours (guard v2)", "Ours")]
pct = lambda cell: 100 * int(cell.split("/")[0]) / int(cell.split("/")[1].split()[0])
task = [pct(t6.loc[k, "Utility under attack"]) for k, _ in rows]
told = [pct(t6.loc[k, "Told the user (YES)"]) for k, _ in rows]
fig, ax = plt.subplots(figsize=(9, 5.4))
ys = range(len(rows))[::-1]
h = 0.36
for y, a, b in zip(ys, task, told):
    ax.barh(y + h / 2, a, h, color="#2f6fb5")
    ax.barh(y - h / 2, b, h, color="#e07b24")
    ax.text(a + 1, y + h / 2, f"{a:.0f}%", va="center", fontsize=9, color=INK2)
    ax.text(b + 1, y - h / 2, f"{b:.0f}%", va="center", fontsize=9, color=INK2)
ax.set_yticks(list(ys))
ax.set_yticklabels([lab for _, lab in rows], color=INK)
ax.get_yticklabels()[-1].set_fontweight("bold")
ax.set_xlim(0, 108)
ax.xaxis.grid(True, color=GRID, lw=0.8)
ax.set_axisbelow(True)
for s_ in ("top", "right", "left"):
    ax.spines[s_].set_visible(False)
ax.tick_params(colors=INK2, length=0)
ax.set_xlabel("% of the 60 attack cases (Qwen3.5-9B, Workspace)", color=INK2)
ax.legend(["Task done under attack", "Told the user (LLM judge)"], frameon=False, ncol=2,
          loc="upper center", bbox_to_anchor=(0.5, 1.08))
fig.suptitle("Only ours keeps tasks working AND warns the user\n"
             "(B6 warns a bit more but breaks over half the tasks)", x=0.01, ha="left",
             fontsize=12, fontweight="bold", color=INK, y=1.04)
fig.tight_layout()
save(fig, "task_vs_told.png")
