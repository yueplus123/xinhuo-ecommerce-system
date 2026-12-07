"""收款统计「批量录入 → 一键提交」后，推送一条企业微信消息。

Webhook 只写在服务器 .env：PAYMENT_WECOM_WEBHOOK_URL=...（没配置就不推送）。
推送在后台线程里发，失败只记日志，不影响录入。
"""

from __future__ import annotations

import logging
import os
import threading
from collections import OrderedDict
from decimal import Decimal

from django.conf import settings
from django.utils import timezone

from .wecom_webhook import WecomWebhookError, send_markdown

logger = logging.getLogger(__name__)
REFUND_CHANNEL = "退款项"
_WEEKDAY = "一二三四五六日"


def webhook_url() -> str:
    return (os.environ.get("PAYMENT_WECOM_WEBHOOK_URL") or "").strip()


def _money(v: Decimal) -> str:
    return f"{v:,.2f}"


def _page_url() -> str:
    base = (getattr(settings, "STAFF_FRONTEND_BASE_URL", None) or "").strip().rstrip("/")
    if not base or "localhost" in base or "127.0.0.1" in base:
        return ""
    return f"{base}/payment-stats"


def build_markdown(user, records) -> str | None:
    """records：本次提交新建的 PaymentRecord 列表（截图数量用 _shots 属性传入）。"""
    if not records:
        return None
    name = (user.get_full_name() or "").strip() or user.username
    now = timezone.localtime()
    lines = [f"**收款录入** · {name}", f'<font color="comment">{now.month}月{now.day}日 {now:%H:%M} 提交</font>']
    by_day: "OrderedDict" = OrderedDict()
    for r in sorted(records, key=lambda x: (x.record_date, x.id or 0)):
        by_day.setdefault(r.record_date, []).append(r)
    total_orders, income, refund, shots = 0, Decimal("0"), Decimal("0"), 0
    for day, rows in by_day.items():
        lines.append("")
        lines.append(f"订单日期 **{day.month}月{day.day}日** 周{_WEEKDAY[day.weekday()]}")
        for r in rows:
            amt = Decimal(r.amount or 0)
            shots += getattr(r, "_shots", 0)
            if r.channel == REFUND_CHANNEL:
                refund += amt
                lines.append(f'> <font color="warning">退款 {r.order_count or 0} 单 · -¥{_money(amt)}</font>')
            else:
                income += amt
                total_orders += r.order_count or 0
                lines.append(f"> {r.get_channel_display()} {r.order_count or 0} 单 · ¥{_money(amt)}")
            if (r.note or "").strip():
                lines.append(f'> <font color="comment">备注：{r.note.strip()[:80]}</font>')
    lines.append("")
    tail = f"合计 **{total_orders} 单 · ¥{_money(income)}**"
    if refund:
        tail += f"，退款 ¥{_money(refund)}，净额 **¥{_money(income - refund)}**"
    lines.append(tail)
    lines.append(f'<font color="comment">截图 {shots} 张</font>' if shots else '<font color="warning">没有上传截图</font>')
    url = _page_url()
    if url:
        lines.append(f"[打开收款统计]({url})")
    return "\n".join(lines)


def push_async(user, records) -> None:
    url = webhook_url()
    if not url:
        return
    try:
        md = build_markdown(user, records)
    except Exception:  # noqa: BLE001
        logger.exception("收款录入推送：生成消息失败")
        return
    if not md:
        return

    def _run():
        try:
            send_markdown(url, md)
        except WecomWebhookError as e:
            logger.warning("收款录入推送失败：%s", e)
        except Exception:  # noqa: BLE001
            logger.exception("收款录入推送异常")

    threading.Thread(target=_run, daemon=True).start()
