# 論文用の追加図と再現コード

各図を PNG とベクター PDF で収録。以下のコマンドはリポジトリのルートで実行する。保存済みデータからの再作図には Python 3.11 以降を使用する。

| 図 | PNG / PDF | 再現手順とコード |
|---|---|---|
| Case C の電力フロー3比較 | [事故直前と除去直前](power_flow/figures/power_flow_pre_vs_fault.png) / [PDF](power_flow/figures/power_flow_pre_vs_fault.pdf) · [事故直前と除去直後](power_flow/figures/power_flow_pre_vs_post.png) / [PDF](power_flow/figures/power_flow_pre_vs_post.pdf) · [除去直前と直後](power_flow/figures/power_flow_fault_vs_post.png) / [PDF](power_flow/figures/power_flow_fault_vs_post.pdf) | [電力フロー](power_flow/README.md) |
| Case C の引き込み領域に重ねた復帰・負回転の軌道 | [事故時間の比較](fault_basin/case_c_overlay/figures/case_C_fault_duration.png) / [PDF](fault_basin/case_c_overlay/figures/case_C_fault_duration.pdf) · [事故コンダクタンスの比較](fault_basin/case_c_overlay/figures/case_C_fault_conductance.png) / [PDF](fault_basin/case_c_overlay/figures/case_C_fault_conductance.pdf) | [軌道比較](fault_basin/case_c_overlay/README.md) |
| Case C の短時間事故探索 | [0–200 ms](fault_basin/case_c_short/figures/case_C_fault_0_to_200ms.png) / [PDF](fault_basin/case_c_short/figures/case_C_fault_0_to_200ms.pdf) | [短時間事故探索](fault_basin/case_c_short/README.md) |
| Droop・VSM の位相、VSM の電圧・電流の時間応答 | [Droop 位相](time_responses/figures/droop_phase_response.png) / [PDF](time_responses/figures/droop_phase_response.pdf) · [VSM 位相](time_responses/figures/vsm_phase_response.png) / [PDF](time_responses/figures/vsm_phase_response.pdf) · [位相拡大](time_responses/figures/vsm_phase_response_zoom.png) / [PDF](time_responses/figures/vsm_phase_response_zoom.pdf) · [端子電圧](time_responses/figures/vsm_voltage_response.png) / [PDF](time_responses/figures/vsm_voltage_response.pdf) · [系統側電流](time_responses/figures/vsm_current_response.png) / [PDF](time_responses/figures/vsm_current_response.pdf) | [時間応答](time_responses/README.md) |

## 再作図

電力フローと時間応答は、リポジトリにある `results/A/`、`results/B/`、`results/C/` の保存波形から再作図できる。

```bash
study=studies/paper_figures
python -m pip install -r requirements.txt
python "$study/power_flow/power_flow_data.py"
python "$study/power_flow/draw_power_flow.py"
python "$study/time_responses/plot_time_responses.py"
```

引き込み領域の背景点と短時間探索の分類表には、作図時の比較アーカイブを使う。`case_C_basin_two_trajectories.zip` と `case_C_short_fault_search.zip` を展開して、下の変数に展開先を指定する。

```bash
python -m pip install -r "$study/fault_basin/requirements.txt"
overlay_data=/path/to/case_C_basin_two_trajectories
short_data=/path/to/case_C_short_fault_search
overlay="$study/fault_basin/case_c_overlay"
output=outputs/paper_figures/fault_basin
states="$overlay_data/case_C_basin_points.csv"
recover="$overlay_data/trajectories/trace_duration_0.500_20.0_strict.csv"
python "$overlay/plot.py" "$recover" "$overlay_data/trajectories/trace_duration_0.150_20.0_strict.csv" "$output/case_C_fault_duration" --states "$states"
python "$overlay/plot.py" "$recover" "$overlay_data/trajectories/trace_conductance_0.500_1.0_strict.csv" "$output/case_C_fault_conductance" --states "$states"
python "$study/fault_basin/case_c_short/draw.py" --grid "$short_data/grid.csv" --states "$states"
```

再作図したファイルは `outputs/paper_figures/` に出力する。事故条件を変えて再計算するコマンドは、[軌道比較](fault_basin/case_c_overlay/README.md)と[短時間事故探索](fault_basin/case_c_short/README.md)を参照。
