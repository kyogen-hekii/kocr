# kocr

Kindle / DMM Books のページ画像を LLM が直接読んで転記し、book-reader 形式の本データに組み立てる OCR 工程のスクリプト集。

## 構成

- `parse_figs.py` — 図台帳（figs-json）のローダ。転記時に改行が欠けて連結した JSON も許容して全件読む
- `books/<book>/build_book.py` — 本ごとの組立スクリプト。転記フラグメント（frag）の連結、継ぎ目の結合、章分割、図マーカーと図台帳の照合、book-reader 形式への変換検証までを行う
- `books/gutai/assemble.py` — 『13歳から鍛える 具体と抽象』の結合プラン作成（stage1）
- `books/gutai/fix_crops.py` — 同書の図切り出し修正
- `docs/DESIGN-V3.md` — パイプライン全体の設計書（v3）

## 含まないもの

- 本の本文テキスト、ページ画像、図画像、完成した本データ等の著作物は含まない
- 撮影側のスクリプト（Surface Pro 3 上の AutoHotkey）は別管理で、後日追加予定

## 工程の概要

1. 専用機でページを撮影し PNG 化する（撮影側）
2. LLM がページ画像を直接読んで転記する。図は本文と分離し、位置とキャプションを台帳化する
3. `build_book.py` でフラグメントを連結・章分割し、図を解決して book-reader 形式に組み立てる
