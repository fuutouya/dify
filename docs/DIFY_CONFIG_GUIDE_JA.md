# Dify 設定サポートガイド

このガイドは Dify の環境設定（`docker/.env`）を理解・変更する際の参考です。

---

## 目次

1. [URL・ドメイン設定](#1-urlドメイン設定)
2. [データベース・Redis](#2-データベースredis)
3. [ファイルストレージ](#3-ファイルストレージ)
4. [ベクトルDB](#4-ベクトルdb)
5. [コード実行（サンドボックス）](#5-コード実行サンドボックス)
6. [メール・通知](#6-メール通知)
7. [セキュリティ・運用](#7-セキュリティ運用)
8. [よくある設定変更](#8-よくある設定変更)

---

## 1. URL・ドメイン設定

| 変数 | 説明 | 例 |
|------|------|-----|
| `CONSOLE_API_URL` | 管理コンソール API の URL | `https://console.example.com` |
| `CONSOLE_WEB_URL` | 管理コンソールのフロントエンド URL | `https://console.example.com` |
| `SERVICE_API_URL` | サービス API の URL | `https://api.example.com` |
| `APP_API_URL` | アプリ API の URL | `https://app.example.com` |
| `APP_WEB_URL` | アプリのフロントエンド URL | `https://app.example.com` |
| `TRIGGER_URL` | トリガー（Webhook 等）の URL | `https://api.example.com` |
| `FILES_URL` | ファイルプレビュー・ダウンロードのベース URL | `https://api.example.com` |
| `INTERNAL_FILES_URL` | プラグイン用の内部ファイル URL | `http://api:5001` |

**注意**: 本番では HTTPS を推奨。同一ドメインの場合は空欄で自動設定されます。

---

## 2. データベース・Redis

### PostgreSQL（デフォルト）

| 変数 | 説明 | デフォルト |
|------|------|------------|
| `DB_TYPE` | DB 種別 | `postgresql` |
| `DB_HOST` | ホスト | `db_postgres` |
| `DB_PORT` | ポート | `5432` |
| `DB_USERNAME` | ユーザー | `postgres` |
| `DB_PASSWORD` | パスワード | 要変更 |
| `DB_DATABASE` | データベース名 | `dify` |

### Redis

| 変数 | 説明 | デフォルト |
|------|------|------------|
| `REDIS_HOST` | ホスト | `redis` |
| `REDIS_PORT` | ポート | `6379` |
| `REDIS_PASSWORD` | パスワード | 要変更 |

---

## 3. ファイルストレージ

### ローカル（OpenDAL fs）

| 変数 | 説明 |
|------|------|
| `STORAGE_TYPE` | `opendal` |
| `OPENDAL_SCHEME` | `fs` |
| `OPENDAL_FS_ROOT` | 保存先ディレクトリ（例: `storage`） |

### S3 互換ストレージ

| 変数 | 説明 |
|------|------|
| `STORAGE_TYPE` | `s3` 等に変更 |
| `S3_ENDPOINT` | エンドポイント URL |
| `S3_BUCKET_NAME` | バケット名 |
| `S3_ACCESS_KEY` | アクセスキー |
| `S3_SECRET_KEY` | シークレットキー |

---

## 4. ベクトルDB

| 変数 | 説明 | デフォルト |
|------|------|------------|
| `VECTOR_STORE` | ベクトルDB種別 | `weaviate` |
| `WEAVIATE_ENDPOINT` | Weaviate の URL | `http://weaviate:8080` |
| `WEAVIATE_API_KEY` | API キー | 要設定 |

**対応例**: `weaviate`, `qdrant`, `pgvector`, `milvus`, `chroma` など。

---

## 5. コード実行（サンドボックス）

ワークフローのコードノード（Python/JavaScript）用のサンドボックス設定です。

| 変数 | 説明 | デフォルト |
|------|------|------------|
| `CODE_EXECUTION_ENDPOINT` | サンドボックス API URL | `http://sandbox:8194` |
| `CODE_EXECUTION_API_KEY` | API キー | `dify-sandbox` |
| `SANDBOX_API_KEY` | サンドボックス側のキー（一致させる） | `dify-sandbox` |
| `SANDBOX_ENABLE_NETWORK` | ネットワーク許可 | `true` |

**トラブルシュート**: コードノードが動かない場合は `sandbox` コンテナが起動しているか確認してください。

---

## 6. メール・通知

| 変数 | 説明 |
|------|------|
| `MAIL_TYPE` | `resend`, `smtp`, `sendgrid` |
| `RESEND_API_KEY` | Resend 用 API キー |
| `SMTP_SERVER` | SMTP サーバー（smtp の場合） |
| `SMTP_PORT` | ポート（例: 465） |
| `SMTP_USERNAME` | ユーザー名 |
| `SMTP_PASSWORD` | パスワード |

---

## 7. セキュリティ・運用

| 変数 | 説明 |
|------|------|
| `SECRET_KEY` | セッション・暗号化用（`openssl rand -base64 42` で生成） |
| `INIT_PASSWORD` | 初回管理者パスワード（空なら初回ログイン時に設定） |
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `DEPLOY_ENV` | `PRODUCTION` または `TESTING` |

---

## 8. よくある設定変更

### ポート変更

```bash
# Nginx の公開ポート（例: 8080）
EXPOSE_NGINX_PORT=8080
```

### OpenAI 互換 API のミラー

```bash
# 中国などで OpenAI に直接アクセスできない場合
OPENAI_API_BASE=https://your-mirror.com/v1
```

### ファイルアップロード制限

```bash
UPLOAD_FILE_SIZE_LIMIT=15    # MB
UPLOAD_FILE_BATCH_LIMIT=5   # 1回の最大ファイル数
```

### ワークフローログの自動削除

```bash
WORKFLOW_LOG_CLEANUP_ENABLED=true
WORKFLOW_LOG_RETENTION_DAYS=30
```

### 会話メッセージの自動削除

```bash
ENABLE_CLEAN_MESSAGES=true
```

---

## 設定変更後の手順

1. `.env` を編集
2. コンテナを再起動:
   ```bash
   cd /home/ubuntu-1/dify/docker
   docker compose down
   docker compose up -d
   ```
3. 必要に応じてマイグレーション実行（`MIGRATION_ENABLED=true` の場合は自動）

---

## 現在の環境（参考）

- **URL ベース**: `http://162.43.75.80`
- **Nginx ポート**: 8080
- **DB**: PostgreSQL
- **ベクトルDB**: Weaviate
- **ストレージ**: OpenDAL（ローカル fs）

---

## 参考リンク

- [Dify 公式ドキュメント](https://docs.dify.ai/)
- [Dify GitHub](https://github.com/langgenius/dify)
