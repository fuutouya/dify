# アップロードファイル定期削除

## 結論：Dify ワークフローでは実現できません

**Dify の標準ワークフローだけでは、`/files/upload` でアップロードしたファイルの定期削除は実現できません。**

### 理由

| 必要な機能 | Dify の状況 |
|-----------|-------------|
| ファイル一覧取得 API | **存在しない** |
| ファイル削除 API | **存在しない**（内部用のみ） |
| スケジュールトリガー | あり（ワークフロー用） |

ワークフローの HTTP リクエストノードで呼べる「ファイル一覧」「ファイル削除」の REST API が Dify に用意されていないため、ワークフロー内で削除処理を組み立てることができません。

---

## 代替案：外部スクリプト + cron

このフォルダの Python スクリプトを **cron で定期実行** することで、古いアップロードファイルを安全に削除できます。

### 削除対象の条件

- `created_at` が **指定日数より前** のファイル
- **他テーブルで参照されていない** ファイルのみ削除
  - データセットのドキュメント
  - メッセージ添付
  - ワークフロー下書き変数
  - ワークフロー実行オフロード
  - セグメント添付

### 実行方法

**方法 A: API コンテナ内でスクリプトを実行（推奨）**

`docker-compose.yaml` に `../scripts:/scripts:ro` のボリュームマウントを追加済みです。

```bash
cd /home/ubuntu-1/dify/docker

# ドライラン（削除せず対象のみ表示）
docker compose exec api python /scripts/cleanup_upload_files/cleanup_upload_files.py --days 30 --dry-run

# 本番実行
docker compose exec api python /scripts/cleanup_upload_files/cleanup_upload_files.py --days 30

# 確認なしで実行（cron 用）
docker compose exec -T api python /scripts/cleanup_upload_files/cleanup_upload_files.py --days 30 --force
```

**方法 B: ホストから実行**（DB が localhost でアクセス可能な場合）

```bash
cd /home/ubuntu-1/dify
# .env を読み込むため docker ディレクトリの .env を使用
export $(grep -v '^#' docker/.env | xargs)
# DB_HOST を localhost に（Docker の DB がポート公開している場合）
export DB_HOST=127.0.0.1
python scripts/cleanup_upload_files/cleanup_upload_files.py --days 30 --dry-run
```

### cron 設定例

```cron
# 毎日 3:00 に、30日以上前の未参照ファイルを削除
0 3 * * * cd /home/ubuntu-1/dify/docker && docker compose exec -T api python /scripts/cleanup_upload_files/cleanup_upload_files.py --days 30 --force >> /var/log/dify_upload_cleanup.log 2>&1
```

### オプション

| オプション | 説明 | デフォルト |
|-----------|------|------------|
| `--days` | この日数より古いファイルを対象 | 30 |
| `--dry-run` | 削除せず、対象ファイルのみ表示 | なし |
| `--batch-size` | 1回の削除バッチサイズ | 100 |
