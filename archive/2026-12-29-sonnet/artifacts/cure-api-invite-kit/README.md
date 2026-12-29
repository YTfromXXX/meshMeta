# Cure-API 招待コードキット

| フォルダ | 中身 |
|---|---|
| `server/` | 招待コードの発行・検証サーバー(Python 標準ライブラリのみ)、複数コードの一括発行 `issue_test_codes.py`、メールアドレス作成 `make_email_aliases.py`、テスト25件 |
| `deploy/` | **VPSへの設置**(`setup_vps.sh`、常駐の設定、毎日のバックアップ)。手順は `docs/deploy_vps_cloudflare.ja.md` |
| `web/` | **ブラウザで試せるテストページ**(日本語・英語)。サーバーが `/` で配る(`--web-dir` で場所を変更可)。Cookieは使わない |
| `unity/` | Unity 側の呼び出しコード(`InviteClient.cs`)、同意画面の文言(`ConsentTexts.cs`)、UI のつなぎ例 |
| `docs/` | **メールアドレスの設計**(`email_aliases.ja.md`)、**VPS+Cloudflare Tunnelでの公開手順**(`deploy_vps_cloudflare.ja.md`)、テスト用招待コードの発行手順(`issuing_test_codes.ja.md`)、外部レビュー用の資料一式(`outreach/`: 送付文、デザインレビュー、分業と見積もり、質問集、1月15日以降の検討事項)、Unity シーン構成の手順書(`unity_scene_setup.ja.md`)、規約・プライバシーの雛形と公開前チェックリスト(`legal/`)、同意画面のプレビュー(`consent_preview.html`)、曲24本の仕分け(CSV)、作業の振り分け、IBM キャンペーン企画の下書き |
| `gift/` | 「幕間キャンディ」の案、見本画像(自作)、データ形式 |

## 動かし方(サーバー)
```bash
cd server
export CURE_PEPPER=$(python3 -c "import secrets;print(secrets.token_hex(32))")
export CURE_TOKEN_KEY=$(python3 -c "import secrets;print(secrets.token_hex(32))")
export CURE_ADMIN_KEY=$(python3 -c "import secrets;print(secrets.token_hex(24))")
python3 invite_server.py --port 8787
```
別のターミナルで、コードを1つ発行します(同じ環境変数が必要です)。
```bash
curl -s -X POST localhost:8787/admin/issue -H "X-Admin-Key: $CURE_ADMIN_KEY" \
  -H "Content-Type: application/json" -d '{"ttl_hours":72,"scope":"substory","age_gate":true}'
```
テストは `python3 -m unittest -v test_invite_server`(`server/` の中で実行)。

## 同意画面
- 文言の正本は `unity/ConsentTexts.cs` です。見た目の確認は `docs/consent_preview.html` をブラウザで開きます(`?adult=0` で年齢の行が消えます)。
- 文言の意味が変わるときは、`ConsentTexts.Version` と `server/invite_server.py` の `CONSENT_VERSION` を**同時に**上げてください。古いアプリは `consent_outdated` で止まります。
- 同意文は「アカウントはいつでも削除でき、削除するとサーバーのデータも消える」と約束しています。削除の入口は `unity/DeleteAccountButton.cs`(確認パネル付き)です。シーンに置いて `InviteClient` をつなぎ、削除後の遷移先 `entranceScene` を自分のシーン名に合わせてください。
- 規約とプライバシーの本文の**雛形**は `docs/legal/` にあります(【 】を埋め、専門家の確認を受けてから公開)。同意画面・本文・コードの食い違い確認は `docs/legal/CHECKLIST.md` を使います。

## API
| メソッド | パス | 内容 |
|---|---|---|
| POST | `/admin/issue` | コード発行(`X-Admin-Key` 必須) |
| POST | `/redeem` | コードをセッショントークンに交換(同意必須、1回限り) |
| GET | `/me` | トークンの確認。成功のたびに新しいトークンを返す(30日の延長式)。 |
| DELETE | `/me` | アカウント削除(同意文の「削除すると消えます」を実現する) |

## 守っていること
- コードは12文字の乱数。保存するのは HMAC だけで、コード本体は残りません。
- 1回限り・期限付き。失敗理由は一律「無効または期限切れ」。
- 同意(利用規約)が必須。分析への同意は任意で、既定はオフ。
- Cookie は発行も読み取りもしません。
- `/redeem` は IP ごとに1分10回まで。

## 本番にする前に
1. **HTTPS を前段に置く**(リバースプロキシ等)。このサーバー自体は HTTP です。プロキシの後ろでは `--trust-proxy` を付けて起動してください(付けないと、試行回数の制限が全員で共有されます)。また、`/admin/issue` はプロキシ側で、管理者のIPだけに限定してください。
2. 年齢確認は自己申告です。成人向け作品を扱うなら、外部の年齢確認サービスを使ってください。
3. レート制限はメモリ上で、複数台構成では共有されません。
4. トークンはクライアントの鍵ストア(Keystore / Keychain)に置いてください。
5. 曲・画像は、権利が確認できたものだけを配布物に入れてください。
