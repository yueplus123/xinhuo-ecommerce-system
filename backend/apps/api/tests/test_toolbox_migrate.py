from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


def _migrate(target):
    ex = MigrationExecutor(connection)
    ex.loader.build_graph()
    ex.migrate([target] if target else ex.loader.graph.leaf_nodes())
    return ex.loader.project_state([target] if target else ex.loader.graph.leaf_nodes()).apps


class MovePlatformAccountsTest(TransactionTestCase):
    def tearDown(self):
        _migrate(None)

    def test_move(self):
        apps = _migrate(("catalog", "0092_toolbox"))
        PA = apps.get_model("catalog", "PlatformAccount")
        PA.objects.create(name="汇通", account="a", password="p", url="https://h.com", note="主户", sort_order=0)
        PA.objects.create(name="2fa码 通用网址", account="2fa码 通用网址", password="x", url="https://2fa.run/", sort_order=1)
        PA.objects.create(name="cc switch 下载", account="x", password="x", url="https://ccswitch.io/zh/download", sort_order=2)
        apps = _migrate(("catalog", "0093_toolbox_card_platforms"))
        Card = apps.get_model("catalog", "ToolboxCardPlatform")
        Site = apps.get_model("catalog", "ToolboxSite")
        self.assertEqual(list(Card.objects.values_list("name", "password", "note")), [("汇通", "p", "主户")])
        self.assertEqual(sorted(Site.objects.values_list("category", "url")),
                         [("2FA", "https://2fa.run/"), ("软件下载", "https://ccswitch.io/zh/download")])


class RemoveToolboxTest(TransactionTestCase):
    """0096：账号格式 → 教程+话术，工具网址 → 虚拟卡平台，渠道 / 货源删除。"""

    def tearDown(self):
        _migrate(None)

    def test_move(self):
        apps = _migrate(("catalog", "0095_supplier_custom_name"))
        Platform = apps.get_model("catalog", "Platform")
        pf = Platform.objects.create(name="Fanbox")
        Fmt = apps.get_model("catalog", "ToolboxFormat")
        Fmt.objects.all().delete()
        Fmt.objects.create(category="fanbox", name="fanbox号", format="邮箱----密码", example="a----b", note="n", sort_order=0)
        Fmt.objects.create(category="常用", name="通用号", format="账号----密码", sort_order=1)
        Card = apps.get_model("catalog", "ToolboxCardPlatform")
        Card.objects.all().delete()
        Card.objects.create(name="汇通", account="a", password="p", sort_order=0)
        Site = apps.get_model("catalog", "ToolboxSite")
        Site.objects.all().delete()
        Site.objects.create(category="2FA", name="2FA", url="https://2fa.run/", note="验证码", sort_order=0)
        apps.get_model("catalog", "ToolboxChannel").objects.create(name="1688", account="a", password="p")
        apps.get_model("catalog", "SupplierShop").objects.create(url="https://shop.example")

        apps = _migrate(None)
        Entry = apps.get_model("catalog", "KnowledgeEntry")
        rows = list(Entry.objects.filter(kind="format").order_by("sort_order")
                    .values_list("platform_id", "title", "content", "example", "note"))
        self.assertEqual(rows, [(pf.id, "fanbox号", "邮箱----密码", "a----b", "n"), (None, "通用号", "账号----密码", "", "")])
        Card = apps.get_model("catalog", "ToolboxCardPlatform")
        self.assertEqual(list(Card.objects.order_by("sort_order").values_list("category", "name", "url", "password", "note")),
                         [("虚拟卡", "汇通", "", "p", ""), ("2FA", "2FA", "https://2fa.run/", "", "验证码")])
        tables = connection.introspection.table_names()
        for t in ("catalog_toolboxsite", "catalog_toolboxformat", "catalog_toolboxchannel",
                  "catalog_suppliershop", "catalog_supplierproduct"):
            self.assertNotIn(t, tables)
