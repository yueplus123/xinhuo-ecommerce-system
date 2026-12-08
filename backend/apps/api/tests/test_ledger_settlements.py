from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from backend.apps.api.ledger_push import ingest_ledger_settlement
from backend.apps.catalog.ledger_models import LedgerBusiness, LedgerRecord
from backend.apps.catalog.roles import ensure_ceo_group


class SettlementTests(TestCase):
    def setUp(self):
        u = get_user_model().objects.create_user("ceo", password="x", is_staff=True)
        u.groups.add(ensure_ceo_group())
        self.c = APIClient()
        self.c.force_authenticate(u)
        self.b = LedgerBusiness.objects.create(id="b1", name="gpt")
        self.n = 0

    def rec(self, amount, profit, chat=""):
        self.n += 1
        return LedgerRecord.objects.create(id=f"r{self.n}", record_at=f"2026-12-0{self.n % 9 + 1} 10:00:00", business=self.b,
                                           business_name="gpt", amount=Decimal(amount), profit=Decimal(profit), chat_name=chat)

    def test_batches(self):
        a, b = self.rec("100", "10"), self.rec("200", "30")
        legacy = self.rec("999", "99")
        legacy.status, legacy.settled_at = "PROCESSED", "2026-11-01 10:00:00"
        legacy.save()
        r = self.c.post("/api/ledger/ledger/bulk-status/", {"ids": [a.id, b.id], "status": "PROCESSED"}, format="json")
        self.assertEqual(r.data["updated"], 2)
        a.refresh_from_db(); b.refresh_from_db()
        self.assertEqual(a.settle_batch, b.settle_batch)
        self.assertEqual(a.settled_at, b.settled_at)
        self.assertNotEqual(a.settled_at, a.record_at)
        # 群里清账
        self.rec("50", "5", chat="代充3群"); self.rec("70", "7", chat="代充3群")
        ingest_ledger_settlement({"chat_name": "代充3群"})
        rows = self.c.get("/api/ledger/settlements/").data
        self.assertEqual([(x["count"], x["amount"], x["profit"], x["source"]) for x in rows],
                         [(2, 300.0, 40.0, "admin"), (2, 120.0, 12.0, "chat")])
        self.assertEqual(rows[1]["scope"], "代充3群")
        self.assertEqual(rows[0]["scope"], "后台勾选 2 笔")
        # 撤回为未清账 → 不再计入
        self.c.post("/api/ledger/ledger/bulk-status/", {"ids": [a.id], "status": "ACTIVE"}, format="json")
        rows = self.c.get("/api/ledger/settlements/").data
        self.assertEqual(rows[0]["count"], 1)
