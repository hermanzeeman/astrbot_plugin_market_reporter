import os
import re
import asyncio
from datetime import datetime
from astrbot.api.star import Context, Star, register
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.message_components import Image, Plain
from astrbot.core.config.astrbot_config import AstrBotConfig
from astrbot.core.message.message_event_result import MessageChain

from .market_fetcher import fetch_tencent_quote
from .image_renderer import render_stock_card

@register(
    "market_reporter",
    "Herman Zeeman",
    "跨市场多股票与大盘指数行情报告插件（支持A股/港股/美股，支持优雅卡片图片渲染与多群定时推送）",
    "1.0.0"
)
class MarketReporterPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig | None = None):
        super().__init__(context)
        self.config = config or {}
        self._push_task: asyncio.Task | None = None
        self._running = True

    async def initialize(self):
        self._push_task = asyncio.create_task(self._cron_loop())

    async def terminate(self):
        self._running = False
        if self._push_task and not self._push_task.done():
            self._push_task.cancel()

    def _get_stock_symbols(self) -> list:
        raw = self.config.get("stock_list", "sh000001,sz399001,.IXIC,.INX,AAPL,NVDA,TSLA")
        items = [s.strip() for s in str(raw).replace(" ", ",").replace("
", ",").split(",") if s.strip()]
        return items

    async def _cron_loop(self):
        last_pushed_minute = ""
        while self._running:
            try:
                await asyncio.sleep(15)
                if not self.config.get("push_enabled", True):
                    continue

                now = datetime.now()
                current_time_str = now.strftime("%H:%M")
                if current_time_str == last_pushed_minute:
                    continue

                push_times_raw = self.config.get("push_times", "09:30,15:00,22:00,05:00")
                push_times = [t.strip() for t in str(push_times_raw).split(",") if t.strip()]

                if current_time_str in push_times:
                    last_pushed_minute = current_time_str
                    target_groups = self.config.get("target_groups", [])
                    if target_groups:
                        await self._do_broadcast(target_groups)
            except asyncio.CancelledError:
                break
            except Exception as e:
                await asyncio.sleep(5)

    async def _do_broadcast(self, target_groups: list):
        symbols = self._get_stock_symbols()
        if not symbols:
            return
        quotes = await fetch_tencent_quote(symbols)
        theme = self.config.get("card_theme", "dark")
        img_bio = render_stock_card(quotes, theme=theme)

        tmp_path = f"/tmp/market_report_{int(datetime.now().timestamp())}.png"
        with open(tmp_path, "wb") as f:
            f.write(img_bio.getvalue())

        chain = MessageChain()
        chain.chain.append(Image.fromFileSystem(tmp_path))

        for grp_id in target_groups:
            try:
                grp_str = str(grp_id).strip()
                if not grp_str:
                    continue
                for platform in self.context.platform_adapters:
                    try:
                        await platform.send_message(
                            session_id=grp_str,
                            message=chain
                        )
                    except Exception:
                        pass
            except Exception as e:
                pass

    @filter.command("行情报告")
    async def cmd_market_report(self, event: AstrMessageEvent, *args):
        """指令: /行情报告 [可选代码...]"""
        if args:
            symbols = list(args)
        else:
            symbols = self._get_stock_symbols()

        yield event.plain_result("正在调取全球市场实时行情并生成卡片，请稍候...")

        quotes = await fetch_tencent_quote(symbols)
        if not quotes:
            yield event.plain_result("未能获取到相关标的的行情数据，请检查代码或网络。")
            return

        theme = self.config.get("card_theme", "dark")
        img_bio = render_stock_card(quotes, theme=theme)

        tmp_path = f"/tmp/market_report_{int(datetime.now().timestamp())}.png"
        with open(tmp_path, "wb") as f:
            f.write(img_bio.getvalue())

        yield event.image_result(tmp_path)

    @filter.command("添加自选")
    async def cmd_add_stock(self, event: AstrMessageEvent, symbol: str):
        """指令: /添加自选 <代码>"""
        if not symbol:
            yield event.plain_result("请输入要添加的股票代码，如 TSLA 或 600519。")
            return
        current = self._get_stock_symbols()
        if symbol in current:
            yield event.plain_result(f"标的 {symbol} 已在监控列表中。")
            return
        current.append(symbol)
        self.config["stock_list"] = ",".join(current)
        yield event.plain_result(f"已成功添加标的 {symbol} 至监控列表。")
