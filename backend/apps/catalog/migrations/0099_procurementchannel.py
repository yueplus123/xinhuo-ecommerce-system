from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0098_kaquanguide"),
    ]

    operations = [
        migrations.CreateModel(
            name="ProcurementChannel",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(blank=True, default="", max_length=160, verbose_name="店铺名")),
                ("url", models.CharField(blank=True, default="", max_length=500, verbose_name="网址")),
                ("category", models.CharField(blank=True, db_index=True, default="", max_length=100, verbose_name="分类")),
                ("account", models.CharField(blank=True, default="", max_length=200, verbose_name="账号")),
                ("password", models.CharField(blank=True, default="", max_length=200, verbose_name="密码")),
                ("purchased_items", models.JSONField(blank=True, default=list, verbose_name="在本店买过的商品")),
                ("note", models.TextField(blank=True, default="", verbose_name="备注")),
                ("is_preferred", models.BooleanField(default=False, verbose_name="优先推荐")),
                ("is_blacklisted", models.BooleanField(default=False, verbose_name="已拉黑")),
                ("sort_order", models.PositiveIntegerField(default=0, verbose_name="排序")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="创建时间")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="更新时间")),
            ],
            options={
                "verbose_name": "采购渠道",
                "verbose_name_plural": "采购渠道",
                "ordering": ["sort_order", "id"],
            },
        ),
    ]
