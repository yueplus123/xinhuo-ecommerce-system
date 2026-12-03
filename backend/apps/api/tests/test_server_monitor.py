import json
import os
import tempfile
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from backend.apps.catalog.roles import GUEST_GROUP_NAME


class ServerMonitorTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {"MONITOR_STATUS_DIR": self.tmp.name})
        self.env.start()
        U = get_user_model()
        self.staff = U.objects.create_user("张越", password="x", is_staff=True)
        self.guest = U.objects.create_user("游客", password="x", is_staff=True)
        self.guest.groups.add(Group.objects.get_or_create(name=GUEST_GROUP_NAME)[0])

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def c(self, u=None):
        c = APIClient()
        if u:
            c.force_authenticate(u)
        return c

    def write(self, minutes_ago):
        at = timezone.localtime() - timedelta(minutes=minutes_ago)
        with open(os.path.join(self.tmp.name, "status.json"), "w", encoding="utf-8") as f:
            json.dump({"checked_at": at.isoformat(timespec="seconds"), "interval_minutes": 5,
                       "results": [{"key": "xinhuo_web", "status": "ok"}], "history": {}, "events": []}, f)

    def test_get(self):
        self.assertEqual(self.c().get("/api/server-monitor/").status_code, 401)
        r = self.c(self.guest).get("/api/server-monitor/")
        self.assertEqual((r.status_code, r.data["has_data"]), (200, False))
        self.write(2)
        r = self.c(self.staff).get("/api/server-monitor/")
        self.assertTrue(r.data["has_data"])
        self.assertFalse(r.data["is_stale"])
        self.write(30)
        self.assertTrue(self.c(self.staff).get("/api/server-monitor/").data["is_stale"])

    def test_run_now(self):
        self.write(0)
        self.assertEqual(self.c(self.staff).post("/api/server-monitor/run/").status_code, 429)
        self.write(3)
        r = self.c(self.staff).post("/api/server-monitor/run/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["run_pending"])
        with open(os.path.join(self.tmp.name, "run-request"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "张越")
        r = self.c(self.guest).post("/api/server-monitor/run/")
        self.assertIn("排队", r.data["detail"])
