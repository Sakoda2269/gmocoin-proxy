# GMO Coin FastAPI Proxy

GMOコインの `https://api.coin.z.com` を中継する FastAPI ベースのプロキシです。

- Public API: `/public/...`
- Private API: `/private/...`
- Private API の認証情報は `.env` から読み込みます
- `.env` の読み込みには `python-dotenv` を使います

## Setup

依存をインストールします。

```powershell
venv\Scripts\pip.exe install -r requirements.txt
```

`.env` に値を設定します。

```env
GMO_API_KEY=your_api_key
GMO_API_SECRET=your_secret_key
APP_HOST=127.0.0.1
APP_PORT=8000
GMO_TIMEOUT_SECONDS=30
```

## Run

```powershell
venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

## Examples

Public API:

```bash
curl "http://127.0.0.1:8000/public/ticker?symbol=BTC_JPY"
```

Private API:

```bash
curl "http://127.0.0.1:8000/private/account/assets"
```

## Notes

- GMOコインのドキュメント `https://api.coin.z.com/docs/` を前提にしています。
- Private API の署名は `POST` のみリクエスト本文を含め、`GET` / `PUT` / `DELETE` / `PATCH` は本文なしで実装しています。
- クライアントから受けたクエリ文字列は upstream にそのまま転送します。
