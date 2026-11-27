import io
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from typing import List, Dict, Any

def get_font(size: int, bold: bool = False):
    font_paths = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for path in font_paths:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()

def render_stock_card(quotes: List[Dict[str, Any]], theme: str = "dark") -> io.BytesIO:
    """
    渲染精美的市场行情报告卡片图片
    """
    card_width = 860
    header_height = 140
    row_height = 84
    footer_height = 60
    card_height = header_height + max(len(quotes), 1) * row_height + footer_height

    # 配色方案 (深绿为赫尔曼风格/暗色现代科技感)
    if theme == "dark":
        bg_color = (18, 22, 28)
        card_bg = (26, 32, 42)
        text_primary = (240, 244, 248)
        text_secondary = (140, 155, 170)
        border_color = (45, 55, 72)
        up_color = (235, 77, 75)      # 红涨
        down_color = (46, 204, 113)   # 绿跌
        badge_bg = (38, 48, 64)
    else:
        bg_color = (245, 247, 250)
        card_bg = (255, 255, 255)
        text_primary = (30, 41, 59)
        text_secondary = (100, 116, 139)
        border_color = (226, 232, 240)
        up_color = (220, 38, 38)
        down_color = (22, 163, 74)
        badge_bg = (241, 245, 249)

    image = Image.new("RGB", (card_width, card_height), bg_color)
    draw = ImageDraw.Draw(image)

    # 绘制卡片圆角主体
    draw.rounded_rectangle(
        [(20, 20), (card_width - 20, card_height - 20)],
        radius=16,
        fill=card_bg,
        outline=border_color,
        width=1
    )

    # 字体
    f_title = get_font(32, bold=True)
    f_sub = get_font(18)
    f_name = get_font(22, bold=True)
    f_code = get_font(16)
    f_price = get_font(24, bold=True)
    f_badge = get_font(18, bold=True)
    f_market = get_font(14)
    f_footer = get_font(15)

    # 顶部装饰与标题
    draw.rounded_rectangle([(40, 42), (48, 76)], radius=4, fill=(46, 204, 113)) # 祖母绿装饰条
    draw.text((60, 42), "全球市场 · 股票与指数行情观察", fill=text_primary, font=f_title)
    
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    draw.text((60, 84), f"数据生成时间: {now_str}  ·  永动轮智能报告系统", fill=text_secondary, font=f_sub)

    # 表头分割线
    y = header_height
    draw.line([(40, y), (card_width - 40, y)], fill=border_color, width=1)

    if not quotes:
        draw.text((card_width // 2 - 80, y + 40), "暂无行情数据", fill=text_secondary, font=f_name)
    else:
        for idx, q in enumerate(quotes):
            row_y = y + idx * row_height
            # 奇偶行轻微底色
            if idx % 2 == 1:
                draw.rectangle([(25, row_y), (card_width - 25, row_y + row_height)], fill=badge_bg)

            # 市场标签 (A股/美股/港股)
            m_text = q.get("market", "股票")
            draw.rounded_rectangle([(45, row_y + 26), (95, row_y + 54)], radius=6, fill=border_color)
            draw.text((54, row_y + 31), m_text, fill=text_primary, font=f_market)

            # 股票名称与代码
            name = q.get("name", "--")
            code = q.get("code", "--")
            draw.text((115, row_y + 18), name[:10], fill=text_primary, font=f_name)
            draw.text((115, row_y + 48), code, fill=text_secondary, font=f_code)

            # 当前价格与昨收
            price = q.get("price", 0.0)
            last_close = q.get("last_close", 0.0)
            high = q.get("high", 0.0)
            low = q.get("low", 0.0)
            
            p_str = f"{price:.2f}" if price >= 1 else f"{price:.4f}"
            draw.text((380, row_y + 22), p_str, fill=text_primary, font=f_price)
            draw.text((380, row_y + 50), f"最高 {high:.2f}  最低 {low:.2f}", fill=text_secondary, font=f_code)

            # 涨跌幅与涨跌额 (红涨绿跌胶囊框)
            change = q.get("change", 0.0)
            pct = q.get("change_pct", 0.0)
            is_up = change >= 0
            color = up_color if is_up else down_color
            sign = "+" if is_up else ""
            
            pct_str = f"{sign}{pct:.2f}%"
            chg_str = f"{sign}{change:.2f}"

            # 胶囊底色
            cap_w, cap_h = 170, 48
            cap_x = card_width - cap_w - 45
            cap_y = row_y + 18
            draw.rounded_rectangle([(cap_x, cap_y), (cap_x + cap_w, cap_y + cap_h)], radius=8, fill=color)

            # 胶囊文字 (居中白色)
            draw.text((cap_x + 16, cap_y + 12), pct_str, fill=(255, 255, 255), font=f_badge)
            draw.text((cap_x + 105, cap_y + 15), chg_str, fill=(255, 255, 255), font=f_code)

            # 行分割虚线
            draw.line([(40, row_y + row_height), (card_width - 40, row_y + row_height)], fill=border_color, width=1)

    # 底部
    footer_y = card_height - 45
    draw.text((45, footer_y), "提示：市场数据存在一定时延，仅供参考，不构成投资建议。", fill=text_secondary, font=f_footer)

    bio = io.BytesIO()
    image.save(bio, format="PNG")
    bio.seek(0)
    return bio
