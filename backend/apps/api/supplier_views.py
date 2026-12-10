"""渠道货源接口。

职员：GET  /api/suppliers/products/      关键词比价（服务端筛选，带同义词）
      POST /api/suppliers/shops/<id>/refresh/   现抓一家（后台线程）
超管：/api/manage/suppliers/shops/        发卡网增删改、排序、立即抓取
"""

from __future__ import annotations

import threading
from urllib.parse import urlsplit

from django.db import close_old_connections
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.apps.catalog.supplier_crawl import crawl_all, pay_codes
from backend.apps.catalog.supplier_models import SupplierProduct, SupplierShop

from .manage_content import SortableManageViewSet, _SortedSerializer
from .views import StaffOnlyPermission

# 常用同义词：搜其中任意一个，等于搜整组
SYNONYMS = [
    ["美区", "美国区", "美国", "us"],
    ["港区", "香港区", "香港", "hk"],
    ["日区", "日本区", "日本"],
    ["韩区", "韩国区", "韩国", "韩服"],
    ["台区", "台湾区", "台湾"],
    ["id", "账号", "apple id", "appleid", "苹果id"],
    ["苹果", "apple", "ios", "icloud"],
    ["小火箭", "shadowrocket"],
    ["谷歌", "google", "gmail", "gm"],
    ["gpt", "chatgpt", "openai"],
    ["tg", "telegram", "飞机", "电报"],
    ["推特", "twitter", "x"],
    ["ins", "instagram"],
    ["油管", "youtube"],
    ["奈飞", "netflix"],
    ["礼品卡", "gift card", "giftcard"],
]


def _expand(word: str) -> list[str]:
    w = word.lower()
    for g in SYNONYMS:
        if w in g:
            return g
    return [w]


def _domain(url: str) -> str:
    u = urlsplit(url if "://" in url else "https://" + url)
    return (u.netloc or url).removeprefix("www.")


def _root(url: str) -> str:
    u = urlsplit(url if "://" in url else "https://" + url)
    return f"{u.scheme or 'https'}://{u.netloc}"


def _iso(dt):
    return timezone.localtime(dt).isoformat(timespec="minutes") if dt else None


def _shop_json(s: SupplierShop) -> dict:
    return {
        "id": s.id, "name": s.display_name or _domain(s.url), "auto_name": s.name, "custom_name": s.custom_name, "domain": _domain(s.url), "url": s.url,
        "kind": s.kind, "kind_label": s.get_kind_display(), "pays": pay_codes(s.pay_methods), "pay_names": s.pay_methods,
        "last_run_at": _iso(s.last_run_at), "last_ok_at": _iso(s.last_ok_at), "last_error": s.last_error,
        "fail_streak": s.fail_streak, "product_count": s.product_count, "in_stock_count": s.in_stock_count,
    }


_running: set[int] = set()
_lock = threading.Lock()


def _crawl_in_background(ids: list[int]) -> list[int]:
    with _lock:
        ids = [i for i in ids if i not in _running]
        _running.update(ids)
    if not ids:
        return []

    def run():
        try:
            crawl_all(ids)
        finally:
            with _lock:
                _running.difference_update(ids)
            close_old_connections()

    threading.Thread(target=run, daemon=True).start()
    return ids


class SupplierProductsAPIView(APIView):
    permission_classes = [StaffOnlyPermission]

    def get(self, request):
        g = request.GET
        q = (g.get("q") or "").strip().lower()
        words = [w for w in q.split() if w]
        only_pay = g.get("only_pay", "1") != "0"
        only_in = g.get("only_in", "1") != "0"
        only_chg = g.get("only_chg") == "1"
        shop_id = g.get("shop") or ""
        desc = g.get("sort") == "desc"
        try:
            limit = max(1, min(int(g.get("limit") or 300), 1000))
        except ValueError:
            limit = 300
        today = timezone.localdate()

        shops = {s.id: s for s in SupplierShop.objects.all()}
        shop_pay = {sid: pay_codes(s.pay_methods) for sid, s in shops.items()}
        groups = [_expand(w) for w in words]
        qs = SupplierProduct.objects.filter(active=True, shop__enabled=True).values(
            "id", "shop_id", "name", "price", "stock", "stock_qty", "url", "pay_methods", "change", "change_date", "prev_price")
        if shop_id.isdigit():
            qs = qs.filter(shop_id=int(shop_id))
        rows, total = [], 0
        for p in qs.iterator():
            total += 1
            s = shops.get(p["shop_id"])
            if not s:
                continue
            pays = pay_codes(p["pay_methods"]) if p["pay_methods"] else shop_pay[s.id]
            can_pay = "ali" in pays or "wx" in pays
            if only_pay and not can_pay:
                continue
            if only_in and p["stock"] == "out":
                continue
            chg = p["change"] if p["change_date"] == today else ""
            if only_chg and not chg:
                continue
            if groups:
                hay = (p["name"] + " " + (s.display_name or "")).lower()
                if not all(any(v in hay for v in grp) for grp in groups):
                    continue
            url = p["url"] or ""
            if url.startswith("/"):
                url = _root(s.url) + url
            rows.append({
                "id": p["id"], "shop": s.id, "name": p["name"],
                "price": float(p["price"]) if p["price"] is not None else None,
                "stock": p["stock"], "qty": p["stock_qty"], "url": url, "pays": pays, "can_pay": can_pay,
                "change": chg, "prev_price": float(p["prev_price"]) if chg in ("dn", "up") and p["prev_price"] is not None else None,
            })
        big = 10 ** 9
        rows.sort(key=lambda r: (r["stock"] == "out", (-1 if desc else 1) * (r["price"] if r["price"] is not None else big)))
        last = max((s.last_ok_at for s in shops.values() if s.enabled and s.last_ok_at), default=None)
        return Response({
            "shops": [_shop_json(s) for s in shops.values() if s.enabled],
            "total": total, "count": len(rows), "rows": rows[:limit], "truncated": len(rows) > limit,
            "updated_at": _iso(last), "synonyms": [g for g in groups if len(g) > 1],
        })


class SupplierShopRefreshAPIView(APIView):
    permission_classes = [StaffOnlyPermission]

    def post(self, request, pk: int):
        if not SupplierShop.objects.filter(pk=pk).exists():
            return Response({"ok": False, "error": "店铺不存在"}, status=status.HTTP_404_NOT_FOUND)
        started = _crawl_in_background([pk])
        return Response({"ok": True, "started": bool(started)})

    def get(self, request, pk: int):
        s = SupplierShop.objects.filter(pk=pk).first()
        if not s:
            return Response({"ok": False}, status=status.HTTP_404_NOT_FOUND)
        return Response({"ok": True, "running": pk in _running, "shop": _shop_json(s)})


# --------------------------------------------------------------------------- #
# 管理后台：发卡网
# --------------------------------------------------------------------------- #
class SupplierShopManageSerializer(_SortedSerializer):
    url = serializers.CharField(max_length=300)

    class Meta:
        model = SupplierShop
        fields = ("id", "url", "note", "custom_name", "enabled", "sort_order")

    def validate_url(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("请输入网址")
        if "://" not in value:
            value = "https://" + value
        u = urlsplit(value)
        if not u.netloc or "." not in u.netloc:
            raise serializers.ValidationError("请输入有效的网址")
        return value

    def to_representation(self, obj):
        data = super().to_representation(obj)
        data.update({k: v for k, v in _shop_json(obj).items() if k not in ("id", "url", "custom_name")})
        data["running"] = obj.id in _running
        return data


class SupplierShopManageViewSet(SortableManageViewSet):
    queryset = SupplierShop.objects.all()
    serializer_class = SupplierShopManageSerializer

    def perform_update(self, serializer):
        old_url = serializer.instance.url
        obj = serializer.save()
        if obj.url != old_url:  # 换了网址：重新识别
            obj.kind = ""
            obj.save(update_fields=["kind"])

    @action(detail=True, methods=["post"], url_path="crawl")
    def crawl(self, request, pk=None):
        started = _crawl_in_background([int(pk)])
        return Response({"ok": True, "started": bool(started)})

    @action(detail=False, methods=["post"], url_path="crawl-all")
    def crawl_all_action(self, request):
        ids = list(SupplierShop.objects.filter(enabled=True).values_list("id", flat=True))
        return Response({"ok": True, "started": len(_crawl_in_background(ids))})
