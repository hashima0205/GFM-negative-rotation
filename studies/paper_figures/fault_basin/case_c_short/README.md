# Case C の短時間事故探索

平均値モデルは `hashima0205/GFM-negative-rotation` のコミット `0d316b3a664fe7f0baf3c9a385a50ee20a4a49b8` を使用した。すべての試行を同じ事故前平衡点から開始した。シャントを除去し L7（Bus 4–5）を開放した状態を全試行の共通の事故後回路とした。回路、負荷、制御パラメータは Git の Case C の設定を使用した。

- `grid.csv` は Bus 4 の純コンダクタンス事故の主探索。0 s（事故シャントなしで L7 開放のみ）および 5〜200 ms の21点と、0〜100 pu の17点の組を計算した。正時間では L7 をシャント除去と同時に開放した。全点を少なくとも事故除去後40秒まで積分した。そのうち、先行バッチと、それ以外の 100〜200 ms の代表条件を1000秒まで確認した。個別の判定時間は各行の `horizon_s` に記録した。
- 各 CSV の `early_trip_s` は事故発生から L7 開放までの時間。`t_s` は事故発生からシャント除去までの時間。`mean_turns` はシャント除去後の Bus 2/3/7 の平均回転数。`label` と各機のラベルは Git の分類関数を記録した。40秒の判定で `unresolved` となった試行は、判定未確定を表す。
- 図の右は前回と同じ Case C の事故後初期値断面に対する射影。線は同じコンダクタンスの事故除去点を事故継続時間順に結ぶ。色付き背景は376試行点の1000秒判定に基づく。事故除去点の隠れた状態は背景を計算した断面と一般に異なる。

LSODA（相対許容誤差 10⁻⁹、絶対許容誤差 10⁻¹¹、最大刻み 5 ms）で積分し、0.2秒間隔でラベルを計算した。以前の 150 ms・20 pu と L7 開放のみの結果は、同じ入力での Rodas5P の判定と一致する。図中の点は有限個の試行であり、連続パラメータ範囲の網羅的な分類は与えない。


## 再現

再作図には `case_C_short_fault_search.zip` の `grid.csv` と `case_C_basin_two_trajectories.zip` の `case_C_basin_points.csv` を使用する。[再作図の手順](../../README.md#再作図)を参照。

試行を再計算する場合は、`liblsoda` のコミット `16e49b428482e2efb552b0b4816a8ff8221e7efe` のソースを用意し、積分用ライブラリをビルドする。

```sh
export OPENBLAS_NUM_THREADS=1
study=studies/paper_figures/fault_basin
short="$study/case_c_short"
archive=/path/to/case_C_short_fault_search
output=outputs/paper_figures/fault_basin
bash "$study/basin_refinement/build.sh" /path/to/liblsoda
julia --project=. -t 8 "$short/run.jl" "$archive/code/case_c_short/jobs_grid.csv" "$output/grid_40s.csv" 40
julia --project=. -t 8 "$short/run.jl" "$archive/code/case_c_short/jobs_grid_extended.csv" "$output/grid_extended_1000s.csv" 1000
```

Julia は 1.12.5。末尾の引数で事故除去後の積分時間を指定する。再作図に使う `grid.csv` では、条件ごとの採用結果と判定時間を `horizon_s` に記録した。
