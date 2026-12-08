from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from backend.apps.catalog.ledger_models import LedgerWalletRecord
from backend.apps.catalog.roles import ensure_ceo_group


class WalletTotalOnlyTests(TestCase):
    def setUp(self):
        u = get_user_model().objects.create_user("ceo", password="x", is_staff=True)
        u.groups.add(ensure_ceo_group())
        self.c = APIClient()
        self.c.force_authenticate(u)

    def test_create_update_keeps_old_rows(self):
        old = LedgerWalletRecord.objects.create(id="old", record_at="2026-11-26 18:12:17", wechat=Decimal("100"), total=Decimal("100"))
        r = self.c.post("/api/ledger/wallet/", {"recordAt": "2026-12-08 09:00:00", "total": "53026.18", "note": "  月初盘点 "}, format="json")
        self.assertEqual((r.data["total"], r.data["note"]), (53026.18, "月初盘点"))
        r = self.c.put(f"/api/ledger/wallet/{r.data['id']}/", {"recordAt": "2026-12-08 09:00:00", "total": "53000", "note": ""}, format="json")
        self.assertEqual((r.data["total"], r.data["note"]), (53000.0, ""))
        rows = self.c.get("/api/ledger/wallet/").data
        self.assertEqual([x["total"] for x in rows], [100.0, 53000.0])
        old.refresh_from_db()
        self.assertEqual(old.wechat, Decimal("100"))
