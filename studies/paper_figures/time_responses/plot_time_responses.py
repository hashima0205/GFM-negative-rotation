"""Redraw the paper figures from the GFM simulation observations stored in the repository."""
import argparse
import tomllib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, MultipleLocator
import pandas as pd


# Colors are supplemented by marker shapes and line styles in all figures.
BUS_STYLES = {
    1: ("#202020", "o", "-"),
    2: ("#005d91", "s", "--"),
    3: ("#9c4300", "^", ":"),
    7: ("#00634c", "D", "-."),
}
FAULT_FILL = "#e6e6e6"
FIGURE_SIZE = (3.50, 2.27)
PHASE_LABEL = r"Internal angle change, $\delta_i(t)-\delta_i(0)$ (rad)"
BUSES = (1, 2, 3, 7)
REMOTE_BUSES = (2, 3, 7)


def setup_axes(ax, case):
    start, end = case["fault_on"], case["clearing"]
    ax.axvspan(start, end, color=FAULT_FILL, linewidth=0, zorder=0)
    for time in (start, end):
        ax.axvline(time, color="#737373", linewidth=.55, linestyle=":", zorder=1)
    ax.set_xlim(0, case["plot_stop"])
    ax.set_xlabel(r"Time, $t$ (s)")
    ax.xaxis.set_major_locator(MultipleLocator(2))
    ax.xaxis.set_minor_locator(MultipleLocator(1))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.grid(axis="y", color="#dadada", linewidth=.40)
    ax.set_axisbelow(True)


def plot_traces(ax, data, field, buses):
    time = data["t_absolute_s"]
    for bus_index, bus in enumerate(buses):
        color, marker, bus_style = BUS_STYLES[bus]
        values = data[f"b{bus}_{field}"]
        if field == "delta_rad":
            values = values - values.iloc[0]

        # Use staggered saved samples so the bus markers remain visible on closely spaced traces.
        first_marker = 1.70 + .20 * bus_index
        marker_times = [first_marker + 1.61 * step for step in range(5)]
        marker_indices = time.searchsorted(marker_times)
        marker_indices = marker_indices[marker_indices < len(time)].tolist()
        ax.plot(
            time, values, color=color, linestyle=bus_style,
            linewidth=.95, marker=marker, markersize=3.1, markeredgewidth=.65,
            markerfacecolor="white",
            markevery=marker_indices, label=f"Bus {bus}", zorder=3,
        )


def save_figure(fig, output, name):
    fig.subplots_adjust(left=.175, right=.982, bottom=.18, top=.95)
    fig.savefig(output / f"{name}.pdf", facecolor="white")
    fig.savefig(output / f"{name}.png", dpi=600, facecolor="white")
    plt.close(fig)


def draw_droop_phase(data, events, output):
    fig, ax = plt.subplots(figsize=FIGURE_SIZE)
    setup_axes(ax, events)
    ax.set_ylabel(r"Mean internal angle change, $\overline{\Delta\delta}$ (rad)")

    columns = [f"b{bus}_delta_rad" for bus in REMOTE_BUSES]
    for case, color, style in (("A", "#202020", "-"), ("B", "#005d91", "--")):
        observations = data[case]
        phase = observations[columns]
        mean_change = (phase - phase.iloc[0]).mean(axis=1)
        ax.plot(
            observations["t_absolute_s"], mean_change, color=color,
            linestyle=style, linewidth=1.15, label=f"Case {case}", zorder=3,
        )

    ax.legend(loc="lower left", bbox_to_anchor=(.16, 0), frameon=False, handlelength=2.6)
    save_figure(fig, output, "droop_phase_response")


def read_observations(path, plot_stop):
    columns = ["t_absolute_s", *(
        f"b{bus}_{field}" for field in ("delta_rad", "U_pu", "Ig_pu") for bus in BUSES
    )]
    chunks = []
    for chunk in pd.read_csv(path, usecols=columns, chunksize=2048, float_precision="round_trip"):
        chunks.append(chunk.loc[chunk.t_absolute_s <= plot_stop])
        if chunk.t_absolute_s.iloc[-1] > plot_stop:
            break
    return pd.concat(chunks, ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    repo = here.parents[2]
    parser.add_argument("--output", type=Path, default=here.parents[2] / "outputs/paper_figures/time_responses")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    config = tomllib.loads((repo / "inputs/common.toml").read_text())
    events = {
        "fault_on": config["fault_on"],
        "clearing": config["clearing"],
        "plot_stop": round(config["clearing"] + 8, 12),
    }
    data = {
        case: read_observations(repo / f"results/{case}/observations.csv.gz", events["plot_stop"])
        for case in ("A", "B", "C")
    }

    plt.rcParams.update({
        "font.family": "STIXGeneral",
        "mathtext.fontset": "stix",
        "font.size": 8,
        "axes.labelsize": 8.5,
        "legend.fontsize": 7.5,
        "pdf.fonttype": 42,
        "axes.linewidth": .65,
        "axes.labelpad": 3,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.major.width": .65,
        "ytick.major.width": .65,
        "xtick.major.size": 3,
        "ytick.major.size": 3,
        "xtick.minor.width": .50,
        "xtick.minor.size": 1.6,
        "xtick.major.pad": 2.8,
        "ytick.major.pad": 2.8,
    })
    draw_droop_phase(data, events, args.output)

    for field, label, name, plotted_buses, legend_location, y_limits in (
        ("delta_rad", PHASE_LABEL, "vsm_phase_response", REMOTE_BUSES, "lower left", None),
        ("delta_rad", PHASE_LABEL, "vsm_phase_response_zoom", REMOTE_BUSES, "upper right", (-2.0, .5)),
        ("U_pu", r"Terminal voltage, $|U_i|$ (pu)", "vsm_voltage_response", BUSES, "upper right", None),
        ("Ig_pu", r"Grid-side current, $|I_{g,i}|$ (pu)", "vsm_current_response", BUSES, "upper center", None),
    ):
        fig, ax = plt.subplots(figsize=FIGURE_SIZE)
        setup_axes(ax, events)
        plot_traces(ax, data["C"], field, plotted_buses)
        ax.set_ylabel(label)
        if y_limits is not None:
            ax.set_ylim(*y_limits)
            ax.yaxis.set_major_locator(MultipleLocator(.5))
        legend_anchor = (.16, 0) if legend_location == "lower left" else None
        ax.legend(loc=legend_location, bbox_to_anchor=legend_anchor,
                  ncol=len(REMOTE_BUSES) if field == "delta_rad" else 2,
                  frameon=False, handlelength=2.2, handletextpad=.42, columnspacing=.95)
        save_figure(fig, args.output, name)


if __name__ == "__main__":
    main()
