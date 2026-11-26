"""Export three stage-exact power snapshots from the saved GFM simulation."""
import argparse
from hashlib import sha256
import json
from numbers import Real
from pathlib import Path
import tomllib

import numpy as np
import pandas as pd

STAGES = ("pre", "fault", "post")


def select_observations(path, buses, config):
    fields = ["stage", "t_absolute_s", "t_post_s",
              *[f"b{bus}_{key}" for bus in buses for key in
                ("Ig_r_pu", "Ig_i_pu", "U_r_pu", "U_i_pu", "Pterminal_pu", "Qterminal_pu")]]
    # All three events lie in the first chunk. Keep reading only if a
    # differently sampled run has its first post-clearing record later.
    chunks = []
    for chunk in pd.read_csv(path, usecols=fields, chunksize=8192):
        chunks.append(chunk)
        if chunk.stage.eq("post").any():
            break
    data = pd.concat(chunks, ignore_index=True)
    chosen = {}
    for stage in STAGES:
        expected = config["fault_on"] if stage == "pre" else config["clearing"]
        subset = data[data.stage.eq(stage) & np.isclose(data.t_absolute_s, expected, rtol=0, atol=1e-10)]
        if len(subset) != 1:
            raise ValueError(f"Expected one {stage} sample at {expected} s, found {len(subset)}")
        chosen[stage] = subset.iloc[0]
    return chosen


def calculate(config, params, sample, stage):
    branches = params["branches"]
    machine_buses = params["gfm_buses"]
    slack, fault_bus, load_bus = (params[k] for k in ("slack_bus", "fault_bus", "load_bus"))
    non_slack = np.array([i for i in range(8) if i != slack-1])
    active = [stage != "post" or line not in params["opened_lines"]
              for line in range(1, len(branches)+1)]
    line_admittance = np.zeros((8,8), dtype=complex)
    for (a, b), (r, x), closed in zip(branches, config["lines"], active, strict=True):
        incidence = np.zeros(8)
        incidence[[a-1, b-1]] = (1, -1)
        if closed:
            line_admittance += np.outer(incidence, incidence) / complex(r, x)

    g_fault = config["fault_G"] if stage == "fault" else 0.
    y = line_admittance.copy()
    y[load_bus-1,load_bus-1] += complex(config["G"], config["B"])
    y[fault_bus-1,fault_bus-1] += g_fault
    injection = np.zeros(8, dtype=complex)
    for bus in machine_buses:
        injection[bus-1] = complex(sample[f"b{bus}_Ig_r_pu"], sample[f"b{bus}_Ig_i_pu"])
    voltage = np.ones(8, dtype=complex)
    voltage[non_slack] = np.linalg.solve(
        y[np.ix_(non_slack, non_slack)], injection[non_slack] - y[non_slack, slack-1])

    network_i = line_admittance @ voltage
    in_s = voltage * network_i.conj()
    expected_i = injection.copy()
    expected_i[load_bus-1] = -complex(config["G"], config["B"])*voltage[load_bus-1]
    expected_i[fault_bus-1] = -g_fault*voltage[fault_bus-1]
    expected_i[slack-1] = network_i[slack-1]

    line_rows = []
    branch_errors = []
    for line, ((a,b), (r,x), closed) in enumerate(zip(branches,config["lines"],active,strict=True),1):
        current = (voltage[a-1] - voltage[b-1])/complex(r,x) if closed else 0j
        s_i, s_j = voltage[a-1]*current.conjugate(), voltage[b-1]*(-current).conjugate()
        branch_errors.append(abs((s_i+s_j) - abs(current)**2 * complex(r,x)))
        line_rows.append(dict(stage=stage, line=line, from_bus=a, to_bus=b, active=closed,
                              P_i_pu=s_i.real, Q_i_pu=s_i.imag, P_j_pu=s_j.real, Q_j_pu=s_j.imag))
    branch_loss = sum(complex(r["P_i_pu"]+r["P_j_pu"], r["Q_i_pu"]+r["Q_j_pu"]) for r in line_rows)

    bus_rows = [dict(stage=stage,bus=i,V_pu=abs(v),angle_rad=np.angle(v),
                     P_injection_pu=s.real,Q_injection_pu=s.imag)
                for i,(v,s) in enumerate(zip(voltage,in_s),1)]
    errors = []
    for bus in machine_buses:
        saved_v = complex(sample[f"b{bus}_U_r_pu"], sample[f"b{bus}_U_i_pu"])
        saved_s = complex(sample[f"b{bus}_Pterminal_pu"], sample[f"b{bus}_Qterminal_pu"])
        errors.extend([abs(saved_v-voltage[bus-1]), abs(saved_s-in_s[bus-1])])
    audit = dict(max_observation_error=max(errors),max_current_balance_error=float(np.max(abs(network_i-expected_i))),
                 max_branch_power_balance_error=max(branch_errors),system_complex_balance_error=float(abs(sum(in_s)-branch_loss)))
    if max(audit.values()) > 1e-9:
        raise ValueError(f"Power balance or saved observation check failed for {stage}: {audit}")
    return line_rows, bus_rows, audit


def export(root, case, output):
    inputs = root/"inputs"
    cases = pd.read_csv(inputs/"cases.csv").set_index("case")
    row = cases.loc[case]
    config = tomllib.loads((inputs/row.config).read_text())
    study = tomllib.loads((inputs/"study.toml").read_text())
    params = study["network"]
    observations = root/"results"/case/"observations.csv.gz"
    selected = select_observations(observations, params["gfm_buses"],config)
    names = [f"b{bus}_{key}" for bus in params["gfm_buses"] for key in ("Ig_r_pu","Ig_i_pu")]
    switching_error = float(max(abs(selected["post"][names]-selected["fault"][names])))
    if switching_error > 1e-10:
        raise ValueError("Grid-side current must be continuous across clearing")
    lines, buses, audits = [],[],{}
    for stage, sample in selected.items():
        l,b,a = calculate(config,params,sample,stage)
        lines.extend(l)
        buses.extend(b)
        audits[stage] = a
    output.mkdir(exist_ok=True,parents=True)
    pd.DataFrame(lines).to_csv(output/"line_flows.csv",index=False)
    pd.DataFrame(buses).to_csv(output/"bus_flows.csv",index=False)
    control = {k:float(v) if isinstance(v,Real) else v for k,v in row[["control","mp","taup","H","D1","D2","omega_d"]].items() if pd.notna(v)}
    meta = dict(case=case, control=control, network=study["network"],
                events={key:config[key] for key in ("fault_on","clearing","fault_G","G","B")},
                samples={stage:float(s.t_absolute_s) for stage,s in selected.items()},
                observations=str(observations.relative_to(root)),
                observations_sha256=sha256(observations.read_bytes()).hexdigest(),
                max_grid_current_clearing_jump=switching_error, audit=audits)
    (output/"metadata.json").write_text(json.dumps(meta,indent=2)+"\n")
    print(json.dumps({**audits,"grid_current_jump":switching_error}, indent=2))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--case",default="C")
    parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[3] / "outputs/paper_figures/power_flow_data")
    args = parser.parse_args()
    export(args.repo,args.case,args.output)
