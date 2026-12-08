from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class MovePlatformAccountsTest(TransactionTestCase):
    def test_move(self):
        ex = MigrationExecutor(connection)
        ex.migrate([("catalog", "0092_toolbox")])
        apps = ex.loader.project_state([("catalog", "0092_toolbox")]).apps
        PA = apps.get_model("catalog", "PlatformAccount")
        PA.objects.create(name="汇通", account="a", password="p", url="https://h.com", note="主户", sort_order=0)
        PA.objects.create(name="2fa码 通用网址", account="2fa码 通用网址", password="x", url="https://2fa.run/", sort_order=1)
        PA.objects.create(name="cc switch 下载", account="x", password="x", url="https://ccswitch.io/zh/download", sort_order=2)
        ex = MigrationExecutor(connection)
        ex.loader.build_graph()
        ex.migrate(ex.loader.graph.leaf_nodes())
        from backend.apps.catalog.models import ToolboxCardPlatform, ToolboxSite
        self.assertEqual(list(ToolboxCardPlatform.objects.values_list("name", "password", "note")), [("汇通", "p", "主户")])
        self.assertEqual(sorted(ToolboxSite.objects.values_list("category", "url")),
                         [("2FA", "https://2fa.run/"), ("软件下载", "https://ccswitch.io/zh/download")])
