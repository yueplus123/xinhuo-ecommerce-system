from django.db import migrations, models


ALIAS_MAP = (
    (("苹果", "apple", "ios", "icloud", "id"), ("apple",)),
    (("谷歌", "gmail", "google"), ("google",)),
    (("chatgpt", "gpt", "openai"), ("chatgpt", "openai")),
    (("推特", "twitter", "x "), ("x 推特", "twitter")),
    (("claude",), ("claude",)),
    (("fanbox",), ("fanbox",)),
    (("telegram", "tg", "飞机", "电报"), ("telegram",)),
    (("outlook", "微软"), ("outlook",)),
    (("pixiv",), ("pixiv",)),
    (("discord",), ("discord",)),
    (("netflix", "奈飞"), ("netflix",)),
    (("youtube", "油管"), ("youtube",)),
    (("duolingo", "多邻国"), ("duolingo",)),
    (("midjourney",), ("midjourney",)),
    (("cursor",), ("cursor",)),
)


def _match_platform(category: str, platforms):
    cat = (category or "").strip().lower()
    if not cat:
        return None
    # 1. 直接名称包含匹配
    for p in platforms:
        pn = (p.name or "").strip().lower()
        if pn and (pn in cat or cat in pn):
            return p
    # 2. 常用中英文别名匹配
    for cat_keys, plat_keys in ALIAS_MAP:
        if any(k in cat for k in cat_keys):
            for p in platforms:
                pn = (p.name or "").strip().lower()
                if any(pk in pn for pk in plat_keys):
                    return p
    return None


def migrate_toolbox_formats(apps, schema_editor):
    ToolboxFormat = apps.get_model("catalog", "ToolboxFormat")
    KnowledgeEntry = apps.get_model("catalog", "KnowledgeEntry")
    Platform = apps.get_model("catalog", "Platform")

    platforms = list(Platform.objects.all().order_by("id"))
    for idx, tf in enumerate(ToolboxFormat.objects.all().order_by("sort_order", "id")):
        platform = _match_platform(tf.category, platforms)
        parts = [(tf.format or "").strip()]
        if (tf.example or "").strip():
            parts.append(f"例：{tf.example.strip()}")
        if (tf.note or "").strip():
            parts.append(tf.note.strip())
        content = "\n".join(p for p in parts if p)
        if not content:
            continue
        title = (tf.name or "").strip() or (tf.category or "账号格式").strip()
        exists = KnowledgeEntry.objects.filter(
            platform=platform, kind="format", title=title, content=content
        ).exists()
        if not exists:
            KnowledgeEntry.objects.create(
                platform=platform,
                kind="format",
                title=title,
                content=content,
                url="",
                tutorials=[],
                sort_order=idx,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0096_sku_price_type_realtime_inquiry"),
    ]

    operations = [
        migrations.AlterField(
            model_name="knowledgeentry",
            name="kind",
            field=models.CharField(
                choices=[
                    ("faq", "问答"),
                    ("tutorial", "教程"),
                    ("phrase", "快捷语"),
                    ("format", "账号格式"),
                ],
                db_index=True,
                max_length=16,
                verbose_name="类型",
            ),
        ),
        migrations.RunPython(migrate_toolbox_formats, migrations.RunPython.noop),
    ]
