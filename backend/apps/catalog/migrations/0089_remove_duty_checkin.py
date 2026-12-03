# 删除「备忘打卡」模块（DutyTask / DutyRecord / DutyLeave / DutySettings）

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0088_remove_service_monitor"),
    ]

    operations = [
        migrations.DeleteModel(name="DutyRecord"),
        migrations.DeleteModel(name="DutyLeave"),
        migrations.DeleteModel(name="DutySettings"),
        migrations.DeleteModel(name="DutyTask"),
    ]
