import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from backend.apps.catalog import payment_notify


class PaymentNotifyTests(TestCase):
    def setUp(self):
        self.u = get_user_model().objects.create_user("zy", password="x", is_staff=True, first_name="张越")
        self.c = APIClient()
        self.c.force_authenticate(self.u)

    def post(self):
        return self.c.post("/api/payment-records/batch-submit/", {
            "batch_id": "b1",
            "channels": ["千牛", "咸鱼/得物", "退款项", "拉卡拉"],
            "order_md_0": "12-07", "order_count_0": "12", "amount_0": "1280", "note_0": "",
            "order_md_1": "12-07", "order_count_1": "3", "amount_1": "360", "note_1": "补昨天的",
            "order_md_2": "12-07", "order_count_2": "1", "amount_2": "50", "note_2": "",
            "order_md_3": "12-07", "order_count_3": "", "amount_3": "", "note_3": "",
        })

    @mock.patch.dict(os.environ, {"PAYMENT_WECOM_WEBHOOK_URL": "https://hook"})
    @mock.patch("backend.apps.catalog.payment_notify.threading.Thread")
    def test_push_on_submit(self, Thread):
        with mock.patch("backend.apps.catalog.payment_notify.send_markdown") as sm:
            Thread.side_effect = lambda target, daemon: mock.Mock(start=target)
            r = self.post()
        self.assertEqual(r.data["created"], 3)
        url, md = sm.call_args[0]
        self.assertEqual(url, "https://hook")
        print("\n" + md)
        self.assertIn("**收款录入** · 张越", md)
        self.assertIn("> 淘宝 12 单 · ¥1,280.00", md)
        self.assertIn("备注：补昨天的", md)
        self.assertIn("退款 1 单 · -¥50.00", md)
        self.assertIn("合计 **15 单 · ¥1,640.00**，退款 ¥50.00，净额 **¥1,590.00**", md)
        self.assertIn("没有上传截图", md)
        self.assertIn("📊 **本月 GMV ¥1,590.00**", md)

    def test_no_webhook_no_push(self):
        with mock.patch.dict(os.environ, {"PAYMENT_WECOM_WEBHOOK_URL": ""}), \
                mock.patch("backend.apps.catalog.payment_notify.send_markdown") as sm:
            self.post()
        sm.assert_not_called()
