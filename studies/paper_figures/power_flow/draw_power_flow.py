"""Place two time snapshots on the same single-line diagram."""
import argparse
from itertools import combinations
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.offsetbox import AnnotationBbox, HPacker, TextArea, VPacker
import numpy as np
import pandas as pd

from system_layout import PATHS, TOPOLOGY, network

INK = "#151515"
POWER_SIZE = 7.55
BUS_VALUE_SIZE = 6.7
LINE_BOXES = {
    1: (8.0,14.20,"center"), 2: (14.7,15.16,"center"),
    3: (19.48,12.78,"left"), 4: (19.87,6.62,"left"),
    5: (14.6,3.91,"center"), 6: (14.55,7.96,"center"),
    7: (14.65,13.45,"center"), 8: (10.04,8.05,"right"),
    9: (5.68,6.72,"center"), 10: (6.04,9.40,"center"),
    11: (14.60,9.60,"center"),
}
DEVICE_BOXES = {
    1:(2.7,11.53,"center"), 7:(1.55,6.22,"center"),
    2:(9.7,1.70,"center"), 3:(19.4,1.70,"center"),
    6:(19.05,16.92,"center"),
}
BUS_BOXES = {
    1:(5.,16.9,"center"), 4:(11.,16.9,"center"), 6:(21.15,16.92,"left"),
    7:(3.53,10.40,"right"), 8:(9.95,11.17,"center"), 5:(22.46,11.20,"center"),
    2:(7.72,5.49,"right"), 3:(21.55,5.24,"left"),
}
STAGE_LABELS = {
    "pre": ("Pre-fault","-"),
    "fault": ("Before clearing","-"),
    "post": ("After clearing","+"),
}
FILE_NAMES = {
    ("pre","fault"):"power_flow_pre_vs_fault",
    ("pre","post"):"power_flow_pre_vs_post",
    ("fault","post"):"power_flow_fault_vs_post",
}


def stage_stamp(stage, meta):
    label, side = STAGE_LABELS[stage]
    return rf"{label}  ($t={meta['samples'][stage]:.2f}^{{{side}}}$ s)"


def line_direction(line):
    """Return the sign of the i-to-j route on its longest straight segment."""
    segments = np.diff(np.asarray(PATHS[line]),axis=0)
    dx,dy = segments[np.argmax(np.linalg.norm(segments,axis=1))]
    return 1 if dx > 0 or dy < 0 else -1


def sending_values(row, line, kind, digits):
    if not row.active:
        return "Open"
    orientation = line_direction(line)
    threshold = .5 * 10**(-digits)
    values = []
    for side,direction in (("i",orientation),("j",-orientation)):
        power = row[f"{kind}_{side}_pu"]
        if power >= threshold:
            values.append(direction*power)
    # When Q is supplied at both ends, put the positive direction first.
    return "/".join(signed(value,digits) for value in sorted(values,reverse=True)) or signed(0,digits)


def signed(value, digits):
    if abs(value) < .5*10**(-digits):
        return f"{0:.{digits}f}"
    return f"{value:+.{digits}f}".replace("-","−")


def text_area(label, size=POWER_SIZE, *, weight="normal", style="normal"):
    return TextArea(label,textprops=dict(color=INK,fontsize=size,fontweight=weight,fontstyle=style))


def time_row(symbol, before, after, *, size=POWER_SIZE):
    values = [text_area(symbol,size),text_area(before,size),
              text_area("→",.87*size),
              text_area(after,size,weight="bold" if after!="Open" else "normal",
                        style="italic" if after=="Open" else "normal")]
    return HPacker(children=values,align="center",pad=0,sep=2.0)


def mark(ax, anchor_point, rows):
    x,y,side = anchor_point
    alignment = {"left":(0,1),"center":(.5,1),"right":(1,1)}
    value = VPacker(children=rows,align=side,pad=0,sep=.85)
    ax.add_artist(AnnotationBbox(value,(x,y),box_alignment=alignment[side],
                    frameon=True,pad=.06,bboxprops=dict(facecolor="white",edgecolor="none"),zorder=8))


def draw_lines(ax, tables, flow, digits):
    for line,ends in TOPOLOGY.items():
        entries = [table.loc[line] for table in tables]
        if any((entry.from_bus,entry.to_bus)!=ends for entry in entries):
            raise ValueError(f"Unexpected bus endpoints for line {line}")
        rows = [time_row(f"${kind}$",*(sending_values(entry,line,kind,digits) for entry in entries))
                for kind in ("P","Q") if flow in (kind.lower(),"both")]
        mark(ax,LINE_BOXES[line],rows)


def draw_devices(ax, tables, pair, meta, flow, digits):
    def device_row(bus, kind):
        values = [signed(table.loc[bus,f"{kind}_injection_pu"],digits) for table in tables]
        return time_row(f"${kind}$",*values)

    for bus,box in DEVICE_BOXES.items():
        rows = [device_row(bus,kind) for kind in ("P","Q") if flow in (kind.lower(),"both")]
        mark(ax,box,rows)
    load_bus = meta["network"]["load_bus"]
    fault_bus = meta["network"]["fault_bus"]
    devices = [(load_bus,"P",(22.3,8.02,"left")),
               (load_bus,"Q",(20.04,7.20,"left"))]
    if "fault" in pair and flow in ("p","both"):
        ax.text(12.35,11.55,"Fault shunt",color=INK,fontsize=6.8,ha="left",va="top")
        devices.append((fault_bus,"P",(12.35,11.01,"left")))
    for bus,kind,box in devices:
        if flow in (kind.lower(),"both"):
            mark(ax,box,[device_row(bus,kind)])


def draw_bus_voltages(ax, tables, slack_bus):
    for bus,box in BUS_BOXES.items():
        label = f"Bus {bus} (infinite bus)" if bus == slack_bus else f"Bus {bus}"
        volts = [f"{table.loc[bus,'V_pu']:.3f}" for table in tables]
        phases = [signed(np.degrees(table.loc[bus,'angle_rad']),1)+"°" for table in tables]
        rows = [text_area(label,7.2,weight="bold"),
                time_row(r"$|V|$",*volts,size=BUS_VALUE_SIZE),
                time_row(r"$\theta$",*phases,size=BUS_VALUE_SIZE)]
        mark(ax,box,rows)


def draw_pair(pair, line_table, bus_table, meta, flow, digits, output):
    plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix","pdf.fonttype":42})
    fig = plt.figure(figsize=(7.10,4.98),facecolor="white")
    ax = fig.add_axes([.012,.112,.978,.801])
    lines = [line_table[line_table.stage.eq(stage)].set_index("line") for stage in pair]
    buses = [bus_table[bus_table.stage.eq(stage)].set_index("bus") for stage in pair]
    opened = set().union(*(set(table.loc[~table.active].index) for table in lines))
    network(ax,meta,opened,show_fault=("fault" in pair),show_bus_labels=False)
    ax.set(xlim=(-.85,26.2),ylim=(.45,17.12))
    draw_lines(ax,lines,flow,digits)
    draw_devices(ax,buses,pair,meta,flow,digits)
    draw_bus_voltages(ax,buses,meta["network"]["slack_bus"])

    timeline = f"{stage_stamp(pair[0],meta)}   →   {stage_stamp(pair[1],meta)}"
    fig.text(.5,.958,timeline,fontsize=9.6,color=INK,ha="center",va="center")
    fig.text(.04,.069,r"$P$, $Q$ and $|V|$ in pu. $\theta$ is relative to Bus 6. Arrows indicate time order.",
             fontsize=7.2,color=INK)
    fig.text(.04,.042,r"Positive line flow is left to right or top to bottom. A slash denotes $Q$ supplied at both ends.",
             fontsize=7.2,color=INK)
    footer = "Device injection is positive."
    if opened:
        footer += " Open identifies the disconnected stage."
    fig.text(.04,.015,footer,fontsize=7.2,color=INK)

    for suffix in ("png","pdf"):
        fig.savefig(output/f"{FILE_NAMES[pair]}.{suffix}",dpi=350,facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    parser.add_argument("--data", type=Path, default=here.parents[2] / "outputs/paper_figures/power_flow_data")
    parser.add_argument("--output", type=Path, default=here.parents[2] / "outputs/paper_figures/power_flow")
    parser.add_argument("--quantity",choices=("p","q","both"),default="both")
    parser.add_argument("--digits",type=int,choices=(2,3),default=2)
    args = parser.parse_args()
    lines = pd.read_csv(args.data/"line_flows.csv")
    buses = pd.read_csv(args.data/"bus_flows.csv")
    meta = json.loads((args.data/"metadata.json").read_text())
    args.output.mkdir(parents=True,exist_ok=True)
    for pair in combinations(STAGE_LABELS,2):
        draw_pair(pair,lines,buses,meta,args.quantity,args.digits,args.output)


if __name__=="__main__":
    main()
