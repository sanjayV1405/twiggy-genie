# MCP Client & Inspector Setup Guide — Twiggy Genie

## 1. Start the Backend Server

From `backend/` using the project virtual environment:

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

MCP endpoint: **`http://127.0.0.1:8000/mcp`** (Streamable HTTP transport).

## 2. Obtain a Bearer Token (Never Commit Real Tokens)

```powershell
$resp = Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:8000/api/eval/token" `
  -ContentType "application/json" `
  -Body '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":1000}'
$token = $resp.token
```

## 3. Connect with MCP Inspector

```powershell
npx @modelcontextprotocol/inspector
```

In MCP Inspector:
1. **Transport Type:** `Streamable HTTP`
2. **URL:** `http://127.0.0.1:8000/mcp`
3. **Header:** `Authorization: Bearer <YOUR_TOKEN>`
4. Click **Connect** → **List Tools** → confirm all 8 tools appear:
   - `search_restaurants`
   - `get_menu`
   - `add_to_cart`
   - `view_cart`
   - `preview_order`
   - `place_order`
   - `track_order`
   - `cancel_order`

## 4. Connect with Official Python MCP Client

```python
import asyncio
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main(token: str) -> None:
    headers = {"Authorization": f"Bearer {token}"}
    async with streamablehttp_client("http://127.0.0.1:8000/mcp", headers=headers) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print([t.name for t in tools.tools])
            res = await session.call_tool("search_restaurants", {})
            print(res.content[0].text)

# asyncio.run(main(token))
```

## 5. Secure Order Flow Reminder

1. `search_restaurants` → `get_menu` → `add_to_cart` → `preview_order`
2. Issue confirmation via `POST /api/v1/confirmations` (returns `confirmation_id` & `confirmation_secret` once).
3. Submit explicit confirmation via `POST /api/v1/confirmations/{id}/confirm` (and `/confirm-second` for totals strictly > **₹2,000**).
4. Call MCP tool `place_order(confirmation_id, confirmation_secret)`.
5. Track or cancel via `track_order(order_id)` / `cancel_order(order_id)`.
