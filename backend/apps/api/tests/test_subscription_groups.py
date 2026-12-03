from datetime import date
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from backend.apps.catalog.models import SubscriptionPlatformOption, SubscriptionReminder

TODAY = date(2026, 12, 3)


@mock.patch("django.utils.timezone.localdate", return_value=TODAY)
class SubscriptionGroupTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.u = U.objects.create_user("s", password="x", is_staff=True)
        self.other = U.objects.create_user("o", password="x", is_staff=True)
        gpt = SubscriptionPlatformOption.objects.create(name="gpt")
        for label, d, user in [
            ("今天", date(2026, 12, 3), self.u),
            ("昨天过期", date(2026, 12, 2), self.u),
            ("两月前", date(2026, 10, 3), self.u),
            ("刚好三月", date(2026, 9, 3), self.u),
            ("三月以上", date(2026, 9, 2), self.u),
            ("半年前", date(2026, 6, 1), self.u),
            ("明天", date(2026, 12, 4), self.u),
            ("下月", date(2027, 1, 5), self.u),
            ("别人的", date(2026, 12, 2), self.other),
        ]:
            SubscriptionReminder.objects.create(wechat_label=label, platform_option=gpt, next_reminder_at=d, user=user)
        self.c = APIClient()
        self.c.force_authenticate(self.u)

    def names(self, group, **extra):
        r = self.c.get("/api/subscription-reminders/", {"group": group, **extra})
        return [x["wechat_label"] for x in r.data["results"]], r.data["group_counts"]

    def test_groups(self, _):
        n, counts = self.names("today")
        self.assertEqual(n, ["今天"])
        self.assertEqual(counts, {"today": 1, "overdue": 3, "upcoming": 2, "long": 2})
        self.assertEqual(self.names("overdue")[0], ["昨天过期", "两月前", "刚好三月"])
        self.assertEqual(self.names("upcoming")[0], ["明天", "下月"])
        self.assertEqual(self.names("long")[0], ["三月以上", "半年前"])
        # 不带 group：全部，按日期升序
        r = self.c.get("/api/subscription-reminders/")
        self.assertEqual(r.data["count"], 8)

    def test_search_counts(self, _):
        n, counts = self.names("overdue", q="前")
        self.assertEqual(n, ["两月前"])
        self.assertEqual(counts, {"today": 0, "overdue": 1, "upcoming": 0, "long": 1})
