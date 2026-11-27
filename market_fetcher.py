import re
import aiohttp
import asyncio
from typing import List, Dict, Any, Optional

TENCENT_QT_URL = "https://qt.gtimg.cn/q="

async def fetch_tencent_quote(symbols: List[str]) -> List[Dict[str, Any]]:
    formatted_symbols = []
    for s in symbols:
        raw = s.strip()
        if not raw:
            continue
        up = raw.upper()
        if up in [".IXIC", "IXIC", "纳指", "纳斯达克"]:
            q_sym = "us.IXIC"
        elif up in [".DJI", "DJI", "道指", "道琼斯"]:
            q_sym = "us.DJI"
        elif up in [".INX", "INX", "标普", "标普500", ".SPX", "SPX"]:
            q_sym = "us.INX"
        elif up.startswith("SH") or up.startswith("SZ") or up.startswith("BJ") or up.startswith("US") or up.startswith("HK"):
            q_sym = raw.lower()
        elif re.match(r"^\d{6}$", raw):
            q_sym = f"sh{raw}" if (raw.startswith("6") or raw.startswith("9")) else f"sz{raw}"
        elif re.match(r"^[A-Za-z]+$", raw):
            q_sym = f"us{up}"
        else:
            q_sym = raw
        formatted_symbols.append(q_sym)

    if not formatted_symbols:
        return []

    url = f"{TENCENT_QT_URL}{','.join(formatted_symbols)}"
    headers = {"User-Agent": "Mozilla/5.0"}
    results = []
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                text = await resp.text(encoding="gbk", errors="ignore")
                lines = [l.strip() for l in text.split(";") if l.strip()]

                for line in lines:
                    if not line or "=" not in line:
                        continue
                    var_name, val_str = line.split("=", 1)
                    val_str = val_str.strip('"').strip(';')
                    parts = val_str.split("~")
                    if len(parts) < 30:
                        continue

                    name = parts[1]
                    code = parts[2]
                    try:
                        price = float(parts[3])
                        last_close = float(parts[4])
                        open_price = float(parts[5])
                        change = float(parts[31]) if len(parts) > 31 and parts[31] else (price - last_close)
                        change_pct = float(parts[32]) if len(parts) > 32 and parts[32] else ((change / last_close) * 100 if last_close else 0)
                        high = float(parts[33]) if len(parts) > 33 and parts[33] else price
                        low = float(parts[34]) if len(parts) > 34 and parts[34] else price
                    except (ValueError, IndexError):
                        continue

                    market_type = "美股" if var_name.startswith("v_us") else ("港股" if var_name.startswith("v_hk") else "A股")
                    results.append({
                        "name": name,
                        "code": code,
                        "market": market_type,
                        "price": price,
                        "last_close": last_close,
                        "open": open_price,
                        "change": change,
                        "change_pct": change_pct,
                        "high": high,
                        "low": low
                    })
    except Exception as e:
        print(f"Fetch quote error: {e}")
    return results
