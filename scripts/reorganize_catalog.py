#!/usr/bin/env python3
"""一次性商品目录层级整理脚本（带 SQLite 在线备份 + 事务保护 + 幂等）。

用法：
    cd /var/www/xinhuo/app
    PYTHONPATH=. .venv/bin/python scripts/reorganize_catalog.py --dry-run   # 仅预览
    PYTHONPATH=. .venv/bin/python scripts/reorganize_catalog.py             # 备份并正式执行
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
from backend.apps.catalog.models import Business, Platform, SKU  # noqa: E402


PLATFORM_RENAMES = {
    23: "Fanbox",
    24: "Pixiv",
    25: "Booth",
    26: "Patreon",
    27: "ChatGPT / OpenAI",
    29: "Apple",
    30: "Google",
    31: "Duolingo",
    32: "FANZA",
    33: "Telegram",
    34: "Fantia",
    35: "引力圈",
    36: "X 推特",
    37: "Ci-en",
    38: "Claude",
    39: "DLsite",
    40: "Gumroad",
    41: "MEGA",
    42: "OnlyFans",
    43: "YouTube",
    44: "DMM",
    45: "Cursor",
    46: "Itch",
    47: "Outlook",
    48: "Boosty",
    49: "Discord",
    50: "Midjourney",
    51: "Netflix",
    52: "PayPal",
    53: "Suno",
    54: "PictSpace",
    55: "Myfans",
    56: "Fansly",
    57: "Hiccears",
    58: "Fansky",
    59: "Veee 加速器",
    60: "SubscribeStar 订阅星",
    61: "DeviantArt",
    62: "QuickQ",
    63: "OpenRouter",
    64: "Poe",
    65: "镜像综合AI网站",
}


def backup_sqlite() -> Path | None:
    db_path = BACKEND_DIR / "data" / "backend.sqlite3"
    if not db_path.exists():
        return None
    backup_dir = REPO_ROOT / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = backup_dir / f"backend-pre-reorg-{ts}.sqlite3"
    src = sqlite3.connect(str(db_path))
    dst = sqlite3.connect(str(backup_path))
    try:
        with dst:
            src.backup(dst)
    finally:
        dst.close()
        src.close()
    return backup_path


def get_or_create_biz(platform: Platform, name: str, status: str = Business.STATUS_ON_SALE) -> Business:
    biz = Business.objects.filter(platform=platform, name=name).first()
    if biz:
        return biz
    return Business.objects.create(platform=platform, name=name, status=status)


def move_sku_by_name(from_biz_id: int, sku_name: str, to_biz: Business, logs: list[str]) -> None:
    sku = SKU.objects.filter(business_id=from_biz_id, name=sku_name).first()
    if not sku:
        return
    old_biz_name = sku.business.name
    sku.business = to_biz
    sku.save(update_fields=["business"])
    logs.append(f"移动档位「{sku.name}」：{old_biz_name} → {to_biz.name}")


def run_reorg(dry_run: bool) -> list[str]:
    logs: list[str] = []

    with transaction.atomic():
        # 1. Fanbox [23]: 共享fanbox号 → fanbox账号 [165]; fanbox作品下载 拆为独立业务
        fanbox = Platform.objects.filter(pk=23).first()
        fanbox_acc = Business.objects.filter(pk=165).first()
        if fanbox and fanbox_acc:
            move_sku_by_name(163, "共享fanbox号", fanbox_acc, logs)
            if SKU.objects.filter(business_id=163, name="fanbox作品下载").exists():
                dl_biz = get_or_create_biz(fanbox, "fanbox作品下载")
                move_sku_by_name(163, "fanbox作品下载", dl_biz, logs)

        # 2. Apple [29]: 共享苹果id [225] 合并进 苹果id [187]
        apple_id_biz = Business.objects.filter(pk=187).first()
        shared_apple_biz = Business.objects.filter(pk=225).first()
        if apple_id_biz and shared_apple_biz:
            moved = shared_apple_biz.skus.update(business=apple_id_biz)
            if moved:
                logs.append(f"合并业务「{shared_apple_biz.name}」的 {moved} 个档位 → 「{apple_id_biz.name}」")
            if not shared_apple_biz.skus.exists():
                shared_apple_biz.delete()
                logs.append("删除已合并的空业务「共享苹果id」")

        # 3. Duolingo [31]: 多邻国家庭组 [214] + 多邻国个人组 [215] → 多邻国会员
        duo_personal = Business.objects.filter(pk=215).first()
        duo_family = Business.objects.filter(pk=214).first()
        if duo_personal:
            if duo_personal.name != "多邻国会员":
                logs.append(f"业务改名：「{duo_personal.name}」→「多邻国会员」")
                duo_personal.name = "多邻国会员"
                duo_personal.save(update_fields=["name"])
            if duo_family:
                moved = duo_family.skus.update(business=duo_personal)
                if moved:
                    logs.append(f"合并业务「{duo_family.name}」的 {moved} 个档位 → 「多邻国会员」")
                if not duo_family.skus.exists():
                    duo_family.delete()
                    logs.append("删除已合并的空业务「多邻国家庭组」")

        # 4. 引力圈 [35]: 业务「卡券」[223] → 「引力币卡券」
        ylq_biz = Business.objects.filter(pk=223).first()
        if ylq_biz and ylq_biz.name == "卡券":
            ylq_biz.name = "引力币卡券"
            ylq_biz.save(update_fields=["name"])
            logs.append("业务改名：「卡券」→「引力币卡券」")

        # 5. ChatGPT [27] + openai [28] 合并为 ChatGPT / OpenAI
        chatgpt = Platform.objects.filter(pk=27).first()
        openai_p = Platform.objects.filter(pk=28).first()
        if chatgpt and openai_p:
            tags = list(openai_p.platform_tags.all())
            if tags:
                chatgpt.platform_tags.add(*tags)
            if openai_p.note and openai_p.note.strip() not in (chatgpt.note or ""):
                chatgpt.note = f"{chatgpt.note}\n{openai_p.note}".strip() if chatgpt.note else openai_p.note
                chatgpt.save(update_fields=["note"])
            kb_moved = openai_p.knowledge_entries.update(platform=chatgpt)
            if kb_moved:
                logs.append(f"迁移 openai 下的 {kb_moved} 条「教程+话术」→ ChatGPT / OpenAI")
            biz_moved = openai_p.businesses.update(platform=chatgpt)
            if biz_moved:
                logs.append(f"合并 openai 下的 {biz_moved} 个业务 → ChatGPT / OpenAI")
            if not openai_p.businesses.exists():
                openai_p.delete()
                logs.append("删除已合并的空平台「openai」")

        # 6. 统一「开 Visa 卡」为独立业务（X 推特 / OpenAI / Hiccears）
        x_platform = Platform.objects.filter(pk=36).first()
        if x_platform and SKU.objects.filter(business_id=181, name="开visa代充余额-任意金额").exists():
            x_visa = get_or_create_biz(x_platform, "开visa代充x api")
            move_sku_by_name(181, "开visa代充余额-任意金额", x_visa, logs)

        if chatgpt and SKU.objects.filter(business_id=180, name="开visa卡充余额-任意金额").exists():
            oai_visa = get_or_create_biz(chatgpt, "开visa卡充openai余额")
            move_sku_by_name(180, "开visa卡充余额-任意金额", oai_visa, logs)

        hic_platform = Platform.objects.filter(pk=57).first()
        if hic_platform and SKU.objects.filter(business_id=208, name="开visa充hiccears").exists():
            hic_visa = get_or_create_biz(hic_platform, "开visa充hiccears")
            move_sku_by_name(208, "开visa充hiccears", hic_visa, logs)

        # 7. 修正错别字
        pp_biz = Business.objects.filter(pk=224).first()
        if pp_biz and pp_biz.name == "paypay代付":
            pp_biz.name = "paypal代付"
            pp_biz.save(update_fields=["name"])
            logs.append("修正拼写：「paypay代付」→「paypal代付」")

        claude_sku = SKU.objects.filter(business_id=204, name="代20美金claude账号").first()
        if claude_sku:
            claude_sku.name = "带20美金claude账号"
            claude_sku.save(update_fields=["name"])
            logs.append("修正错别字：「代20美金claude账号」→「带20美金claude账号」")

        # 8. 统一平台名称大小写与拼写
        renamed_count = 0
        for pid, new_name in PLATFORM_RENAMES.items():
            p = Platform.objects.filter(pk=pid).first()
            if p and p.name != new_name:
                logs.append(f"平台改名：[{pid}] 「{p.name}」→「{new_name}」")
                p.name = new_name
                p.save(update_fields=["name"])
                renamed_count += 1
        if renamed_count:
            logs.append(f"共规范 {renamed_count} 个平台名称")

        if dry_run:
            transaction.set_rollback(True)

    return logs


def main() -> None:
    parser = argparse.ArgumentParser(description="整理商品目录层级（带自动备份）")
    parser.add_argument("--dry-run", action="store_true", help="仅预览变更，不写入数据库")
    args = parser.parse_args()

    if not args.dry_run:
        bak = backup_sqlite()
        if bak:
            print(f"[备份完成] {bak}")
            print(f"[回退命令] cp {bak} {BACKEND_DIR / 'data' / 'backend.sqlite3'} && systemctl restart xinhuo-backend")

    logs = run_reorg(dry_run=args.dry_run)
    prefix = "[预览模式 - 未写入]" if args.dry_run else "[整理完成]"
    print(f"\n{prefix} 共执行 {len(logs)} 项变更：")
    for line in logs:
        print(f"  - {line}")
    if not logs:
        print("  （所有层级已是最优状态，无需变更）")


if __name__ == "__main__":
    main()
