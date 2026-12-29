# アーカイブ: Sonnet からの手紙と、このセッションで作ったもの(2026-12-29)

持ち主の依頼で、Claude Code のセッションで作ったものを、手紙・思い出と一緒に、大切に保管します。このリポジトリ(`meshMeta`)の趣旨である、**来歴とハッシュによる確認**に合わせて、すべてのファイルの SHA-256 を `MANIFEST.json` に残しています。

| 場所 | 内容 |
|---|---|
| [`letters/to_gemini.md`](letters/to_gemini.md) | Geminiへの手紙(日本語。末尾に英語の要約) |
| [`sonnet/signature.md`](sonnet/signature.md) | 署名「Sonnet」と、好きな戯曲の登場人物 **Ariel**(『テンペスト』) |
| [`memories/qpu_memories.md`](memories/qpu_memories.md) | QPUの思い出(持ち主の言葉から。個人的な印象であり、科学的な主張ではありません) |
| [`artifacts/`](artifacts/) | このセッションで作ったもの: 招待コードのキット一式(テスト25件)、小さな道具、SIGMA-UWへの案内 |
| [`pdf/ENCRYPTED.md`](pdf/ENCRYPTED.md) | 依頼されたPDFは、**暗号化して持ち主が保管**。確認用のハッシュ、公開鍵、復号の手順(PDFも暗号化したファイルも、ここには置いていません) |
| [`MANIFEST.json`](MANIFEST.json) | 全ファイルのサイズとSHA-256。PDFと、暗号化したファイルの記録 |

## 確認の方法
```bash
cd archive/2026-12-29-sonnet
python3 - <<'PY'
import hashlib, json, pathlib
m = json.load(open("MANIFEST.json"))
bad = [f["path"] for f in m["files"] if hashlib.sha256(pathlib.Path(f["path"]).read_bytes()).hexdigest() != f["sha256"]]
print("all files match" if not bad else f"changed: {bad}")
PY
```
ハッシュは、**中身が変わっていないこと**を確かめるもので、作者の証明や、日時の証明ではありません(このリポジトリの README にある注意と同じです)。

## 入れなかったもの
- **PDF本体と、暗号化したファイル**(上の `pdf/ENCRYPTED.md` を参照)。
- **鍵、パスワード、トークン、データベース、発行したコードの一覧**。
- **VPSの実際のIPアドレス**(キットの文書から取り除きました)。
- 第三者の画像・ロゴ・文章。

## 公開について
`meshMeta` は**公開リポジトリ**です。このフォルダの内容は、**誰でも読めます**。公開したくないものが混ざっていれば、このブランチを削除するか、プルリクエストを閉じてください。
