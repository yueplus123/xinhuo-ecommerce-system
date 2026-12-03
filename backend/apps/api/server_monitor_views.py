"""服务器server监控：读独立监控程序（yueplus123/xinhuo-monitor）写出的 status.json。

GET  /api/server-monitor/       面板数据（所有登录的人都能看，游客也可以）
POST /api/server-monitor/run/   立即巡检：放一个 run-request 文件，监控程序下一分钟就会巡检

监控程序和薪火官网是分开运行的：薪火官网挂了，企业微信告警照常发；这里只负责展示。
目录由环境变量 MONITOR_STATUS_DIR 指定，默认 /var/lib/xinhuo-monitor。
"""

from __future__ import annotations

import json
import os
from datetime import datetime

from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from .views import StaffOnlyPermission


def _dir() -> str:
    return (os.environ.get("MONITOR_STATUS_DIR") or "/var/lib/xinhuo-monitor").strip()


def _read_status() -> dict | None:
    try:
        with open(os.path.join(_dir(), "status.json"), encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError, OSError):
        return None


def _parse(s):
    try:
        return datetime.fromisoformat(s) if s else None
    except (TypeError, ValueError):
        return None


def _payload() -> dict:
    data = _read_status()
    req_path = os.path.join(_dir(), "run-request")
    pending = os.path.exists(req_path)
    if not data:
        return {"has_data": False, "run_pending": pending}
    checked = _parse(data.get("checked_at"))
    interval = int(data.get("interval_minutes") or 5)
    age = (timezone.now() - checked).total_seconds() if checked else None
    data.update(
        has_data=True,
        run_pending=pending,
        server_now=timezone.localtime().isoformat(timespec="seconds"),
        # 超过 3 个间隔没有新结果：监控程序本身可能停了
        is_stale=bool(age is None or age > interval * 60 * 3 + 60),
    )
    return data


class ServerMonitorAPIView(APIView):
    permission_classes = [StaffOnlyPermission]
    guest_allowed = True

    def get(self, request):
        return Response(_payload())


class ServerMonitorRunAPIView(APIView):
    permission_classes = [StaffOnlyPermission]
    guest_allowed = True

    def post(self, request):
        d = _dir()
        path = os.path.join(d, "run-request")
        if os.path.exists(path):
            return Response({"detail": "已经在排队了，1 分钟内会完成巡检", **_payload()})
        data = _read_status() or {}
        checked = _parse(data.get("checked_at"))
        if checked and (timezone.now() - checked).total_seconds() < 60:
            return Response({"detail": "刚刚巡检过，1 分钟后再试"}, status=429)
        if not os.path.isdir(d):
            return Response({"detail": "监控程序还没有安装（找不到监控目录）"}, status=503)
        name = (request.user.get_full_name() or request.user.username or "").strip() or "有人"
        try:
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(name[:40])
            os.replace(tmp, path)
        except OSError as e:
            return Response({"detail": f"写不了巡检请求：{e.strerror or e}"}, status=503)
        return Response({"detail": "已提交，1 分钟内会完成巡检", **_payload()})
