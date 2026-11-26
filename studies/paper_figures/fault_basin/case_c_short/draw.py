"""Draw the Bus 4 conductance-duration map and the Case C clearing projections."""
import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"case_c_overlay"))
from plot import basin, OUTCOMES

def draw(grid_path, states_path, output):
    grid = pd.read_csv(grid_path)
    background = pd.read_csv(states_path)
    baseline = grid.query("t_s == .15 and g_pu == 20").iloc[0]
    opened = grid.query("t_s == 0").iloc[0]
    values = grid[["t_s","g_pu"]].to_numpy()
    assert len(grid) == 358 and len(np.unique(values,axis=0)) == len(grid)

    plt.rcParams.update({"font.size":9,"pdf.fonttype":42,"hatch.linewidth":.32,
                         "axes.spines.top":False,"axes.spines.right":False})
    fig, (trial, ax) = plt.subplots(1,2,figsize=(9.6,4.25),gridspec_kw={"width_ratios":[1,1.18]})
    fig.subplots_adjust(bottom=.235, left=.075, right=.97, top=.86,wspace=.34)
    categories = {"recovery":"#087483","negative_running":"#a8324b","positive_running":"#670e88",
                  "unresolved":"#747477"}
    for name, part in grid.groupby("label"):
        trial.scatter(part.t_s*1000, part.g_pu, color=categories[name],s=12,linewidths=0,alpha=.8,
                      clip_on=False,zorder=3)
    trial.scatter(baseline.t_s*1000, baseline.g_pu,marker="s",s=80,facecolors="none",
                  edgecolors="#281820",linewidths=1.2,zorder=5)
    trial.set(xlim=(-6,206),ylim=(-.7,118),yscale="symlog",
              xlabel="Fault duration [ms]",ylabel="Fault conductance at Bus 4 [pu]")
    trial.set_yscale("symlog", linthresh=1)
    trial.set(yticks=[0,1,2,5,10,20,40,100],title="(a) Duration and conductance")
    trial.set_yticklabels(["0","1","2","5","10","20","40","100"])
    trial.grid(alpha=.18)

    basin(ax,background)
    for g,color in zip((1,4,8,20,100),("#7797a4","#5879a2","#246d7a","#962644","#70598d")):
        path = grid[(grid["g_pu"]==g) & (grid.t_s>0)].sort_values("t_s")
        ax.plot([opened.theta_clear,*path.theta_clear],[opened.df_clear,*path.df_clear],
                lw=1.05,marker=".",ms=3,color=color,label=f"{g:g} pu",zorder=3)
    ax.scatter(baseline.theta_clear,baseline.df_clear,s=52,marker="s",facecolors="white",
               edgecolors="#962644",linewidths=1.25,zorder=5)
    ax.scatter(opened.theta_clear,opened.df_clear,s=35,marker="^",facecolors="#2c2c2c",
               edgecolors="white",linewidths=.4,zorder=4)
    ax.set(xlim=(-1.96,-.2),ylim=(-.33,.079),
           xlabel="Mean internal angle relative to Bus 6 [rad]",
           ylabel="Mean frequency deviation [Hz]",
           title="(b) Projected clearing states")
    ax.grid(alpha=.15)
    ax.legend(title="$G_f$ (selected values)",ncol=2,loc="lower left",fontsize=7.6,title_fontsize=7.6,framealpha=.97)
    handles = [Line2D([],[],ls="",marker="o",ms=4,color=categories["negative_running"],label="Negative rotation"),
               Line2D([],[],ls="",marker="s",ms=6,mfc="white",mec="#962644",label="Original 150 ms case"),
               Patch(facecolor=OUTCOMES["recovery"],label="Recovery section"),
               Patch(facecolor=OUTCOMES["negative_running"],label="Negative-running section"),
               Patch(facecolor=OUTCOMES["mixed"],edgecolor="#a3a39c",hatch="////",label="Mixed vertices")]
    if (grid.label=="recovery").any():
        handles.insert(0,Line2D([],[],ls="",marker="o",ms=4,color=categories["recovery"],label="Recovery"))
    fig.legend(handles=handles,ncol=3,loc="lower center",bbox_to_anchor=(.53,.038),
               fontsize=7.6,frameon=False,columnspacing=1.2)
    fig.text(.53,.016,"Case C · L7 opens as the shunt is cleared · 40 s screening and 1,000 s checks",
             ha="center",fontsize=8)
    output.mkdir(parents=True, exist_ok=True)
    for suffix in ("png","pdf"):
        fig.savefig(output / f"case_C_fault_0_to_200ms.{suffix}", dpi=350, bbox_inches="tight", pad_inches=.08)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, required=True, help="Case C duration/conductance trial CSV")
    parser.add_argument("--states", type=Path, required=True, help="Case C initial-state classification CSV")
    parser.add_argument("--output", type=Path, default=ROOT.parents[3] / "outputs/paper_figures/fault_basin")
    args = parser.parse_args()
    draw(args.grid, args.states, args.output)

if __name__ == "__main__":
    main()
