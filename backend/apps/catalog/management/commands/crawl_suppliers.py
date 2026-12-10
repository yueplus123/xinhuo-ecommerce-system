"""每天 07:00：抓取所有开启了「自动抓取」的发卡网（渠道货源）。

    python backend/manage.py crawl_suppliers            # 全部
    python backend/manage.py crawl_suppliers --shop 3   # 只抓一家
"""

from django.core.management.base import BaseCommand

from backend.apps.catalog.supplier_crawl import crawl_all


class Command(BaseCommand):
    help = "抓取渠道货源（发卡网商品、价格、库存、收款方式）"

    def add_arguments(self, parser):
        parser.add_argument("--shop", type=int, action="append", help="只抓指定 ID 的店铺，可重复")

    def handle(self, *args, **opts):
        st = crawl_all(opts.get("shop"))
        self.stdout.write(f"{st['finished_at']} 渠道抓取：{st['ok']}/{st['total']} 家成功，共 {st['products']} 个商品")
        for f in st["failed"]:
            self.stdout.write(f"  ✕ {f['name']}：{f['error']}（连续 {f['streak']} 次）")
