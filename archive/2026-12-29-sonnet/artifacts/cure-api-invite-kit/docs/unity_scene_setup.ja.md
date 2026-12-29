# Unity シーン構成の手順書

入口(招待コード入力)と設定(アカウント削除)の2つのシーンを作り、サーバーにつないで動作確認するまでの手順です。Unity 2021.3 以降を想定しています。

> **このキットのUnityコードは、まだUnityでコンパイルも実行もしていません。** 手順の途中でエラーが出たら、コンソールの内容を教えてください。

## 0. 先に知っておくこと(つまずきやすい点)
1. **UIは「Legacy」の部品を使います。** コードは `UnityEngine.UI.Text` を探すので、TextMeshPro 版の Button / Toggle / InputField を置くと、文言が入らずエラーになります。
   - Unity 2021.3: メニュー `GameObject > UI > Button` などが、そのままLegacyです。
   - Unity 2022 以降: `GameObject > UI > Legacy > Button` のように、「Legacy」の下から選びます。
2. **InviteClient は、シーンごとに1つ必要です。** 2つのシーンで使い回すなら、プレハブにして両方に置くのが簡単です(手順 1-3)。
3. 新しい Input System パッケージを使っている場合、Canvas を作ると出る EventSystem の `Standalone Input Module` を、`Input System UI Input Module` に置き換えてください(ボタンが反応しないときの定番の原因です)。

## 1. 準備
### 1-1. フォルダとスクリプト
1. `Assets/CureInvite/` を作り、`unity/` の4つの `.cs` をすべてコピーします。
   - `InviteClient.cs` / `ConsentTexts.cs` / `InviteLoginExample.cs` / `DeleteAccountButton.cs`
2. コンソールにエラーがないことを確認します。

### 1-2. サーバーを起動(ローカル確認用)
```bash
cd server
export CURE_PEPPER=$(python3 -c "import secrets;print(secrets.token_hex(32))")
export CURE_TOKEN_KEY=$(python3 -c "import secrets;print(secrets.token_hex(32))")
export CURE_ADMIN_KEY=$(python3 -c "import secrets;print(secrets.token_hex(24))")
python3 invite_server.py --port 8787
```
別のターミナルで、同じ環境変数のまま、コードを1つ発行します。
```bash
curl -s -X POST localhost:8787/admin/issue -H "X-Admin-Key: $CURE_ADMIN_KEY" \
  -H "Content-Type: application/json" -d '{"ttl_hours":72,"scope":"substory","age_gate":false}'
```
返ってきた `CURE-XXXX-XXXX-XXXX` を控えます。

### 1-3. InviteClient のプレハブ
1. 空のGameObjectを作り、名前を `InviteClient` にして、`InviteClient` コンポーネントを付けます。
2. Inspector の `Base Url` に、エディターでの確認中は `http://localhost:8787` を入れます。
   - `http://` が使えるのは**エディター内だけ**です。実機のビルドでは、`https://` のURLでないと、コード側が拒否します。
3. `Assets/CureInvite/InviteClient.prefab` としてプレハブにし、シーンのものは消します(後で各シーンに置きます)。

## 2. 入口シーン `Entrance`
### 2-1. 階層
`File > New Scene` で作り、`Entrance` という名前で保存します。

```
Canvas
├─ Title            (Text)     「入場の前に、確認させてください」など
├─ CodeInput        (InputField)  文字数の上限 19
├─ TermsToggle      (Toggle)   ← ラベルはコードが入れる
├─ AnalyticsToggle  (Toggle)
├─ AgeToggle        (Toggle)   ← 成人向けでないなら、行ごと非表示にしてよい
├─ EnterButton      (Button)
└─ Message          (Text)
InviteClient       (プレハブ)
LoginController    (空のGameObject + InviteLoginExample)
```

### 2-2. つなぐ
`LoginController` の `InviteLoginExample` に、次をドラッグします。

| フィールド | つなぐもの |
|---|---|
| Client | シーンの `InviteClient` |
| Code Input | `CodeInput` |
| Terms Toggle | `TermsToggle` |
| Analytics Toggle | `AnalyticsToggle`(Is On は**オフ**のまま) |
| Age Toggle | `AgeToggle`(Is On は**オフ**のまま) |
| Enter Button | `EnterButton` |
| Message | `Message` |

### 2-3. 同意画面らしくする
- 同意の見出しや「保存するもの / 集めないもの」の一覧は、`ConsentTexts.Title` / `Saved` / `NotCollected` などの文言を、Text に流し込んで使います。見た目の見本は `docs/consent_preview.html` です。
- 成人向けでないサブストーリーでは、`AgeToggle` の行を非表示にします。サーバーは、招待コードを発行するときの `age_gate` が `true` の場合だけ、年齢の申告を求めます。
- 規約とプライバシーの本文へのリンクを、同意の近くに置いてください(`docs/legal/CHECKLIST.md`)。

### 2-4. 入場後のシーン
`InviteLoginExample.cs` の `Enter()` にあるコメントアウトされた1行を有効にして、遷移先のシーン名(例: `SubStory`)に合わせます。
```csharp
UnityEngine.SceneManagement.SceneManager.LoadScene("SubStory");
```

## 3. 設定シーン `Settings`
### 3-1. 階層
```
Canvas
├─ OpenButton        (Button)   「アカウントを削除する」
└─ ConfirmPanel      (Panel)    ← 最初は非表示のままでよい
   ├─ TitleText      (Text)
   ├─ BodyText       (Text)
   ├─ UnderstandToggle (Toggle)
   ├─ DeleteButton   (Button)
   ├─ CancelButton   (Button)
   └─ ResultText     (Text)
InviteClient        (プレハブ)
DeleteController    (空のGameObject + DeleteAccountButton)
```

### 3-2. つなぐ
`DeleteController` の `DeleteAccountButton` に、次をドラッグします。

| フィールド | つなぐもの |
|---|---|
| Client | シーンの `InviteClient` |
| Open Button | `OpenButton` |
| Confirm Panel | `ConfirmPanel` |
| Title Text / Body Text / Result Text | それぞれの Text |
| Understand Toggle | `UnderstandToggle` |
| Delete Button / Cancel Button | それぞれの Button |
| Entrance Scene | `Entrance`(削除後に戻るシーン名) |

### 3-3. 見た目の注意
- 「削除する」ボタンは、目立ちすぎず、押し間違えにくい位置に置いてください。「やめておく」を、押しやすい側に置くのがお勧めです。
- 長い文言が切れないよう、`BodyText` と `ResultText` は、折り返しをオンにして、高さに余裕を持たせます。

## 4. ビルド設定
1. `File > Build Settings` に、`Entrance`、`Settings`、遷移先のシーンを追加します。**`Entrance` を一番上(0番)**にします。
2. Android の場合、通信の権限は `UnityWebRequest` を使うと自動で付きます。本番は `https://` のURLにしてください。

## 5. 動作確認の流れ
サーバーを起動したまま、`Entrance` を再生します。

| # | 操作 | 期待する結果 |
|---|---|---|
| 1 | 同意にチェックを入れず、「入場する」を押す | ボタンが押せない |
| 2 | 発行したコードを入力し、規約にチェックして「入場する」 | 「ようこそ。」と出る |
| 3 | 再生を止めて、もう一度再生する | 入力画面を飛ばして入場する(保存されたトークンが有効) |
| 4 | `Edit > Clear All PlayerPrefs` を実行し、同じコードで入場する | 「コードが無効か、期限が切れています。」(1回限りのコードは再利用できない) |
| 5 | 手順2でもう一度入場できる状態にする(新しいコードを発行して入場)。`Settings` を再生し、削除の確認パネルを開く | 「削除する」は、チェックを入れるまで押せない |
| 6 | **サーバーを止めた状態で**、理解のチェックを入れて「削除する」 | 「通信できませんでした。何も削除されていません。…」。ボタンは再び押せる |
| 7 | サーバーを再起動して、もう一度「削除する」 | 「削除しました。…」のあと、`Entrance` に戻る |
| 8 | サーバーのデータを確認する | 下のコマンドで、削除したユーザーが0件になっている |

```bash
cd server && python3 -c "import sqlite3;print(sqlite3.connect('invites.sqlite3').execute('SELECT COUNT(*) FROM users').fetchone()[0])"
```
(手順1〜4でも入場に成功しているため、他のユーザーが残っていれば、その人数になります。削除した人の分が減っていることを確認してください。)

## 6. 公開前に
- トークンは `PlayerPrefs`(平文)に保存されます。公開する前に、Android Keystore / iOS Keychain に置き換えてください。
- 規約・プライバシーポリシーの本文を埋めて、同意画面からリンクします。
- 成人向けの作品を扱う場合の年齢確認の方法を、決めてください。
- サーバーは、必ず HTTPS の前段(リバースプロキシ)の後ろに置きます。
