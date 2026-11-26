# Case C（VSM）の電力フロー比較

`uhyogo-epa/GFM-deceleration` の README「System and GFM model」の系統図（`docs/figures/system.py`、コミット `82574a32e6e738a5dc28f16e6c62e881476e0b37`）を使用した。母線、各線路の配線、GFM 記号、負荷とコンデンサの位置を引き継いだ。下段の GFM モデルの拡大図を外し、時点ごとの電力フローを追加した。

各図で系統図を1回描き、その上に比較する2時点の数値を「前の時点 → 後の時点」と横に並べる。右側の値は太字。論文の両段幅を想定して、図幅を 7.10 in に設定した。図中には比較時点と符号の読み方を示し、ケース名は図のキャプションに記載する。

| 図 | 左の値 | 右の値 |
|---|---|---|
| `power_flow_pre_vs_fault` | 事故直前 (t=1.00^-) s | 事故除去直前 (t=1.15^-) s |
| `power_flow_pre_vs_post` | 事故直前 (t=1.00^-) s | 事故除去直後 (t=1.15^+) s |
| `power_flow_fault_vs_post` | 事故除去直前 (t=1.15^-) s | 事故除去直後 (t=1.15^+) s |

Case C の保存済み波形を使用した。除去直前と直後は同じ絶対時刻の別レコード。除去直前には Bus 4 の事故シャントが接続され、L7 は閉。除去直後にはシャントを取り除き、L7 を開放した。除去直後の図は事故後の動的状態に対する電力フローを示す。

### 数値と矢印

- P は有効電力、Q は無効電力。単位は pu。矢印は左の時点から右の時点への変化を表す。
- 線路の符号は、図で左から右または上から下を正とする。折れ曲がった配線では最も長い直線区間で向きを決める。線路には各時点の送り出し端の値を載せ、受電端の値は集計用CSVに収録する。Q が両端から供給される場合は正方向／負方向の順に `+値/−値` で示す。
- 各母線名の下には、母線電圧の大きさ（pu）と位相（°）を順に表示した。位相の基準は Bus 6。電圧は小数第3位、位相は小数第1位に丸めた。
- 除去直後の Bus 5–6 間の Q `+0.19/−0.81` は、Bus 6 から 0.19 pu、Bus 5 から 0.81 pu が同じ線路に入ることを表す。リアクタンスが吸収する無効電力は、両端からの供給を加えた約 1.00 pu。
- 機器の値は系統への注入を正とする。GFM の値は母線端子での値。
- 開放記号に対応する時点は `Open` と記した側。図は既定で小数第2位まで表示する。

### 再作図

リポジトリのルートで実行する。Python 3.11 以降とリポジトリの `requirements.txt` を使用する。保存波形から3時点の電力フローを抽出し、比較図を描く。

```bash
study=studies/paper_figures/power_flow
python "$study/power_flow_data.py"
python "$study/draw_power_flow.py"
python "$study/draw_power_flow.py" --output outputs/paper_figures/power_flow_q --quantity q
```

`--quantity` は `both`（既定）、`p`、`q`。このリポジトリの保存波形 `results/C/observations.csv.gz` は作図時の入力波形と SHA-256 が一致する。保存済み結果から再抽出する場合は次のコマンドを使う。

```bash
python "$study/power_flow_data.py" --case C --output outputs/paper_figures/power_flow_data
python "$study/draw_power_flow.py" --data outputs/paper_figures/power_flow_data
```

`power_flow_data.py` は保存波形から3時点を選び、系統アドミタンスと GFM の端子電流から母線電圧を再構成し、線路両端と母線の電力を計算する。保存済みの母線電圧・GFM 端子電力、母線の電流収支、線路ごとの複素電力収支、系統全体の複素電力収支を確認した。最大誤差は約 3.7×10⁻¹⁵ pu。除去をまたぐ GFM 端子電流の差はゼロ。検証値と入力波形の SHA-256 は `outputs/paper_figures/power_flow_data/metadata.json` に出力される。
