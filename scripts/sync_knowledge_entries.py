#!/usr/bin/env python3
"""教程+话术批量补全与整理脚本（带 SQLite 在线备份 + 事务保护 + 幂等）。

执行内容：
1. 归位 [通用] 中放错平台的 4 篇教程，清理重复条目与冗余账号格式快捷语；
2. 批量补充各平台空缺的「快捷语」；
3. 批量补充 5 条高频「问答（FAQ）」。
（不涉及需要人工制作的空缺教程链接。）

用法：
    cd /var/www/xinhuo/app
    PYTHONPATH=. .venv/bin/python scripts/sync_knowledge_entries.py --dry-run
    PYTHONPATH=. .venv/bin/python scripts/sync_knowledge_entries.py
"""
import argparse
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.db import transaction  # noqa: E402
from backend.apps.catalog.models import KnowledgeEntry, Platform  # noqa: E402


# (平台名或 None=通用, kind, title, content)
ENTRIES_TO_ADD: list[tuple[str | None, str, str, str]] = [
    # ---- Claude ----
    (
        "Claude",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（claude订阅会员）",
        "1️⃣ 请尽快登录核对会员是否已到账\n"
        "2️⃣ 建议固定干净的欧美节点使用，不要频繁切换地区 IP，避免触发官方风控\n"
        "3️⃣ 为了账号安全，核对无误后建议修改密码",
    ),
    (
        "Claude",
        KnowledgeEntry.KIND_PHRASE,
        "账号交付注意（claude账号）",
        "1️⃣ 登录与使用时请保持欧美节点，切勿使用香港/大陆 IP，避免封号\n"
        "2️⃣ 尽快登录核对账号及余额/会员状态，无误后请自行修改密码\n"
        "3️⃣ 24小时内不要频繁更换设备或 IP 登录",
    ),
    # ---- Cursor ----
    (
        "Cursor",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（代订阅cursor会员）",
        "1️⃣ 请尽快在 Cursor 客户端或官网核对 Pro 会员是否已生效\n"
        "2️⃣ 核对无误后建议修改账号密码，如需防止次月扣款请按教程取消自动续费",
    ),
    (
        "Cursor",
        KnowledgeEntry.KIND_PHRASE,
        "独享卡付款注意（开visa卡订阅cursor）",
        "1️⃣ 支付时请使用欧洲或美国 IP，账单地址可填写免税州地址\n"
        "2️⃣ 卡片不支持透支，禁止超余额支付\n"
        "3️⃣ 请按教程操作绑卡，订阅完成后可根据需要解绑",
    ),
    # ---- OnlyFans ----
    (
        "OnlyFans",
        KnowledgeEntry.KIND_PHRASE,
        "充余额交付注意（充of余额）",
        "1️⃣ 请尽快登录 OnlyFans 核对钱包余额是否已到账\n"
        "2️⃣ 核对无误后为了账号安全请及时修改密码\n"
        "3️⃣ 消费时建议使用欧美节点，避免风控",
    ),
    (
        "OnlyFans",
        KnowledgeEntry.KIND_PHRASE,
        "独享卡付款注意（代开visa订阅of）",
        "1️⃣ 绑卡与支付时请使用欧洲或美国 IP\n"
        "2️⃣ 卡片不支持透支，禁止超余额支付\n"
        "3️⃣ 请按教程操作，订阅后如不想续费记得关闭自动续费",
    ),
    (
        "OnlyFans",
        KnowledgeEntry.KIND_PHRASE,
        "代订阅下单前提醒（提供博主链接代订阅）",
        "请发一下您要订阅的博主主页链接，以及您的 OnlyFans 账号密码（或确认是否需要用新号代订），我这边核对订阅金额后给您报价。",
    ),
    # ---- YouTube ----
    (
        "YouTube",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（youtube会员订阅）",
        "1️⃣ 请尽快核对 YouTube Premium 会员是否已生效\n"
        "2️⃣ 若为家庭组会员，请先确认谷歌账号地区一致，按教程点击邀请链接加入\n"
        "3️⃣ 核对无误后请及时修改账号密码（代登充值时）",
    ),
    (
        "YouTube",
        KnowledgeEntry.KIND_PHRASE,
        "频道订阅下单提醒（youtube频道订阅）",
        "请把要加入会员的频道链接和档位截图发我，并提供需要开通的谷歌账号密码，确认金额后立即帮您办理。",
    ),
    # ---- Netflix ----
    (
        "Netflix",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（奈飞会员）",
        "1️⃣ 请尽快登录核对会员套餐及到期时间是否正常\n"
        "2️⃣ 建议使用对应地区稳定节点观看，避免频繁切换地区导致提示同户限制\n"
        "3️⃣ 核对无误后请自行修改密码",
    ),
    # ---- Discord ----
    (
        "Discord",
        KnowledgeEntry.KIND_PHRASE,
        "会员/饰品交付注意（Discord）",
        "1️⃣ 请尽快打开 Discord 核对 Nitro 会员或头饰/相框是否已到账\n"
        "2️⃣ 核对无误后为了账号安全请及时修改密码",
    ),
    # ---- X 推特 ----
    (
        "X 推特",
        KnowledgeEntry.KIND_PHRASE,
        "独享卡付款注意（开visa代充x api）",
        "1️⃣ 充值时请使用欧洲或美国 IP\n"
        "2️⃣ 卡片不支持透支，禁止超余额支付\n"
        "3️⃣ 充值完成后请核对 X 开发者后台余额是否到账",
    ),
    (
        "X 推特",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（x会员+grok会员）",
        "1️⃣ 请尽快核对 X Premium / Grok 会员是否已生效\n"
        "2️⃣ 核对无误后建议修改密码，平时保持稳定节点避免触发账号锁定",
    ),
    # ---- Google ----
    (
        "Google",
        KnowledgeEntry.KIND_PHRASE,
        "成品号交付注意（gemini）",
        "1️⃣ 登录与使用 Gemini 请使用美国/欧洲等支持地区节点，避免使用香港节点\n"
        "2️⃣ 尽快登录核对会员与功能状态，无误后请自行修改密码和辅助邮箱\n"
        "3️⃣ 24小时内不要频繁切换设备与 IP",
    ),
    (
        "Google",
        KnowledgeEntry.KIND_PHRASE,
        "独享卡付款注意（谷歌网盘 / 谷歌pay）",
        "1️⃣ 绑卡与支付时请使用美国 IP，并确认谷歌付款资料地区为美区\n"
        "2️⃣ 卡片不支持透支，禁止超余额支付\n"
        "3️⃣ 请按教程操作，绑定成功后核对会员状态",
    ),
    # ---- OpenRouter ----
    (
        "OpenRouter",
        KnowledgeEntry.KIND_PHRASE,
        "充余额交付注意（代充余额）",
        "1️⃣ 请尽快登录 OpenRouter 后台核对 Credits 余额是否已到账\n"
        "2️⃣ 核对无误后为了安全建议修改账号密码，API Key 请妥善保管勿泄露",
    ),
    (
        "OpenRouter",
        KnowledgeEntry.KIND_PHRASE,
        "账号交付注意（openrouter普通号）",
        "1️⃣ 尽量不要频繁切换 IP 登录\n"
        "2️⃣ 尽快登录 OpenRouter 及绑定的 Gmail 邮箱，核对无误后自行修改密码\n"
        "3️⃣ 24小时内不要换设备登录",
    ),
    # ---- Telegram ----
    (
        "Telegram",
        KnowledgeEntry.KIND_PHRASE,
        "会员/星星交付注意（Telegram）",
        "1️⃣ 请提供您的 Telegram 用户名（@xxx），无需密码即可直充\n"
        "2️⃣ 充值完成后请打开设置核对会员或星星余额是否到账",
    ),
    # ---- Midjourney / Suno / Poe / MEGA ----
    (
        "Midjourney",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（midjourney会员）",
        "1️⃣ 请尽快登录核对会员套餐及额度是否已到账\n"
        "2️⃣ 核对无误后为了账号安全请及时修改密码",
    ),
    (
        "Suno",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（suno代充会员）",
        "1️⃣ 请尽快登录核对会员套餐及积分额度是否已到账\n"
        "2️⃣ 核对无误后为了账号安全请及时修改密码",
    ),
    (
        "Poe",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（代订阅-增加积分）",
        "1️⃣ 请尽快登录核对会员套餐及积分余额是否已到账\n"
        "2️⃣ 核对无误后为了账号安全请及时修改密码",
    ),
    (
        "MEGA",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（mega网盘会员）",
        "1️⃣ 请尽快登录核对 Pro 会员空间与流量额度是否已到账\n"
        "2️⃣ 核对无误后为了账号安全请及时修改密码",
    ),
    # ---- Boosty / DeviantArt / Itch / PayPal ----
    (
        "Boosty",
        KnowledgeEntry.KIND_PHRASE,
        "代订阅下单提醒（订阅作者）",
        "请发送要订阅的作者链接及金额截图，确认汇率报价后即可帮您代付，完成后请及时核对解锁状态。",
    ),
    (
        "DeviantArt",
        KnowledgeEntry.KIND_PHRASE,
        "代付/代订阅下单提醒",
        "请发送要订阅或购买的作品链接及金额截图，确认汇率报价后即可帮您代付，完成后请及时核对状态。",
    ),
    (
        "Itch",
        KnowledgeEntry.KIND_PHRASE,
        "代购作品下单提醒",
        "请发送要购买的作品链接及金额截图，确认汇率报价后即可帮您代购，完成后请及时核对下载状态。",
    ),
    (
        "PayPal",
        KnowledgeEntry.KIND_PHRASE,
        "代付下单提醒（PayPal）",
        "请发送收款方 PayPal 邮箱/付款链接及精确美金金额，核对无误后安排代付；转账完成后请及时和对方确认到账。",
    ),
    # ---- Hiccears ----
    (
        "Hiccears",
        KnowledgeEntry.KIND_PHRASE,
        "充余额交付注意（充hiccears余额）",
        "1️⃣ 尽快核对 Hiccears 余额是否到账\n"
        "2️⃣ 支付时建议使用欧美或日本节点，核对无误后建议修改密码",
    ),
    (
        "Hiccears",
        KnowledgeEntry.KIND_PHRASE,
        "独享卡付款注意（开visa充hiccears）",
        "1️⃣ 充值时请使用欧洲或美国 IP\n"
        "2️⃣ 卡片不支持透支，禁止超余额支付\n"
        "3️⃣ 请按教程操作",
    ),
    # ---- Duolingo / QuickQ / Veee 加速器 / Outlook ----
    (
        "Duolingo",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（多邻国会员）",
        "1️⃣ 家庭组请提供多邻国绑定邮箱或用户名，收到邀请链接后点击接受即可\n"
        "2️⃣ 个人组充值完成后请核对 Super 会员到期时间，无误后建议修改密码",
    ),
    (
        "QuickQ",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（代充会员）",
        "1️⃣ 充值完成后请退出客户端重新登录，核对会员到期时间是否已更新\n"
        "2️⃣ 如遇节点连不上可先切换线路或更新到最新版客户端",
    ),
    (
        "Veee 加速器",
        KnowledgeEntry.KIND_PHRASE,
        "会员交付注意（代订阅）",
        "1️⃣ 充值完成后请退出客户端重新登录，核对会员到期时间是否已更新\n"
        "2️⃣ 如遇节点连不上可先切换线路或更新到最新版客户端",
    ),
    (
        "Outlook",
        KnowledgeEntry.KIND_PHRASE,
        "账号交付注意（outlook邮箱）",
        "1️⃣ 尽量不要频繁切换 IP 登录\n"
        "2️⃣ 尽快登录邮箱核对正常，随后按教程修改密码并绑定自己的备用邮箱\n"
        "3️⃣ 24小时内不要换设备登录",
    ),
    # ---- 高频问答（FAQ）----
    (
        None,
        KnowledgeEntry.KIND_FAQ,
        "下单后多久能到账？",
        "客服在线期间一般 5–15 分钟内处理完成；如遇高峰期或平台风控排队会稍慢一点，处理完会第一时间通知您核对。",
    ),
    (
        None,
        KnowledgeEntry.KIND_FAQ,
        "独享 Visa 卡可以重复充值或超额消费吗？",
        "卡片严格按余额消费，不支持透支，禁止超过卡内余额扣款（否则可能触发风控扣费失败）；如需继续使用可联系客服确认是否支持续充。",
    ),
    (
        None,
        KnowledgeEntry.KIND_FAQ,
        "账号买完怎么防封？",
        "1️⃣ 尽量固定干净的欧美或日本节点，不要频繁切换地区 IP；\n"
        "2️⃣ 拿到号后 24 小时内不要频繁换设备登录；\n"
        "3️⃣ 核对无误后及时改密码并按教程绑定自己的邮箱/2FA。",
    ),
    (
        "ChatGPT / OpenAI",
        KnowledgeEntry.KIND_FAQ,
        "Plus / Pro 会员和 OpenAI API 余额通用吗？",
        "不通用。ChatGPT Plus/Pro 是在网页/App 聊天使用的会员；OpenAI API 余额是给开发者/第三方工具调用接口用的，两者分开计费。",
    ),
    (
        "Apple",
        KnowledgeEntry.KIND_FAQ,
        "买来的苹果 ID 可以在手机「设置」里登录吗？",
        "绝对不要在手机「设置」里登录 iCloud，只能在桌面蓝色 App Store 里登录下载软件，否则可能导致锁机风险。",
    ),
]


def backup_sqlite() -> Path | None:
    db_path = BACKEND_DIR / "data" / "backend.sqlite3"
    if not db_path.exists():
        return None
    backup_dir = REPO_ROOT / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = backup_dir / f"backend-pre-kb-{ts}.sqlite3"
    src = sqlite3.connect(str(db_path))
    dst = sqlite3.connect(str(backup_path))
    try:
        with dst:
            src.backup(dst)
    finally:
        dst.close()
        src.close()
    return backup_path


def find_platform(name: str | None) -> Platform | None:
    if name is None:
        return None
    p = Platform.objects.filter(name__iexact=name).first()
    if p:
        return p
    return Platform.objects.filter(name__icontains=name).first()


def run_sync(dry_run: bool) -> list[str]:
    logs: list[str] = []
    with transaction.atomic():
        # 1. 归位 [通用] 中放错平台的 4 篇教程
        moves = [
            ("ChatGPT 修改绑定邮箱教程", "ChatGPT / OpenAI"),
            ("ChatGPT 绑定2fa谷歌验证器教程", "ChatGPT / OpenAI"),
            ("chatgpt登录教程", "ChatGPT / OpenAI"),
            ("关于多邻国super会员的一些问题", "Duolingo"),
        ]
        for title, target_name in moves:
            target = find_platform(target_name)
            if not target:
                continue
            qs = KnowledgeEntry.objects.filter(platform__isnull=True, title=title)
            cnt = qs.update(platform=target)
            if cnt:
                logs.append(f"归位教程：「{title}」通用 → {target.name}")

        # 2. 清理 ChatGPT / OpenAI 下重复的「Chatgpt和openai修改密码教程」
        gpt_p = find_platform("ChatGPT / OpenAI")
        if gpt_p:
            dups = list(
                KnowledgeEntry.objects.filter(
                    platform=gpt_p, kind=KnowledgeEntry.KIND_TUTORIAL, title="Chatgpt和openai修改密码教程"
                ).order_by("id")
            )
            if len(dups) > 1:
                for extra in dups[1:]:
                    extra.delete()
                logs.append(f"删除重复教程：「Chatgpt和openai修改密码教程」（保留 1 条，删除 {len(dups) - 1} 条）")

            # 清理与账号格式页签重复的快捷语
            del_cnt, _ = KnowledgeEntry.objects.filter(
                platform=gpt_p, kind=KnowledgeEntry.KIND_PHRASE, title="【chatgpt普通号格式】"
            ).delete()
            if del_cnt:
                logs.append("删除重复快捷语：[ChatGPT / OpenAI] 「【chatgpt普通号格式】」（已有账号格式页签）")

        google_p = find_platform("Google")
        if google_p:
            del_cnt, _ = KnowledgeEntry.objects.filter(
                platform=google_p, kind=KnowledgeEntry.KIND_PHRASE, title="【1】账号格式"
            ).delete()
            if del_cnt:
                logs.append("删除重复快捷语：[Google] 「【1】账号格式」（已有账号格式页签）")

        # 3. 批量补充空缺快捷语和常见问题（幂等跳过已存在）
        added = 0
        for pname, kind, title, content in ENTRIES_TO_ADD:
            plat = find_platform(pname)
            if pname is not None and plat is None:
                logs.append(f"跳过（未找到平台 {pname}）：{title}")
                continue
            exists = KnowledgeEntry.objects.filter(platform=plat, kind=kind, title=title).exists()
            if exists:
                continue
            KnowledgeEntry.objects.create(
                platform=plat,
                kind=kind,
                title=title,
                content=content,
                url="",
                tutorials=[],
            )
            label = "问答" if kind == KnowledgeEntry.KIND_FAQ else "快捷语"
            logs.append(f"新增{label}：[{plat.name if plat else '通用'}] {title}")
            added += 1

        if added:
            logs.append(f"本次共新增 {added} 条快捷语/问答")

        if dry_run:
            transaction.set_rollback(True)

    return logs


def main() -> None:
    parser = argparse.ArgumentParser(description="教程+话术批量整理与补全脚本")
    parser.add_argument("--dry-run", action="store_true", help="仅预览变更，不写入数据库")
    args = parser.parse_args()

    if not args.dry_run:
        bak = backup_sqlite()
        if bak:
            print(f"[备份完成] {bak}")
            print(f"[回退命令] cp {bak} {BACKEND_DIR / 'data' / 'backend.sqlite3'} && systemctl restart xinhuo-backend")

    logs = run_sync(dry_run=args.dry_run)
    prefix = "[预览模式 - 未写入]" if args.dry_run else "[同步完成]"
    print(f"\n{prefix} 共执行 {len(logs)} 项操作：")
    for line in logs:
        print(f"  - {line}")
    if not logs:
        print("  （全部条目均已存在，无需变更）")


if __name__ == "__main__":
    main()
