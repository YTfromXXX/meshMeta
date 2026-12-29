# テスト用招待コードの発行手順

先生方への送付文にある「テスト用の招待コードで入場を試してください(1月14日まで)」を実現するための手順です。**方ごとに別々のコードを1つずつ**発行して配ります(1回限りのため、同じコードを複数人に送ると、最初の1人しか入れません)。

## 0. 先に確認すること(これが無いと、送付文の依頼2が成り立ちません)
| 必要なもの | 状態 |
|---|---|
| インターネットから HTTPS で届く招待コードサーバー | **未用意**(今は、あなたの手元でしか動きません)。手順は第1章 |
| テスターが**入場を試せる場所** | **用意済み**: `web/` のテストページ(日本語・英語)。サーバーが `https://(あなたのドメイン)/` で配ります。スマホのブラウザでも試せます |

サーバーを公開できれば、先生方はブラウザだけで試せます(Unityのアプリは不要です)。**公開前にコードだけ配っても、先生方は何も試せません。**

## 1. サーバーを公開する
> **Cloudflare(Tunnel)を使うなら、`deploy_vps_cloudflare.ja.md` の手順に従ってください。**管理APIの保護は、そちらの「Access+ホスト名の制限」が、この章のIP制限より、移動の多い運用に向いています。以下は、Cloudflareを使わない場合の代替(Caddyの例)で、実際には動かして確認していません。

### 1-1. 鍵を作って、ファイルに置く
```bash
mkdir -p /etc/cure-invite && chmod 700 /etc/cure-invite
cat > /etc/cure-invite/env <<EOF
CURE_PEPPER=$(python3 -c "import secrets;print(secrets.token_hex(32))")
CURE_TOKEN_KEY=$(python3 -c "import secrets;print(secrets.token_hex(32))")
CURE_ADMIN_KEY=$(python3 -c "import secrets;print(secrets.token_hex(24))")
EOF
chmod 600 /etc/cure-invite/env
```
- この3つは**チャットやメールに貼らない**でください。
- `CURE_PEPPER` を後から変えると、未使用のコードが全部無効になります。`CURE_TOKEN_KEY` を変えると、全員がログアウトされます。**テスト期間中は変えない**でください。

### 1-2. 起動(プロキシの後ろでは `--trust-proxy` を付ける)
```bash
set -a; . /etc/cure-invite/env; set +a
python3 server/invite_server.py --host 127.0.0.1 --port 8787 --db /var/lib/cure-invite/invites.sqlite3 --trust-proxy
```
常駐させるときは、サービス管理の仕組み(systemd など)に、この環境ファイルを読み込ませます。

### 1-3. HTTPS と、管理APIの制限(Caddy の例)
`203.0.113.10` を、あなたが発行作業をするときのIPアドレスに置き換えます。
```
invite.example.com {
    @admin_blocked {
        path /admin/*
        not remote_ip 203.0.113.10
    }
    handle @admin_blocked {
        respond 403
    }
    handle {
        reverse_proxy 127.0.0.1:8787
    }
}
```
- これで、`/admin/issue`(コードの発行)は、あなたのIPからしか届かなくなります。
- 起動後、スマホ回線など**別のIPから** `https://invite.example.com/admin/issue` を開いて、403になることを確認してください。
- 外から `https://invite.example.com/health` が `{"ok": true}` を返すことを確認します。

### 1-4. バックアップ
`invites.sqlite3` を、テスト期間中は毎日コピーしておきます(消えると、発行済みのコードが全部無効になります)。

## 2. コードを発行する
発行する端末で、管理用の鍵を環境に入れてから実行します(鍵は、画面や履歴に残らない方法で入れてください)。

```bash
cd server
export CURE_ADMIN_KEY=【サーバーに設定した管理用の鍵】
python3 issue_test_codes.py --base-url https://invite.example.com \
  --count 8 --until 2027-01-14T23:59:00+09:00 --out issued_codes_2026-12.csv
```
Cloudflare Access の後ろの管理用ホスト名を使うときは、`--base-url https://admin.cure-api.com` にし、`CF_ACCESS_CLIENT_ID` と `CF_ACCESS_CLIENT_SECRET`(サービストークン)も環境に入れます。
| 指定 | 意味 |
|---|---|
| `--count 8` | 8本発行(ラベルは `reviewer-01` 〜 `reviewer-08`)。人数に合わせます |
| `--labels a,b,c` | ラベルを自分で決めたいとき(`--count` の代わり) |
| `--until` | 期限。**時差つき**で書きます(`+09:00` = 日本時間)。サーバーが許すのは最長30日です |
| `--age-gate` | 年齢の申告を必須にする(成人向けを試してもらうときだけ) |
| `--out` | 出力先。**既存のファイルは上書きしません** |

- 画面には、**コードは表示されません**。CSVにだけ書かれます(画面録画や履歴に残さないため)。
- CSVに入るのは、`reviewer-01` のようなラベルとコードです。**先生方のお名前は入れません。**だれにどのラベルを渡したかは、手元のメモに書いておくか、記録しないか、どちらかにしてください(感想を匿名で扱うため)。
- 失敗した場合は、何件発行できたかが表示されます。0件なら、ファイルは残りません。
- Windows では、ファイルの読み取り権限を、このスクリプトでは制限できません。**自分しか開けないフォルダ**に置いてください。

## 3. 配る
1. 1通のメールに、**コード1つだけ**を書きます(複数人に同じメールを送らない)。
2. 本文は `outreach/message_to_reviewers.md` を使い、末尾に次を足します。
   ```text
   試すページ: https://invite.example.com/ (英語表示: https://invite.example.com/?lang=en)
   テスト用の招待コード: CURE-XXXX-XXXX-XXXX(1回限り・1月14日まで)
   ```
   `invite.example.com` は、あなたのドメインに置き換えます。ページは、ブラウザの言語に合わせて日本語か英語で開き、右上のボタンで切り替えられます。成人向けを試してもらう場合は、`?adult=1` を付け、コードは `--age-gate` で発行します。
3. 宛先を複数にする場合は、BCC にします。ただし、コードが違うので、**実際は1通ずつ**送るのが基本です。
4. 配ったら、CSVを安全な場所に移し、**使わなくなったら削除**します。

## 4. 進み具合を見る
サーバーの機械で、発行数と使用数を数えます(**だれが使ったかは分かりません**。感想を匿名にするための設計です)。
```bash
python3 -c "import sqlite3;print(sqlite3.connect('/var/lib/cure-invite/invites.sqlite3').execute('SELECT COUNT(*), SUM(used_at IS NOT NULL) FROM invites').fetchone())"
```
結果は `(発行数, 使用数)` の形で出ます。使用数が増えないときは、先生方に、アプリを試せる状態かを確認してください。

## 5. 期限が過ぎたら
1. 未使用のコードは、期限で自動的に使えなくなります(削除は不要です)。
2. 参加者が「削除したい」と言ったときは、アプリの削除ボタン(`DELETE /me`)、または窓口で対応します。
3. テストが終わったら、
   - テスト用のアカウントを、まとめて消すかを決める(本番のデータと分けておくと、まとめて消せます)。
   - `CURE_ADMIN_KEY` を、使い終わったら**入れ替える**。
   - 発行したCSVを、削除する。

## 6. やってはいけないこと
- コードを、SNSや公開の場に貼る
- 管理用の鍵(`CURE_ADMIN_KEY`)を、プロキシの制限なしで、インターネットに公開する
- 同じコードを、複数の人に送る
- 本番のデータと、テストのデータを、同じデータベースに混ぜる
- 参加者の名前と、入場した記録を、結びつける

## 7. うまくいかないとき
| 症状 | 原因と対処 |
|---|---|
| 発行時に `server answered 401` | 管理用の鍵が違う。サーバーに設定した鍵を入れ直す |
| 発行時に `server answered 403` | プロキシの制限。あなたのIPが許可されていない |
| 発行時に `could not reach the server` | URL、HTTPS、サーバーの起動を確認する |
| 先生方が「コードが無効」と言う | 使用済み、期限切れ、打ち間違い(0とO、1とIは、コードに使われていません)のどれか。1通ずつ別のコードだったか確認する |
| 多くの人が「試行が多すぎます」(429) | `--trust-proxy` を付け忘れている可能性。付けないと、全員で1分10回を共有します |
