"""渠道货源：各家发卡网（独角数卡 / 新版独角数卡 / 异次元 / 16688）的商品、价格、库存、收款方式。

每天 07:00 由 `manage.py crawl_suppliers` 抓取一次，职员在「薪火工具箱 → 货源」里按关键词比价。
"""

from django.db import models


class SupplierShop(models.Model):
    class Kind(models.TextChoices):
        UNKNOWN = "", "待识别"
        DUJIAOKA = "dujiaoka", "独角数卡"
        DUJIAO_NEXT = "dujiao_next", "新版独角数卡"
        ACG_FAKA = "acg_faka", "异次元"
        S16688 = "16688", "16688 店铺"

    url = models.CharField(max_length=300, verbose_name="网址")
    note = models.CharField(max_length=300, blank=True, verbose_name="备注")
    custom_name = models.CharField(max_length=120, blank=True, verbose_name="店铺名（手动）")  # 填了就用它，不用抓到的
    enabled = models.BooleanField(default=True, verbose_name="自动抓取")
    sort_order = models.PositiveIntegerField(default=0)

    # 以下由抓取程序写入
    kind = models.CharField(max_length=20, blank=True, default="", choices=Kind.choices)
    name = models.CharField(max_length=120, blank=True, verbose_name="店铺名")
    pay_methods = models.JSONField(default=list, blank=True)  # 网站读到的原始名称，如 ["支付宝", "USDT-TRC20"]
    last_run_at = models.DateTimeField(null=True, blank=True)
    last_ok_at = models.DateTimeField(null=True, blank=True)
    last_error = models.CharField(max_length=300, blank=True)
    fail_streak = models.PositiveIntegerField(default=0)
    product_count = models.PositiveIntegerField(default=0)
    in_stock_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    @property
    def display_name(self) -> str:
        return self.custom_name or self.name

    def __str__(self) -> str:
        return self.display_name or self.url


class SupplierProduct(models.Model):
    class Stock(models.TextChoices):
        IN = "in", "有货"
        LOW = "low", "库存紧张"
        OUT = "out", "缺货"

    shop = models.ForeignKey(SupplierShop, on_delete=models.CASCADE, related_name="products")
    ext_id = models.CharField(max_length=80)  # 对方网站的商品编号
    name = models.CharField(max_length=300)
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    stock = models.CharField(max_length=8, choices=Stock.choices, default=Stock.IN)
    stock_qty = models.IntegerField(null=True, blank=True)  # 读到具体数量时才有
    url = models.CharField(max_length=500, blank=True)
    pay_methods = models.JSONField(null=True, blank=True)  # 为空 = 跟店铺一致；新版独角数卡能细到每个商品
    active = models.BooleanField(default=True)  # 最近一次抓取还在 = True
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    # 最近一次变化：new 新上架 / restock 补货 / dn 降价 / up 涨价
    change = models.CharField(max_length=8, blank=True)
    change_date = models.DateField(null=True, blank=True)
    prev_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["shop_id", "price"]
        constraints = [models.UniqueConstraint(fields=("shop", "ext_id"), name="catalog_supplier_product_uniq")]
        indexes = [models.Index(fields=["active", "stock"])]

    def __str__(self) -> str:
        return self.name
