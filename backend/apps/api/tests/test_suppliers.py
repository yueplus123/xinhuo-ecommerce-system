import json
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from backend.apps.catalog import supplier_crawl as sc
from backend.apps.catalog.supplier_models import SupplierProduct, SupplierShop

DJK_HOME = """<html><head><title>首页 | 火之星苹果ID</title></head><body>
<a href="https://a.cn/buy/44"><div>美国区苹果ID【可下载】</div><span>¥4.00</span></a>
<a href="/buy/44">美国区苹果ID【可下载】 ¥4.00</a>
<a href="/buy/3"><b>香港区苹果ID</b> ￥ 6.50</a>
<a href="javascript:void(0)" onclick="x()"><div><span>缺货</span></div><img src="data:image/gif;base64,AAAA"><div><p>美区3美金礼品卡</p><div>¥<b>24.00</b></div></div></a>
<footer>Powered by @独角数卡.</footer></body></html>"""
DJK_BUY = """<html><title>x | y</title><span>¥ 4.00</span><del>¥ 0.00</del> 库存(1408)
<div class="btn pay-type active" data-type="zfbf2f" data-id="1" data-name="支付宝"></div></html>"""
DJK_BUY0 = DJK_BUY.replace("库存(1408)", "库存(0)")


def fake_http(routes):
    def _f(url, data=None, headers=None, timeout=None):
        for key, val in routes.items():
            if key in url:
                body = val(url, data) if callable(val) else val
                return 200, body if isinstance(body, str) else json.dumps(body)
        return 404, "not found"
    return _f


class CrawlerTests(TestCase):
    def test_classify_pay(self):
        self.assertEqual(sc.pay_codes(["支付包（手续费0.03％）", "USDT-TRC20", "OKPay-USDT", "微信支付"]), ["ali", "wx", "usdt"])
        self.assertEqual(sc.pay_codes(["Epay"]), ["ali"])
        self.assertEqual(sc.pay_codes(["神秘支付"]), ["other"])

    def test_dujiaoka(self):
        with mock.patch.object(sc, "_http", fake_http({"/buy/44": DJK_BUY, "/buy/3": DJK_BUY0, "a.cn/": DJK_HOME})), \
                mock.patch.object(sc.time, "sleep"):
            self.assertEqual(sc.detect("https://a.cn/"), "dujiaoka")
            r = sc.crawl_dujiaoka("https://a.cn/")
        self.assertEqual(r.name, "火之星苹果ID")
        self.assertEqual(r.pays, ["支付宝"])
        by = {i.name: i for i in r.items}
        self.assertEqual(by["美国区苹果ID【可下载】"].price, Decimal("4.00"))
        self.assertEqual(by["美国区苹果ID【可下载】"].qty, 1408)
        self.assertEqual(by["香港区苹果ID"].stock, "out")
        self.assertEqual(by["香港区苹果ID"].price, Decimal("6.50"))
        self.assertEqual(by["美区3美金礼品卡"].stock, "out")
        self.assertEqual(by["美区3美金礼品卡"].price, Decimal("24.00"))
        self.assertEqual(len(r.items), 3)

    def test_acg(self):
        com = {"code": 200, "msg": "success", "data": [
            {"id": 1375, "name": "谷歌 2FA", "price": "6.3", "stock": "没有库存", "hide": 0, "status": 1},
            {"id": 20, "name": "TG 老号", "price": "9.9", "stock": "120", "hide": 0, "status": 1},
            {"id": 21, "name": "隐藏的", "price": "1", "stock": "5", "hide": 1, "status": 1},
            {"id": 22, "name": "暂停下单", "price": "2", "stock": "50", "hide": 0, "status": 1, "order_paused": True},
            {"id": 23, "name": "非常多", "price": "3", "stock": "非常多", "stock_state": 4, "hide": 0, "status": 1},
            {"id": 24, "name": "快没了", "price": "3", "stock": "即将售罄", "stock_state": 1, "hide": 0, "status": 1},
        ]}
        pay = {"code": 200, "data": [{"name": "支付包（手续费0.03％）", "handle": "Epay"}, {"name": "USDT-TRC20", "handle": "BEpusdt"}]}
        routes = {"/user/api/index/commodity": com, "/user/api/index/pay": pay, "/api/v1/public/config": "<html>",
                  "x.cc/": "<title>购物 - 虾仁商城</title>"}
        with mock.patch.object(sc, "_http", fake_http(routes)):
            self.assertEqual(sc.detect("https://x.cc"), "acg_faka")
            r = sc.crawl_acg_faka("https://x.cc/")
        self.assertEqual(r.name, "虾仁商城")
        self.assertEqual([(i.name, i.stock, i.qty, i.url) for i in r.items],
                         [("谷歌 2FA", "out", 0, "/item/1375"), ("TG 老号", "in", 120, "/item/20"), ("暂停下单", "out", 50, "/item/22"),
                          ("非常多", "in", None, "/item/23"), ("快没了", "low", None, "/item/24")])
        self.assertEqual(sc.pay_codes(r.pays), ["ali", "usdt"])

    def test_dujiao_next(self):
        cfg = {"data": {"brand": {"site_name": "LaFLAME"}, "payment_channels": [
            {"id": 1, "name": "USDT(TRC20)", "channel_type": "bepusdt"}, {"id": 6, "name": "支付宝", "channel_type": "alipay"}]}}
        prods = {"data": [
            {"id": 137, "slug": "gpt", "title": {"zh-CN": "GPT 代充"}, "price_amount": "138.00", "stock_status": "in_stock",
             "is_sold_out": False, "payment_channel_ids": [1]},
            {"id": 138, "slug": "visa", "title": {"zh-CN": "日本VISA"}, "price_amount": "68", "stock_status": "out_of_stock",
             "is_sold_out": True, "payment_channel_ids": []},
        ], "pagination": {"page": 1, "total_page": 1}}
        with mock.patch.object(sc, "_http", fake_http({"/api/v1/public/config": cfg, "/api/v1/public/products": prods})):
            self.assertEqual(sc.detect("shop.x.xyz"), "dujiao_next")
            r = sc.crawl_dujiao_next("https://shop.x.xyz/")
        self.assertEqual(r.name, "LaFLAME")
        self.assertEqual(r.items[0].pays, ["USDT(TRC20)"])
        self.assertIsNone(r.items[1].pays)
        self.assertEqual(r.items[1].stock, "out")
        self.assertEqual(r.items[0].url, "/products/gpt")

    def test_16688(self):
        routes = {"/shopApi/shop/detail": {"code": 1, "data": {"name": "小猿精选"}},
                  "/shopApi/goods/list": {"code": 1, "data": {"list": [
                      {"goods_no": "G1", "name": "月卡", "price": 90, "stock_available_quantity": 11, "stock_available_status": "normal"},
                      {"goods_no": "G2", "name": "Plus", "price": 180, "stock_available_quantity": -1, "stock_available_status": ""}]}}}
        with mock.patch.object(sc, "_http", fake_http(routes)):
            self.assertEqual(sc.detect("https://www.16688.store/shop/AI2026"), "16688")
            r = sc.crawl_16688("https://www.16688.store/shop/AI2026")
        self.assertEqual(r.name, "小猿精选")
        self.assertEqual([(i.ext_id, i.stock, i.qty) for i in r.items], [("G1", "in", 11), ("G2", "in", None)])
        self.assertEqual(r.items[0].url, "https://www.16688.com.cn/goods/G1")

    def test_save_changes(self):
        shop = SupplierShop.objects.create(url="https://a.cn")
        R = sc.Result
        I = sc.Item
        sc.save_result(shop, R(kind="dujiaoka", name="A", pays=["支付宝"], items=[
            I("1", "苹果ID", Decimal("4")), I("2", "礼品卡", Decimal("24"), "out"), I("3", "旧商品", Decimal("1"))]))
        self.assertEqual(SupplierProduct.objects.exclude(change="").count(), 0)  # 第一次抓不算变化
        shop.refresh_from_db()
        sc.save_result(shop, R(kind="dujiaoka", name="A", items=[
            I("1", "苹果ID", Decimal("3.5")), I("2", "礼品卡", Decimal("24")), I("4", "新商品", Decimal("8"))]))
        ch = dict(SupplierProduct.objects.values_list("ext_id", "change"))
        self.assertEqual(ch, {"1": "dn", "2": "restock", "3": "", "4": "new"})
        self.assertFalse(SupplierProduct.objects.get(ext_id="3").active)
        self.assertEqual(SupplierProduct.objects.get(ext_id="1").prev_price, Decimal("4"))

    def test_crawl_failure_recorded(self):
        shop = SupplierShop.objects.create(url="https://dead.cn")
        with mock.patch.object(sc, "_http", side_effect=sc.CrawlError("打不开（timed out）")), \
                mock.patch.object(sc, "STATUS_FILE", sc.Path(self._tmp()) / "s.json"):
            st = sc.crawl_all()
        shop.refresh_from_db()
        self.assertEqual(shop.fail_streak, 1)
        self.assertIn("打不开", shop.last_error)
        self.assertEqual(st["failed"][0]["streak"], 1)

    def _tmp(self):
        import tempfile
        d = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        return d


class SupplierApiTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.staff = APIClient()
        self.staff.force_authenticate(U.objects.create_user("s", password="x", is_staff=True))
        self.admin = APIClient()
        self.admin.force_authenticate(U.objects.create_superuser("root", password="x"))
        a = SupplierShop.objects.create(url="https://a.cn", name="火之星", pay_methods=["支付宝"])
        b = SupplierShop.objects.create(url="https://b.xyz", name="LaFLAME", pay_methods=["支付宝", "USDT"])
        SupplierProduct.objects.create(shop=a, ext_id="1", name="美国区苹果ID", price=Decimal("4"), url="/buy/1")
        SupplierProduct.objects.create(shop=a, ext_id="2", name="美区礼品卡", price=Decimal("24"), stock="out")
        SupplierProduct.objects.create(shop=b, ext_id="3", name="美区 GPT 代充", price=Decimal("138"), pay_methods=["USDT"])
        SupplierProduct.objects.create(shop=b, ext_id="4", name="美区 Apple ID", price=Decimal("6"))

    def test_search(self):
        d = self.staff.get("/api/suppliers/products/", {"q": "美区"}).data
        self.assertEqual([r["name"] for r in d["rows"]], ["美国区苹果ID", "美区 Apple ID"])  # 同义词 + 默认只看能付款/有货
        self.assertEqual(d["rows"][0]["url"], "https://a.cn/buy/1")
        d = self.staff.get("/api/suppliers/products/", {"q": "美区", "only_pay": "0", "only_in": "0", "sort": "desc"}).data
        self.assertEqual([r["price"] for r in d["rows"]], [138.0, 6.0, 4.0, 24.0])  # 缺货排最后
        self.assertEqual(d["rows"][0]["pays"], ["usdt"])

    def test_manage(self):
        r = self.admin.post("/api/manage/suppliers/shops/", {"url": "ios165.cn", "note": "苹果"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["url"], "https://ios165.cn")
        self.assertEqual(self.staff.get("/api/manage/suppliers/shops/").status_code, 403)
        with mock.patch("backend.apps.api.supplier_views.crawl_all") as m:
            r = self.admin.post(f"/api/manage/suppliers/shops/{r.data['id']}/crawl/")
            self.assertTrue(r.data["started"])
