from django.db import migrations, models
import django.db.models.deletion


def seed_initial_formats(apps, schema_editor):
    """一次性将现有的账号格式(kind='format')复制一份到 CEO 独立表作为初始数据，此后两边完全独立。"""
    KnowledgeEntry = apps.get_model("catalog", "KnowledgeEntry")
    CeoAccountFormat = apps.get_model("catalog", "CeoAccountFormat")
    if CeoAccountFormat.objects.exists():
        return
    for e in KnowledgeEntry.objects.filter(kind="format").order_by("platform_id", "sort_order", "id"):
        CeoAccountFormat.objects.create(
            platform_id=e.platform_id,
            kind="format",
            title=e.title,
            content=e.content,
            sort_order=e.sort_order,
        )


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0099_procurementchannel"),
    ]

    operations = [
        migrations.CreateModel(
            name="CeoAccountFormat",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "kind",
                    models.CharField(
                        choices=[("format", "账号格式"), ("phrase", "交付/售后话术")],
                        db_index=True,
                        default="format",
                        max_length=16,
                        verbose_name="类型",
                    ),
                ),
                ("title", models.CharField(max_length=300, verbose_name="标题")),
                ("content", models.TextField(blank=True, default="", verbose_name="内容")),
                ("sort_order", models.PositiveIntegerField(default=0, verbose_name="排序")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="创建时间")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="修改时间")),
                (
                    "platform",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="ceo_account_formats",
                        to="catalog.platform",
                        verbose_name="平台",
                    ),
                ),
            ],
            options={
                "verbose_name": "CEO账号格式",
                "verbose_name_plural": "CEO账号格式",
                "ordering": ["platform_id", "kind", "sort_order", "id"],
            },
        ),
        migrations.RunPython(seed_initial_formats, migrations.RunPython.noop),
    ]
