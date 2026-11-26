# GFMの時間応答

共通の横軸はシミュレーション開始からの時刻で、表示範囲は0–9.15 s。Bus 4での事故投入は1.00 s、事故除去とL7開放は1.15 s。灰色の帯が事故中を示す。

| 図 | ケース・量 |
|---|---|
| droop_phase_response | Bus 2、3、7の内部位相変化の算術平均を、Case A（τp = 0.02 s、実線）とCase B（τp = 1.00 s、破線）で比較。 |
| vsm_phase_response | VSMのC（H = 2.5 s、D₁ = 0）でのBus 2、3、7のGFM内部位相変化。 |
| vsm_phase_response_zoom | Cの位相変化を縦軸 −2.0〜0.5 rad で表示。横軸は 0–9.15 s。 |
| vsm_voltage_response | CのBus 1、2、3、7でのGFM端子電圧振幅 U。 |
| vsm_current_response | CのBus 1、2、3、7でのLCLフィルタ系統側電流振幅 Ig。 |

位相は各機の事故前初期値を引いた連続角変化 δᵢ(t)−δᵢ(0) をラジアンで表示する。Droopの平均は、この位相変化を各時刻で3機について平均したもの。電圧と電流の単位はpu。事故投入・除去時には同時刻の切替前後のレコードを両方残している。図は保存済み波形から作成した。

## 再作図

リポジトリのルートで `python studies/paper_figures/time_responses/plot_time_responses.py` を実行する。`outputs/paper_figures/time_responses/` に1段幅を想定した幅3.50 in（約89 mm）のベクターPDFと600 dpiのPNGを出力する。描画コードは `results/{A,B,C}/observations.csv.gz` から必要な列と時刻を読み込む。保存波形は作図時のコミット `0d316b3a664fe7f0baf3c9a385a50ee20a4a49b8` と照合済み。
