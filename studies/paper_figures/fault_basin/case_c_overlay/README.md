# Case C の引き込み領域と復帰・負回転の軌道

使用モデルは GitHub `hashima0205/GFM-negative-rotation` のコミット `0d316b3a664fe7f0baf3c9a385a50ee20a4a49b8` に含まれる平均値モデル。事故発生は絶対時刻 1.0 s。Bus 4 の故障シャントを接続し、指定時間経過後にシャントを除去して L7（Bus 4–5）を開放する。各条件を同じ事故前平衡点から始め、同じ事故後モデルで事故除去後 1000 s まで積分する。

- `case_C_fault_duration.png` と `.pdf` は事故中コンダクタンス 20 pu で、事故継続時間を変えた2軌道。
- `case_C_fault_conductance.png` と `.pdf` は事故継続時間 0.50 s で、事故中コンダクタンスを変えた2軌道。
- 図の横軸と縦軸は Bus 2/3/7 の平均内部角（Bus 6 基準）と平均周波数偏差（60 Hz 基準）。破線は事故継続中、実線は事故除去後の最初の30秒のうち表示窓に入る部分。丸と四角は事故除去点。背景は前回の Case C の376点を同じ三角形分割で可視化し、軌道が見える縦軸範囲に拡大した。
- 背景の色は、事故後平衡点から内部角と周波数に対応する状態のみを変えた断面の試行結果。実際の事故除去時は電圧・電流や制御器内部状態も断面の値からずれる。図は状態空間上の軌道を同じ2座標に射影したもので、背景の色だけでは軌道の行き先を判定できない。
- `case_C_basin_points.csv` は描画に使用した376試行点。アーカイブの `rodas5p_trials.csv` の `turns*` は事故除去点を基準にした各機の回転数。 `strict=true` では Git の厳密設定（Rodas5P、相対許容誤差 10⁻¹⁰、絶対許容誤差 10⁻¹²、最大刻み 2.5 ms）を使用した。
- シミュレーションで各ケースの事故後 (Y) 行列、電圧写像、同一状態での RHS の一致を確認した。故障時間とコンダクタンスは、事故後の回路および VSM パラメータに影響しない。(G_f=0) pu はシャントなしで L7 開放のみを行う比較条件。

## 再現

図の再作成には、`case_C_basin_two_trajectories.zip` 内の軌道 CSV と背景点 CSV を使う。[再作図の手順](../../README.md#再作図)を参照。1000秒時点での分類は、同じアーカイブの `rodas5p_trials.csv` に収録している。

事故継続時間やコンダクタンスを変えて軌道を再計算する場合は、Julia 1.12.5 でリポジトリの依存関係をインストールし、リポジトリのルートから次のコマンドを実行する。ジョブファイルは比較アーカイブにある。

```sh
export OPENBLAS_NUM_THREADS=1
overlay=studies/paper_figures/fault_basin/case_c_overlay
archive=/path/to/case_C_basin_two_trajectories
output=outputs/paper_figures/fault_basin
julia --project=. -t 6 "$overlay/simulate.jl" "$archive/code/jobs_confirm.csv" "$output/recomputed"
python "$overlay/plot.py" \
  "$output/recomputed/trace_duration_0.500_20.0_strict.csv" \
  "$output/recomputed/trace_duration_0.150_20.0_strict.csv" \
  "$output/case_C_fault_duration" --states "$archive/case_C_basin_points.csv"
```

各ジョブの列は探索名、事故継続時間［s］、事故コンダクタンス［pu］、積分精度（`strict` または `standard`）、軌道出力（`trace` または `skip`）の順。コンダクタンス比較の負回転側は `trace_conductance_0.500_1.0_strict.csv` を使用する。

## 確認結果

- 20 pu 固定では 0.15 s と 0.47 s で Bus 2/3/7 が負回転し、0.48 s と 0.50 s で全機が復帰した。
- 0.50 s 固定では 1 pu と 3 pu で Bus 2/3/7 が負回転し、4 pu と 20 pu で全機が復帰した。
- 0.15 s 固定では、LSODA で 0–100 pu の追加17点を試し、いずれも Bus 2/3/7 が負回転した。20 pu の基準条件およびシャントなしの 0 pu 条件は Rodas5P による照合も収録。LSODA の探索結果に含まれる条件は離散的な試行点。
