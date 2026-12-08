from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from backend.apps.catalog.models import ToolboxFormat


class ToolboxTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.admin = APIClient(); self.admin.force_authenticate(U.objects.create_superuser("root", password="x"))
        self.staff = APIClient(); self.staff.force_authenticate(U.objects.create_user("s1", password="x", is_staff=True))

    def test_flow(self):
        self.assertEqual(ToolboxFormat.objects.count(), 3)  # 迁移预置
        r = self.admin.post("/api/manage/content/toolbox-sites/", {"category": "2FA", "name": "2FA", "url": "2fa.live", "note": ""}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["url"], "https://2fa.live")
        self.assertEqual(self.staff.post("/api/manage/content/toolbox-sites/", {}, format="json").status_code, 403)
        r = self.admin.post("/api/manage/content/toolbox-channels/", {"name": "1688", "url": "", "account": "a", "password": "p", "note": ""}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(self.admin.post("/api/manage/content/toolbox-card-platforms/", {"name": "汇通", "account": "a", "password": "p"}, format="json").status_code, 201)
        d = self.staff.get("/api/toolbox/").data
        self.assertEqual(d["cards"][0]["name"], "汇通")
        self.assertEqual(d["channels"][0]["password"], "p")
        self.assertEqual(d["sites"][0]["name"], "2FA")
        self.assertEqual(d["formats"][0]["format"], "账号----密码----辅助邮箱")
