from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0097_knowledge_format_and_migrate_toolbox"),
    ]

    operations = [
        migrations.CreateModel(
            name="KaquanGuide",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("category", models.CharField(blank=True, default="", max_length=50, verbose_name="分类")),
                ("title", models.CharField(max_length=150, verbose_name="商品/账号名称")),
                ("account_format", models.CharField(blank=True, default="", max_length=500, verbose_name="账号格式")),
                ("steps", models.TextField(blank=True, default="", verbose_name="安装/使用步骤")),
                ("note", models.TextField(blank=True, default="", verbose_name="注意事项")),
                ("sort_order", models.PositiveIntegerField(default=0, verbose_name="排序")),
            ],
            options={
                "verbose_name": "91卡券说明",
                "verbose_name_plural": "91卡券说明",
                "ordering": ["sort_order", "id"],
            },
        ),
    ]
