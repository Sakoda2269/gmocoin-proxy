# GMO Coin FastAPI Proxy

GMO Coin の `https://api.coin.z.com` を中継する FastAPI ベースのプロキシです。

- Public API: `GET /public/...`
- Private API: `GET /private/...`
- Private API の認証情報は `.env` から読み込みます

## Setup

```powershell
venv\Scripts\pip.exe install -r requirements.txt
```

`.env` に設定を記述します。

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

- GMO Coin の公式ドキュメント: `https://api.coin.z.com/docs/`
- `only-get` ブランチでは `/public/...` と `/private/...` は `GET` のみ受け付けます
- `POST` / `PUT` / `DELETE` / `PATCH` は FastAPI が `405 Method Not Allowed` で拒否します
- クライアントが送ったクエリ文字列は upstream にそのまま転送されます
