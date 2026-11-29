# 自動検査（QA-001）

PR を作る・更新するたびに GitHub Actions（`.github/workflows/qa.yml`）が `tests/run.py` を実行します。

- 外部の API（OneDrive・TomTom・Open-Meteo・気象庁・OSRM など）はすべて模擬応答です。実際の通信・APIキー・位置情報は使いません
- 結果の状態：PASS・FAIL・BLOCKED（実行できなかった・時間切れ）・SKIP・HUMAN_REQUIRED
- 必須の試験が FAIL・BLOCKED・SKIP なら CI は不合格です
- 結果は `qa-result.json`（Actions の Artifacts）と PR のコメントに出ます
- 直した不具合は、再発しないように試験を足します（例：`t25` は第039号の指摘の回帰試験）
- 本番配備では `scripts/strip_qa.py` で検査用の窓口（`/*QA:BEGIN*/`〜`/*QA:END*/`。`?qa=1` のときだけ有効）を取り除けることも検査します
- 端末での起動時の自動検査の証跡は OneDrive の `Apps/CockpitNav/qa/` に同じ形式で保存します（`docs/LOG_SPEC.md` の「自動検査の証跡」）
- `tests/fixtures/` は架空のデータです。実在の場所・走行履歴・認証情報・端末IDは入れないでください

手元で動かす：

```
npm i leaflet@1.9.4 maplibre-gl@4.7.1   # どこかのフォルダで
pip install playwright && python -m playwright install chromium
QA_NM=<そのフォルダ>/node_modules python3 tests/run.py
```
