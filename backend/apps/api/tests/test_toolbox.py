from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from backend.apps.catalog.models import KnowledgeEntry


class CardPlatformTests(TestCase):
    """虚拟卡平台（原薪火工具箱的工具网址 + 虚拟卡平台合并）。"""

    def setUp(self):
        U = get_user_model()
        self.admin = APIClient(); self.admin.force_authenticate(U.objects.create_superuser("root", password="x"))
        self.staff = APIClient(); self.staff.force_authenticate(U.objects.create_user("s1", password="x", is_staff=True))

    def test_flow(self):
        r = self.admin.post("/api/manage/content/card-platforms/", {"category": "2FA", "name": "2FA", "url": "2fa.live", "note": ""}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["url"], "https://2fa.live")
        self.assertEqual(self.staff.post("/api/manage/content/card-platforms/", {}, format="json").status_code, 403)
        r = self.admin.post("/api/manage/content/card-platforms/", {"category": "虚拟卡", "name": "汇通", "account": "a", "password": "p"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        items = self.staff.get("/api/card-platforms/").data["items"]
        self.assertEqual([(i["category"], i["name"]) for i in items], [("2FA", "2FA"), ("虚拟卡", "汇通")])
        self.assertEqual(items[1]["password"], "p")
        self.assertEqual(self.staff.get("/api/toolbox/").status_code, 404)


class KnowledgeFormatTests(TestCase):
    """教程+话术里的「账号格式」。"""

    def setUp(self):
        U = get_user_model()
        self.admin = APIClient(); self.admin.force_authenticate(U.objects.create_superuser("root", password="x"))

    def test_create_and_validate(self):
        r = self.admin.post("/api/knowledge/", {"kind": "format", "title": "谷歌号", "content": ""}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.admin.post("/api/knowledge/", {
            "kind": "format", "title": "谷歌号", "content": "账号----密码----辅助邮箱",
            "example": "a@gmail.com----p----b@x.com", "note": "发货用",
        }, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.data["example"], r.data["note"]), ("a@gmail.com----p----b@x.com", "发货用"))
        # 别的类型不会存示例 / 备注
        r = self.admin.post("/api/knowledge/", {"kind": "faq", "title": "q", "content": "a", "note": "x"}, format="json")
        self.assertEqual(r.data["note"], "")
        # 迁移预置的 3 条账号格式已经搬进来
        self.assertGreaterEqual(KnowledgeEntry.objects.filter(kind="format").count(), 4)
