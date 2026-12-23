# detection-templates

`{{placeholder}}` 変数付きの検知ルールテンプレート — Sigma、Splunk SPL、Defender XDR KQL、Elastic EQL、Suricata、YARA。ルールを一度書けば、任意の指標セットや脅威レポート向けにレンダリングできます。

言語：[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

## 内容

| パス | 目的 |
| --- | --- |
| `dtpl/templates.json` | マニフェスト：テンプレート id、種類、パス、タイトル、宣言変数（必須/既定値） |
| `dtpl/templates/sigma/*.yml` | Sigma テンプレート（サービス ImagePath、Run キー、Defender 除外） |
| `dtpl/templates/splunk/*.spl` | Splunk 検索テンプレート |
| `dtpl/templates/defender_xdr/*.kql` | Defender XDR 高度なハンティング用テンプレート |
| `dtpl/templates/elastic_eql/*.eql` | Elastic EQL テンプレート |
| `dtpl/templates/suricata/*.rules` | Suricata ルールテンプレート |
| `dtpl/templates/yara/*.yar` | YARA ルールテンプレート |
| `dtpl/examples/silverfox.json` | SilverFox キャンペーン用のサンプル変数 |
| `dtpl/render.py`、`dtpl/cli.py` | レンダラー、検証器、CLI（`dtpl`） |
| `tests/test_render.py` | 22 件のテスト：レンダリング、マニフェスト検証、YAML/Suricata/YARA 出力、CLI |

## クイックスタート

```bash
python -m dtpl list
python -m dtpl show sigma.win_service_nonbin
python -m dtpl validate
python -m dtpl render sigma.win_service_nonbin --vars dtpl/examples/silverfox.json
python -m dtpl render suricata.dns_query_domain --var rule_msg=test --var domain=evil.test --var sid=7
python -m dtpl render-all --vars dtpl/examples/silverfox.json --out out
```

## 変数

- プレースホルダーは `{{name}}`（波括弧内にスペース可）。
- テンプレートが宣言していない変数は無視されるため、1 つの変数ファイルを全テンプレートで共有できます。`strict=True` で未知のキーをエラーにします。
- 必須変数が空の場合、変数名を示して失敗します。それ以外は既定値で埋められます。
- `validate` は、すべてのプレースホルダーが宣言済みか、必須変数が使われているか、必須変数に既定値がないか、id が一意か、ファイルが存在するかを検査します。

## テンプレート

| id | 種類 | レンダリング結果 |
| --- | --- | --- |
| `sigma.win_service_nonbin` | sigma | サービスキー配下で `.jpg`/`.tmp`/… で終わるレジストリ `ImagePath` |
| `sigma.win_run_key_value` | sigma | 指定名の Run/RunOnce 値 |
| `sigma.win_defender_exclusion` | sigma | イベント 4657、ObjectName に Defender 除外キーを含む |
| `splunk.win_run_key` | splunk | イメージパス断片を含む Run キーのレジストリ変更 |
| `defender_xdr.driver_hash` | defender-xdr | ドライバーの SHA-256 で `DeviceImageLoadEvents` を検索 |
| `elastic_eql.service_imagepath` | elastic-eql | サービスキー配下のレジストリ変更 |
| `suricata.dns_query_domain` | suricata | 指定ドメインで終わる DNS クエリ（`sid`/`rev` 付き） |
| `yara.sha256_match` | yara | `hash` モジュールで SHA-256 を照合する PE ファイル |

## 範囲

- テンプレートは汎用ロジックとプレースホルダーのみを含みます。サンプル値は SilverFox キャンペーンの公開指標です（被害者 IP やバイナリは含みません）。
- 同梱テンプレートの YARA/Sigma 出力は構文チェックのみです。本番適用前に自身の環境でルールを調整・検証してください。

## テスト

```bash
pip install pyyaml yara-python
python -m unittest discover -s tests -v
```

## ライセンス

Apache-2.0 — [LICENSE](LICENSE) を参照。
