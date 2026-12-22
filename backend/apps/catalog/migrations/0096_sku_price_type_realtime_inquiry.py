from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0095_supplier_custom_name"),
    ]

    operations = [
        migrations.AlterField(
            model_name="sku",
            name="price_type",
            field=models.CharField(
                blank=True,
                choices=[
                    ("cny_single", "单一人民币"),
                    ("usd_single", "美金（单一）"),
                    ("usd_tier", "美金（多档）"),
                    ("package", "套餐"),
                    ("jpy_recharge", "日元充值"),
                    ("usd_proxy", "按美金代付收费"),
                    ("realtime_inquiry", "实时价格 请咨询"),
                ],
                default="",
                max_length=20,
                verbose_name="价格类型",
            ),
        ),
    ]
