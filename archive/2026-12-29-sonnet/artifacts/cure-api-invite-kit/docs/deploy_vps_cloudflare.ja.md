# 小さなVPS + Cloudflare Tunnel で公開する手順

先生方が使う `https://invite.cure-api.com/` を、実際に公開するまでの手順です。

```
テスターのブラウザ ──HTTPS──> Cloudflare ──Tunnel(VPSから外向き)──> VPSの 127.0.0.1:8787(招待コードサーバー)
あなたのPC ──(Access+管理鍵)──> admin.cure-api.com ─────────────────────┘
```
- VPSは、**外から入れる入口(ポート)を、SSH以外に持ちません**。
- 招待コードサーバーは、VPSの内側(127.0.0.1)でだけ待ち受けます。

## 0. 確認できていること / いないこと
| 内容 | 状態 |
|---|---|
| サーバー、発行スクリプト(22件の自動テスト) | 確認済み |
| 設置スクリプト `deploy/setup_vps.sh` | **テストモードで確認済み**: ファイルの配置と権限、鍵の自動生成(root専用)、再実行で鍵が変わらないこと、設置したコピーでのサーバー起動 |
| 管理APIのホスト制限、CF-Connecting-IP、バックアップ | 確認済み(ローカルで) |
| 発行スクリプトが、Accessのサービストークンを付けて送ること | 確認済み(試験用の受け側で) |
| **実際のVPS、systemd(常駐)、cloudflared、Cloudflare Access** | **未確認**。ユニットファイルの書式を読み込んだだけで、実機では動かしていません。第4〜6章の画面の名称は、私の理解に基づくもので、変わっている場合があります |
| Cloudflareが付けるCookie | **未確認**(第7章で必ず確認してください) |

## 1. VPSを選ぶ
| 項目 | 目安 |
|---|---|
| 性能 | 1 vCPU / 1 GB メモリ / 20 GB ディスク。このサーバーには十分です |
| OS | Ubuntu 22.04 または 24.04(LTS) |
| 必須の機能 | SSH鍵でのログイン、**スナップショット(バックアップ)**、時間課金 |
| 場所 | どこでも動きます。通信はCloudflareの近くの拠点に入るため、利用者に近い場所を選ぶ必要は強くありません。**ロンドンとラホールの方の体感速度は、テストの結果で見ます** |
- 契約の名義、支払い、利用規約は、あなた自身で確認してください。

### Vultrの「Server Settings」画面での選び方
| 項目 | 選ぶもの |
|---|---|
| **SSH Keys** | 先に、自分の**公開鍵**を、Vultrのアカウントの「SSH Keys」に登録して、ここで選ぶ。鍵が無ければ、自分のPCで作る(下の囲み)。**秘密鍵は、誰にも渡さず、画面にも貼らない** |
| **Startup Script** | **空のまま**。初回起動時にrootで自動実行される仕組みで、間違いに気づきにくいため、設置は手動の第3章で行う |
| **Firewall Group** | 先に、Vultrの「Firewall」で、**受信はSSH(22)だけ**を許可するグループを作って選ぶ。80/443は開けない(トンネルは外向きの接続)。**移動中のあなたが、海外からSSHで入れなくなる**ので、SSHの許可元は、当面「どこからでも」にして、鍵だけで守る(パスワードログインは第2章で止める) |
| **Server Hostname / Label** | 例: ホスト名 `invite-1`、ラベル `qure-invite`。個人名や、秘密の情報を入れない |
| **Instance Connectivity** | **Instance(s) with Public IP** のまま。**Public IPv4 はオン**、**IPv6 は、最初はオフ**(ルールの管理を単純にするため) |
| **VPC Network** | **オフ**(サーバーが1台なので不要) |
| 画面の下にある自動バックアップなど | 最初は**オフ**(追加料金になることが多い。毎日のデータのバックアップは、設置スクリプトが行う)。次の画面を、見せてもらえれば確認します |

自分のPCで鍵を作る場合(**公開鍵だけ**を表示して、Vultrの画面に貼る):
```bash
ssh-keygen -t ed25519 -C "vultr-invite"
cat ~/.ssh/id_ed25519.pub        # Windows(PowerShell): Get-Content $env:USERPROFILE\.ssh\id_ed25519.pub
```
- 鍵のパスフレーズを設定し、**秘密鍵のファイル(`id_ed25519`)は、海外へ持っていくPCに入っていることを確認**してください。

### 作成直後の確認(Vultrの画面で)
| 見るところ | 確認すること |
|---|---|
| **OS** | 「Ubuntu 26.10」のような**中間版**は、サポート期間が短い(約9か月)と理解しています。**2年目まで使うなら、LTS(長期サポート版。Ubuntu 26.04 LTS、または24.04 LTS)に入れ直す**のが安全です。**作成直後で、中身が空の今が、一番簡単**です(Vultrの当該サーバーの「Settings」にある、OSの入れ替え)。画面の名称は、変わる場合があります |
| **場所** | 「New Jersey」(米国)なら、プライバシーポリシーの**第7項「外国にある第三者への提供」**に、米国と書く必要があります |
| **Password** | 画面に、rootのパスワードが表示されます。**使いません**(SSH鍵だけでログインします)。**他人に見せず、チャットにも貼らない**でください。第2章で、パスワードでのログインを止めます |
| **Firewall** | 「Settings」で、受信がSSH(22)だけのグループが付いているか確認する(付いていなければ、すぐに付ける) |
| **IPアドレス** | 秘密の値ではありませんが、公開の場には書かない(DNSにも出しません) |

**鍵でログインできるかの確認と、一般ユーザーを作る近道**(Vultrの画面で、SSH鍵を選んで作った場合):
```bash
ssh root@【VPSのIP】     # 初回は、接続先の指紋の確認が出る。「yes」で進める。パスワードは入れない
# ---- 以下は、VPSの中 ----
adduser deploy && usermod -aG sudo deploy
install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
cp /root/.ssh/authorized_keys /home/deploy/.ssh/authorized_keys
chown deploy:deploy /home/deploy/.ssh/authorized_keys && chmod 600 /home/deploy/.ssh/authorized_keys
```
- `adduser` で聞かれるパスワードは、`sudo` を使うときの、長いものにします。
- **別の端末で `ssh deploy@【VPSのIP】` が通ることを確認してから**、次の第2章で、パスワードとrootでのログインを止めます。
- 鍵でrootに入れない場合は、Vultrの「View Console」(画面からの接続)で入り、鍵を登録するか、入れ替えをやり直します。

## 2. 最初の安全設定(VPSで)
**SSHの接続を、もう1つ開いたまま**作業してください(設定を間違えて締め出されるのを防ぐため)。
```bash
# rootで直接作業しない。一般ユーザーを作る
adduser deploy && usermod -aG sudo deploy
# 自分のPCから、公開鍵を置く
ssh-copy-id deploy@【VPSのIP】
```
別の端末で、`ssh deploy@【VPSのIP】` が**鍵でログインできる**ことを確認してから、パスワードでのログインを止めます。
```bash
sudo tee /etc/ssh/sshd_config.d/10-hardening.conf <<'EOF'
PasswordAuthentication no
PermitRootLogin no
EOF
sudo systemctl reload ssh
```
```bash
# 入口はSSHだけ(トンネルは外向きの接続なので、80/443は開けない)
sudo ufw allow OpenSSH && sudo ufw enable
# セキュリティ更新を自動で入れる
sudo apt update && sudo apt install -y unattended-upgrades unzip python3
sudo dpkg-reconfigure -plow unattended-upgrades
```

## 3. キットを置いて、サーバーを起動する
自分のPCで:
```bash
scp cure-api-invite-kit.zip deploy@【VPSのIP】:~
```
VPSで:
```bash
unzip cure-api-invite-kit.zip && cd cure-api-invite-kit
sudo CURE_ADMIN_HOST=admin.cure-api.com bash ./deploy/setup_vps.sh
```
- ユーザー `cure`、置き場所(`/opt/cure-invite`、`/var/lib/cure-invite`)、**root専用の鍵ファイル**(`/etc/cure-invite/env`)を作り、常駐(systemd)と毎日のバックアップを有効にして、最後に `health: {"ok": true}` を表示します。
- 管理用の鍵は、**あなたのPCで発行するときに必要**です。VPSで確認します(画面に出るので、他人に見られない場所で):
  ```bash
  sudo grep CURE_ADMIN_KEY /etc/cure-invite/env
  ```
- 更新するときは、新しいキットを同じ手順で置いて、同じコマンドを実行します(鍵は変わりません。サーバーは再起動されます)。

## 4. cloudflared(トンネル)を入れる
1. Cloudflareの管理画面で、**Zero Trust → Networks → Tunnels**(名称は変わる場合があります)から、トンネルを新しく作ります。
2. 画面に、**あなたのOS向けのインストールコマンド**が表示されます。それを、VPSで実行します(**Cloudflare公式の手順に従ってください**。私はこの環境から最新の手順を確認できません)。
3. **コマンドに含まれるトンネルのトークンは、秘密の値です。チャットや公開の場に貼らないでください。**
4. VPSで、常駐していることを確認します。
   ```bash
   systemctl status cloudflared --no-pager
   ```

## 5. 公開ホスト名を2つ登録する
トンネルの設定画面で、公開ホスト名を追加します。

| ホスト名 | サービスの種類とURL |
|---|---|
| `invite.cure-api.com` | HTTP、`localhost:8787` |
| `admin.cure-api.com` | HTTP、`localhost:8787` |

- 先に、Cloudflareの「ドメイン(ゾーン)」の一覧で、**綴りが `cure-api.com` で合っているか**を確認してください(`cure` と `qure` の取り違えを防ぐため)。
- ゾーンがあなたのアカウントにあれば、DNSの記録(Tunnelへの `CNAME`)は、**自動で作られます**。
- **VPSのIPアドレスを指す `A` レコードは、作らないでください**。作ると、本当の置き場所が分かり、Cloudflareを通らない直接のアクセスを許してしまいます。
- 2つの名前が、同じサーバーに届きます。**`/admin/*` は、サーバー側が `admin.cure-api.com` の名前でしか答えない**ので、`invite.cure-api.com` からは、管理APIに届きません(二重の守りの1つめ)。
- あとで体験・キャンペーン用に、`play.sig2.online` なども同じ要領で足せます。

## 6. 管理APIをAccessで守る(二重の守りの2つめ)
1. **Access → Applications → Add → Self-hosted** で、`admin.cure-api.com` を登録します。
2. ポリシー1: **Allow**、あなたのメールアドレスだけ(ワンタイムコードでのログイン)。
3. **Access → Service Auth** で、**サービストークン**を作ります。表示される `Client ID` と `Client Secret` は、**秘密の値**です(Secretは、作成時にしか表示されません。パスワード管理ソフトへ)。
4. ポリシー2: 動作(Action)を **Service Auth** にして、そのトークンを含めます(画面の名称は、公式の説明で確認してください)。
5. 最後の砦として、管理用の鍵(`X-Admin-Key`)は、そのまま必要です。**3つの条件(Access、ホスト名、管理用の鍵)が、すべて揃わないと発行できません。**

## 7. 外から確認する(スマホの回線など、**別のネットワーク**で)
| # | 確認 | 期待する結果 |
|---|---|---|
| 1 | `curl -s https://invite.cure-api.com/health` | `{"ok": true}` |
| 2 | ブラウザで `https://invite.cure-api.com/` を開く | 同意画面が出る(英語は `?lang=en`) |
| 3 | ブラウザの開発者ツールの **Cookie** を見る | **0件**(ある場合は下の注意) |
| 4 | `curl -s -o /dev/null -w '%{http_code}\n' -X POST https://invite.cure-api.com/admin/issue -H 'Content-Type: application/json' -d '{}'` | **404** |
| 5 | `curl -sI https://admin.cure-api.com/health \| head -1` | 200ではなく、ログインへの転送(302)や403 |
| 6 | VPSで `sudo journalctl -u cure-invite -n 20 --no-pager` | あなたのスマホの**公開IP**が出る(`127.0.0.1` ではない) |

- **Cookieの注意**: Cloudflareのボット対策などの機能は、Cookie(`__cf_bm` など)を付けることがあります(私の理解)。付いていた場合は、その機能を切るか、ページの「このページはCookieを一切使いません」と、プライバシーポリシーの記述を、実態に合わせてください。
- 6で `127.0.0.1` ばかりが出る場合、IPのヘッダーが届いていません。そのままだと、**全員で1分10回の制限を共有**します(第11章)。

## 8. コードを発行して、自分で一通り試す
あなたのPCで:
```bash
export CURE_ADMIN_KEY=【VPSで確認した管理用の鍵】
export CF_ACCESS_CLIENT_ID=【サービストークンのClient ID】
export CF_ACCESS_CLIENT_SECRET=【サービストークンのClient Secret】
cd server
python3 issue_test_codes.py --base-url https://admin.cure-api.com \
  --count 1 --until 2027-01-14T23:59:00+09:00 --out my_test.csv
```
- 最初に1本だけ発行し、**スマホで** `https://invite.cure-api.com/` を開いて、入場から削除まで通して試します。
- 問題がなければ、先生方の人数分を発行して、配ります(`issuing_test_codes.ja.md` の第3章)。

## 9. 運用
| 項目 | 内容 |
|---|---|
| **ログ** | サーバーのログ(接続元IPと日時)は、journaldに残ります。保存期間を、プライバシーポリシーの「【○日】」と同じにします。例: `sudo journalctl --vacuum-time=30d`。恒久的には、`/etc/systemd/journald.conf` の `MaxRetentionSec=30day` を設定します(期間は、あなたが決める値です) |
| **バックアップ** | 毎日、`/var/backups/cure-invite/` に作られ、14日分を残します。確認: `systemctl list-timers \| grep cure` |
| **サーバーの外への保管** | VPS事業者のスナップショットに加えて、週1回は、バックアップを自分のPCへコピーします。**バックアップには、入場の記録と同意の記録が入っています**。保管場所を、他人が開けないようにしてください |
| **復元** | `sudo systemctl stop cure-invite` → バックアップを `/var/lib/cure-invite/invites.sqlite3` に置く → `sudo chown cure:cure` で所有者を戻す → `sudo systemctl start cure-invite` |
| **鍵** | テスト期間中は、`CURE_PEPPER` と `CURE_TOKEN_KEY` を**変えない**(変えると、未使用のコードが全部無効になる/全員がログアウトされる) |
| **終了時** | 管理用の鍵とサービストークンを入れ替える(または取り消す)、不要になった公開ホスト名を消す、テストの参加者のデータの扱いを決める |
| **プライバシーポリシー** | **委託先**に、VPS事業者とCloudflareを書きます(接続の記録が、両方を通るため) |

## 10. 日程の目安(1月14日が期限なら)
| 日 | 作業 |
|---|---|
| 1日目 | VPSを借りて、第2〜3章。サーバーが起動することを確認 |
| 2日目 | 第4〜5章(トンネル、公開ホスト名)、第7章の1〜3 |
| 3日目 | 第6章(Access)、第7章の4〜6、第8章で自分のスマホで通し確認 |
| 4日目 | 英語表示を確認(ロンドン・ラホールの方向け)、規約・プライバシーの本文を埋める |
| 5日目 | 先生方へ送付(**期限の1週間以上前**が目安。移動中の方もいます) |

## 11. つまずいたとき
| 症状 | 原因と対処 |
|---|---|
| Cloudflareの502/1033のようなエラー | トンネルが止まっている。`systemctl status cloudflared`、`systemctl status cure-invite` を確認 |
| 管理APIが404 | `--admin-host` の名前と、実際のホスト名が違う。`systemctl cat cure-invite` で確認し、`CURE_ADMIN_HOST` を直して第3章を再実行 |
| 管理APIが403 / ログイン画面 | Accessのポリシー。サービストークンのポリシーの動作が `Service Auth` か、ヘッダーが付いているか確認 |
| 多くの人が「試行が多すぎます」 | ログの接続元が `127.0.0.1` ばかり。トンネルが `CF-Connecting-IP` を付けていない可能性。journalの記録と、ユニットの `--client-ip-header` を確認 |
| ページが真っ白 | ブラウザの開発者ツールのコンソールを確認(CSPの違反が出ていないか) |
| サービスが起動しない | `sudo journalctl -u cure-invite -n 50 --no-pager`。鍵ファイル、置き場所の権限を確認 |
