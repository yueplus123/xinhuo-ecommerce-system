"""CEO 专属「账号格式 & 交付话术」独立接口（与「教程+话术」完全隔离，互不影响）：

GET    /api/ceo-account-formats/          返回平台列表、CEO 独立条目、以及只读的教程池供话术快捷插入
POST   /api/ceo-account-formats/          新增
PATCH  /api/ceo-account-formats/<id>/     修改
DELETE /api/ceo-account-formats/<id>/     删除
"""

from __future__ import annotations

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.apps.catalog.models import CeoAccountFormat, KnowledgeEntry, Platform
from .procurement_views import CeoOnlyPermission

ALLOWED_KINDS = {CeoAccountFormat.KIND_FORMAT, CeoAccountFormat.KIND_PHRASE}


def _serialize(e: CeoAccountFormat) -> dict:
    return {
        "id": e.id,
        "platform_id": e.platform_id,
        "kind": e.kind,
        "title": e.title,
        "content": e.content,
        "sort_order": e.sort_order,
        "updated_at": int(e.updated_at.timestamp() * 1000) if e.updated_at else None,
    }


def _clean(data: dict, entry: CeoAccountFormat | None = None) -> tuple[dict, str | None]:
    out: dict = {}
    if entry is None or "kind" in data:
        kind = str(data.get("kind") or CeoAccountFormat.KIND_FORMAT).strip()
        if kind not in ALLOWED_KINDS:
            return {}, "类型只能是 账号格式 或 交付/售后话术"
        out["kind"] = kind
    if entry is None or "platform_id" in data:
        pid = data.get("platform_id")
        if pid in (None, "", 0, "0"):
            out["platform"] = None
        else:
            try:
                out["platform"] = Platform.objects.get(pk=int(pid))
            except (Platform.DoesNotExist, TypeError, ValueError):
                return {}, "平台不存在"
    for f, limit in (("title", 300), ("content", 20000)):
        if entry is None or f in data:
            v = str(data.get(f) or "").strip()
            if len(v) > limit:
                return {}, f"内容过长（最多 {limit} 字）"
            out[f] = v
    title = out.get("title", entry.title if entry else "")
    content = out.get("content", entry.content if entry else "")
    kind = out.get("kind", entry.kind if entry else CeoAccountFormat.KIND_FORMAT)
    if not title:
        return {}, "请填写格式标题" if kind == CeoAccountFormat.KIND_FORMAT else "请填写话术标题"
    if not content:
        return {}, "请填写账号格式内容" if kind == CeoAccountFormat.KIND_FORMAT else "请填写话术正文"
    return out, None


class CeoAccountFormatListCreateAPIView(APIView):
    permission_classes = [CeoOnlyPermission]

    def get(self, request):
        platforms = [
            {"id": p.id, "name": p.name, "status": p.status}
            for p in Platform.objects.order_by("sort_order", "id")
        ]
        entries = [_serialize(e) for e in CeoAccountFormat.objects.all()]
        tutorials = [
            {
                "id": t.id,
                "platform_id": t.platform_id,
                "title": t.title,
                "url": t.url,
            }
            for t in KnowledgeEntry.objects.filter(kind=KnowledgeEntry.KIND_TUTORIAL)
            .exclude(url="")
            .order_by("platform_id", "sort_order", "id")
        ]
        return Response({
            "platforms": platforms,
            "entries": entries,
            "tutorials": tutorials,
            "can_edit": True,
        })

    def post(self, request):
        fields, err = _clean(request.data or {})
        if err:
            return Response({"detail": err}, status=status.HTTP_400_BAD_REQUEST)
        e = CeoAccountFormat.objects.create(**fields)
        return Response(_serialize(e), status=status.HTTP_201_CREATED)


class CeoAccountFormatDetailAPIView(APIView):
    permission_classes = [CeoOnlyPermission]

    def patch(self, request, pk: int):
        e = CeoAccountFormat.objects.filter(pk=pk).first()
        if not e:
            return Response({"detail": "记录不存在"}, status=status.HTTP_404_NOT_FOUND)
        fields, err = _clean(request.data or {}, e)
        if err:
            return Response({"detail": err}, status=status.HTTP_400_BAD_REQUEST)
        for k, v in fields.items():
            setattr(e, k, v)
        e.save()
        return Response(_serialize(e))

    def delete(self, request, pk: int):
        CeoAccountFormat.objects.filter(pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
