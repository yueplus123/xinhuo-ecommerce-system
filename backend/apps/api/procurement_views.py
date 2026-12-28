"""CEO 专属「采购渠道」接口：

GET    /api/procurement-channels/           列出全部采购渠道（按 sort_order, id）
POST   /api/procurement-channels/           新增
PATCH  /api/procurement-channels/<id>/      修改（含快速切换优先/拉黑、增删买过的商品）
DELETE /api/procurement-channels/<id>/      删除
POST   /api/procurement-channels/reorder/   拖拽排序（{ ids: [3, 1, 2, ...] }）

仅 CEO 角色可查看与编辑（与前端 requiresCeo: true 一致）。
"""

from __future__ import annotations

from django.db import transaction
from rest_framework import status
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.apps.catalog.models import ProcurementChannel
from backend.apps.catalog.roles import is_ceo, is_guest


class CeoOnlyPermission(BasePermission):
    message = "仅 CEO 账号可查看和编辑采购渠道"

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        return bool(user and user.is_authenticated and not is_guest(user) and is_ceo(user))


def _serialize(obj: ProcurementChannel) -> dict:
    items = obj.purchased_items if isinstance(obj.purchased_items, list) else []
    return {
        "id": obj.id,
        "name": obj.name,
        "url": obj.url,
        "category": obj.category,
        "account": obj.account,
        "password": obj.password,
        "purchased_items": [str(x).strip() for x in items if str(x).strip()],
        "note": obj.note,
        "is_preferred": bool(obj.is_preferred),
        "is_blacklisted": bool(obj.is_blacklisted),
        "sort_order": obj.sort_order,
        "updated_at": int(obj.updated_at.timestamp() * 1000) if obj.updated_at else None,
    }


def _clean_payload(data: dict, creating: bool) -> tuple[dict, str | None]:
    out: dict = {}
    str_limits = (
        ("name", 160),
        ("url", 500),
        ("category", 100),
        ("account", 200),
        ("password", 200),
        ("note", 2000),
    )
    for field, limit in str_limits:
        if creating or field in data:
            val = str(data.get(field) or "").strip()
            if len(val) > limit:
                return {}, f"{field} 过长（最多 {limit} 字）"
            out[field] = val

    if creating or "purchased_items" in data:
        raw = data.get("purchased_items")
        if raw is None:
            out["purchased_items"] = []
        elif isinstance(raw, list):
            seen: list[str] = []
            for x in raw:
                s = str(x or "").strip()
                if s and s not in seen:
                    seen.append(s[:80])
            out["purchased_items"] = seen
        else:
            return {}, "买过的商品格式不对"

    for bf in ("is_preferred", "is_blacklisted"):
        if creating or bf in data:
            out[bf] = bool(data.get(bf, False))

    if creating:
        if not out.get("name") and not out.get("url"):
            return {}, "店铺名和网址至少填写一项"

    return out, None


class ProcurementChannelListCreateAPIView(APIView):
    permission_classes = [CeoOnlyPermission]

    def get(self, request):
        rows = ProcurementChannel.objects.all().order_by("sort_order", "id")
        return Response([_serialize(r) for r in rows])

    def post(self, request):
        fields, err = _clean_payload(request.data or {}, creating=True)
        if err:
            return Response({"detail": err}, status=status.HTTP_400_BAD_REQUEST)
        last = ProcurementChannel.objects.order_by("-sort_order").first()
        fields["sort_order"] = (last.sort_order + 10) if last else 10
        obj = ProcurementChannel.objects.create(**fields)
        return Response(_serialize(obj), status=status.HTTP_201_CREATED)


class ProcurementChannelDetailAPIView(APIView):
    permission_classes = [CeoOnlyPermission]

    def patch(self, request, pk: int):
        obj = ProcurementChannel.objects.filter(pk=pk).first()
        if not obj:
            return Response({"detail": "记录不存在"}, status=status.HTTP_404_NOT_FOUND)
        fields, err = _clean_payload(request.data or {}, creating=False)
        if err:
            return Response({"detail": err}, status=status.HTTP_400_BAD_REQUEST)
        for k, v in fields.items():
            setattr(obj, k, v)
        if not obj.name and not obj.url:
            return Response({"detail": "店铺名和网址至少保留一项"}, status=status.HTTP_400_BAD_REQUEST)
        obj.save()
        return Response(_serialize(obj))

    def delete(self, request, pk: int):
        ProcurementChannel.objects.filter(pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProcurementChannelReorderAPIView(APIView):
    permission_classes = [CeoOnlyPermission]

    def post(self, request):
        raw_ids = (request.data or {}).get("ids")
        if not isinstance(raw_ids, list):
            return Response({"detail": "请提供 ids 列表"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            ids = [int(x) for x in raw_ids]
        except (TypeError, ValueError):
            return Response({"detail": "ids 格式不对"}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            for idx, pk in enumerate(ids):
                ProcurementChannel.objects.filter(pk=pk).update(sort_order=(idx + 1) * 10)
        return Response({"ok": True})
