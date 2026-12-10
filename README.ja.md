<div align="center">

<h1><img src="docs/assets/hero.svg" width="100%" alt="FLowstate"></h1>

**Claude に話しかけるだけで、FL Studio で音楽が作れます。**

[English](README.md) · [한국어](README.ko.md) · **日本語** · [简体中文](README.zh-CN.md)

[![Tests](https://github.com/O3O-2022/FLowstate/actions/workflows/tests.yml/badge.svg)](https://github.com/O3O-2022/FLowstate/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![FL Studio](https://img.shields.io/badge/FL%20Studio-2024%2B-FF7F00)
![MCP](https://img.shields.io/badge/MCP-server-6E56CF)
![License](https://img.shields.io/badge/license-MIT-blue)

[![Discord](https://img.shields.io/badge/Discord-%EC%B0%B8%EC%97%AC%ED%95%98%EA%B8%B0-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/PTPV93Zd59) [![Ko-fi](https://img.shields.io/badge/Ko--fi-%ED%9B%84%EC%9B%90%ED%95%98%EA%B8%B0-FF5E5B?style=for-the-badge&logo=ko-fi&logoColor=white)](https://ko-fi.com/zip_yogurt)

</div>

<p align="center">
  <img src="docs/assets/demo.gif" width="560" alt="FLowstate が FL Studio で切ない lo-fi 曲を作る様子">
</p>

> 「切ない lo-fi の曲を作って」(デモでは韓国語で「슬픈 로파이 곡 만들어줘」)
>
> → FL がドラム、サブベース、パッド、ピアノ入りの chillout テンプレートを開き、
> E minor・86 BPM で イントロ–ヴァース–コーラス–ヴァース–コーラス–アウトロ の
> 40 小節の曲を書きます。(実際の録画。メロディは 13 小節目のコーラスから。)

<p align="center">
  <img src="docs/assets/song.svg" alt="FLowstate が書いた曲：セクションとパートごとのノート">
</p>

## できること

| | |
|---|---|
| 🎼 **ひと言で 1 曲** | 11 ジャンル(フォンク含む)× 7 ムード、好きな長さ、セクション構成、コーラスごとに戻ってくるフック |
| 💬 **作る前に質問** | スタイル、ムード、テンポ、長さ、使う楽器を選択式で聞き、まず計画を見せる |
| 🎹 **ピアノロールに直接作曲** | ボイスリーディングされたコード、それに沿うベース、歌いやすいメロディ、ドラムグルーヴ |
| 🎚️ **楽器を自動追加** | ベース・パッド・リードが無ければチャンネルを追加し、音を作り、ミキサートラックも割り当て |
| 🎛️ **プロジェクトの読み書き** | チャンネル、ミキサー(dB の音量、Hz 単位の EQ、ルーティング、エフェクトスロット)、名前で探すプラグインパラメータ、プリセット、パターン、マーカー、テンポ |
| 🩺 **ミックスドクター** | クリッピング、ヘッドルーム不足、大きすぎ・小さすぎるトラック、中央からずれたベース、ローカット漏れ、ぶつかり合う EQ ブーストを検出。承認したものだけ修正し、元にも戻せる |
| 📈 **計測** | 再生中のトラック別ピークメーター、ゲインステージングのレポート |
| ↩️ **安全** | 元に戻せるミックス修正、FL プラグイン API のクラッシュ対策、公共の場向けのヘッドホン専用モード |
| 🧩 **その他すべて** | `fl_api_call` で約 400 の FL スクリプト関数をすべて呼び出せる |

ツールは全部で 56 個。Claude は同梱のスキルから使い方を学びます。Claude が
理解できる言語なら何語で話しても大丈夫です。

下のカードは各ジャンルの実際のドラムグルーヴで、それぞれのテンポでループします。

<p align="center">
  <img src="docs/assets/genres.svg" alt="11 ジャンルのドラムグルーヴとテンポ、7 つのムード">
</p>

## 曲ができるまで

1. **お願いする:**「曲を作って」
2. **Claude が聞き返す**(選択式): ジャンル、ムード、テンポ、長さ、使う楽器
   - **ジャンルテンプレート:** FL 標準のジャンル別テンプレート、バンド一式入り
   - **自分のチャンネルだけ:** 今のプロジェクトにある音だけを使う
   - **自動で追加:** プロジェクトはそのままで、足りない楽器だけ追加
3. **計画を見せる:** キー、テンポ、コード進行、セクション、各楽器の担当
4. **OK と言えば** FLowstate が全パートを FL に書き込みます。

## 仕組み

<p align="center">
  <img src="docs/assets/architecture.svg" alt="Claude → FLowstate サーバー → FL Studio">
</p>

FL Studio の Python サンドボックスはソケット、ファイル、パイプ、共有メモリ、
ctypes をすべてブロックします。そのため FLowstate はFLowstate 専用の仮想 MIDI ポート上の
SysEx メッセージで FL とやり取りします(1 回あたり約 1ms、負荷試験で毎秒 1,400 回以上をエラーなし)。ノートはジョブごとに生成
し直すピアノロールスクリプトで書き込みます。FL の API はチャンネルを作れないので、
新しい楽器はプロジェクト内のシンセを FL の Alt+C で複製し、音を作り直して用意します。

## インストール (Windows、FL Studio 2024 以降)

1. [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) をインストールします
   (FLowstate 専用ポート `FLowstate In` はセットアップが作成します)。
2. [uv](https://docs.astral.sh/uv/) をインストールします。
3. FL Studio を閉じてから実行します:

```bash
git clone https://github.com/O3O-2022/FLowstate.git
cd FLowstate
uv sync
uv run flowstate-setup --register
```

`flowstate-setup` が MIDI ポートの作成、FL スクリプトのコピー、FL の MIDI 設定、Claude スキルの
インストール、Claude Code と Claude Desktop への MCP サーバー登録をまとめて
行います。あとは FL Studio を開いて Claude に話しかけるだけです。

**FL Studio を起動したら最初に 1 回:** どれかのピアノロールで
**Tools › Scripting › FLowstate** を 1 回実行してください。FL は再起動すると
「最後に使ったスクリプト」を忘れ、FLowstate はそれを Ctrl+Alt+Y で再実行します。

## 話しかけてみよう

- 「ダークなトラップビートを作って」
- 「G メジャー 110 BPM の明るいポップ、自分のチャンネルだけで」
- 「パッドを追加してコードを乗せて」
- 「キックが大きすぎる、3dB 下げてパッドの低音を削って」
- 「リードシンセのカットオフを探してもっと暗く」

## 自分の音で作る

FLowstate は **プロジェクトに入っている楽器やサンプルなら何でも** 使えます。
お気に入りのベースシンセ、サンプラーに入れたボーカルチョップ、FPC のドラムキット、
サードパーティ VST も。音をチャンネルラックに一度ドラッグして、どのチャンネルを
使うか伝えるだけです。

- 「ベースラインは私の *Reese Bass* チャンネルに」
- 「*Kick*、*Snare*、*Hats* でブーンバップのグルーヴを」
- 「lo-fi の曲で、コードは *Rhodes* に」

内部では `fl_make_song(instruments_mode="existing", roles={"bass": 3, ...})`、
`fl_compose_*(channel=...)`、ステップシーケンサー用の `fl_drum_groove(channels_map=...)`、
ドラムプラグイン用の `fl_drum_groove(fpc_channel=...)`、足りない楽器のための
`fl_add_instrument(role)` を使います。

## 制限事項 (正直に)

- FL のスクリプト API はプレイリストにパターンを配置できないため、曲全体が
  1 つの長いパターンに入ります(パターンモードで再生してください)。
- FL の API はチャンネルを新規作成できません。楽器の追加はプロジェクト内の
  シンセの複製です(3x Osc は役割に合わせて音を設計し、FLEX はプリセットのまま
  エンベロープだけ調整)。シンセが 1 つも無いプロジェクトでは、ジャンル
  テンプレートを使うか、シンセを 1 つドラッグしてください。
- ピアノロールのノートは読み戻せないため、FLowstate は自分が書いたノートだけを
  覚えています。
- ノートの書き込みや楽器の追加の際、FL が約 0.2 秒前面に出ます。
- FL のジャンルテンプレートには、お使いのエディションに無いプラグインが含まれる
  ことがあります(例: Fruity Edition の Harmless、Maximus)。体験版として再生は
  できますが、保存すると次に開いたときにロックされます。気になる場合は
  「自分のチャンネルだけ」か「自動で追加」を使ってください。
- オーディオデモはまだありません。レンダリングには保存済みのプロジェクトが必要です。
- 現在は Windows のみ対応です。

## 開発

```bash
uv sync --extra dev
uv run pytest               # 65 テスト、FL Studio 不要 (偽の FL モジュール)
uv run python scripts/smoke_mcp.py fl_ping   # 起動中の FL と MCP で通信
```

README の画像と動画はすべて再生成できます。`scripts/make_readme_svgs.py` が実際の
曲の計画・グルーヴ・ツール数から SVG を描き、`scripts/record_demo.py` が曲の作成中に FL のウィンドウだけを
録画し、`scripts/prepare_demo_frames.py` が切り抜きと字幕を入れ、FilmCraft が
`demo.gif` / `demo.mp4` にし、`scripts/optimize_gif.py` が同じフレームをまとめます。

今後の予定は [docs/ROADMAP.md](docs/ROADMAP.md) にあります。

## ライセンス

MIT。FL Studio は Image-Line の商標であり、FLowstate は Image-Line とは無関係です。
