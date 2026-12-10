"""渠道货源抓取：识别发卡网类型，读取公开的商品、价格、库存、收款方式。

支持：
- 独角数卡（老版，Laravel）：首页 /buy/{id} 链接 + 每个商品页（库存、收款方式）
- 新版独角数卡（Dujiao-Next）：/api/v1/public/products、/api/v1/public/config
- 异次元（acg-faka）：POST /user/api/index/commodity、/user/api/index/pay
- 16688 平台店铺：POST /shopApi/goods/list、/shopApi/shop/detail

只读公开页面 / 公开接口，不登录、不绕过任何验证；遇到人机验证直接报错交给人工。
"""

from __future__ import annotations

import gzip
import html as htmllib
import json
import re
import time
import uuid
import zlib
from dataclasses import dataclass, field
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib import error as urlerror
from urllib import parse, request

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .supplier_models import SupplierProduct, SupplierShop

UA = "Mozilla/5.0 (compatible; XinhuoStockBot/1.0; +daily stock check)"
TIMEOUT = 40
DETAIL_DELAY = 0.4  # 独角数卡逐个读商品页时，每页间隔，避免给对方压力
MAX_DETAIL_PAGES = 300

STATUS_FILE = Path(getattr(settings, "BASE_DIR", Path("."))) / "data" / "supplier_crawl_status.json"


class CrawlError(Exception):
    """抓取失败，message 直接展示给人看。"""


@dataclass
class Item:
    ext_id: str
    name: str
    price: Decimal | None
    stock: str = "in"  # in / low / out
    qty: int | None = None
    url: str = ""
    pays: list[str] | None = None


@dataclass
class Result:
    kind: str
    name: str = ""
    pays: list[str] = field(default_factory=list)
    items: list[Item] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
def _http(url: str, data: bytes | None = None, headers: dict | None = None, timeout: int = TIMEOUT) -> tuple[int, str]:
    h = {"User-Agent": UA, "Accept": "*/*", "Accept-Encoding": "gzip, deflate", "Accept-Language": "zh-CN,zh;q=0.9"}
    h.update(headers or {})
    req = request.Request(url, data=data, headers=h, method="POST" if data is not None else "GET")
    try:
        with request.urlopen(req, timeout=timeout) as r:
            raw, code, enc = r.read(), r.status, (r.headers.get("Content-Encoding") or "").lower()
    except urlerror.HTTPError as e:
        raw, code, enc = e.read() or b"", e.code, (e.headers.get("Content-Encoding") or "").lower() if e.headers else ""
    except (urlerror.URLError, TimeoutError, OSError) as e:
        raise CrawlError(f"打不开（{getattr(e, 'reason', e)}）") from e
    if enc == "gzip":
        raw = gzip.decompress(raw)
    elif enc == "deflate":
        raw = zlib.decompress(raw)
    return code, raw.decode("utf-8", "replace")


def _get(url: str) -> str:
    code, body = _http(url)
    _check_challenge(code, body)
    if code >= 400:
        raise CrawlError(f"打不开（HTTP {code}）")
    return body


def _post_json(url: str, payload: dict) -> dict:
    code, body = _http(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    return _parse_json(code, body)


def _post_form(url: str, payload: dict) -> dict:
    code, body = _http(url, parse.urlencode(payload).encode(), {"Content-Type": "application/x-www-form-urlencoded"})
    return _parse_json(code, body)


def _get_json(url: str) -> dict:
    code, body = _http(url, headers={"Accept": "application/json"})
    return _parse_json(code, body)


def _parse_json(code: int, body: str) -> dict:
    _check_challenge(code, body)
    try:
        return json.loads(body)
    except ValueError as e:
        raise CrawlError(f"接口返回的不是数据（HTTP {code}）") from e


def _check_challenge(code: int, body: str) -> None:
    head = body[:3000].lower()
    if ("cf-challenge" in head or "just a moment" in head or "challenge-platform" in head
            or "captcha" in head and code in (403, 503)):
        raise CrawlError("有人机验证，需要手动查看")


def _root(url: str) -> str:
    u = parse.urlsplit(url.strip() if "://" in url else "https://" + url.strip())
    return f"{u.scheme or 'https'}://{u.netloc}"


def _dec(v) -> Decimal | None:
    if v in (None, ""):
        return None
    try:
        return Decimal(str(v).replace(",", "").strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


def _text(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", htmllib.unescape(s)).strip()


def _title(page: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
    t = _text(m.group(1)) if m else ""
    # 「首页 | 店名」「商品名 | 店名」「店名 - 16688」
    parts = [p.strip() for p in re.split(r"\s+[|｜\-–]\s+", t) if p.strip()]
    if len(parts) >= 2 and parts[0] in ("首页", "Home", "购物", "商城"):
        return parts[1]
    return parts[-1] if len(parts) >= 2 else t


# --------------------------------------------------------------------------- #
# 收款方式分类：ali / wx / usdt / other
# --------------------------------------------------------------------------- #
_PAY_RULES = [
    ("ali", re.compile(r"支付宝|支付包|alipay|zfb|zfbf2f|aliqr|epay|易支付|码支付|花呗", re.I)),
    ("wx", re.compile(r"微信|wechat|wxpay|weixin|wx(?![a-z])", re.I)),
    ("usdt", re.compile(r"usdt|trx|trc20|erc20|bep20|okpay|crypto|btc|eth|bnb|ton|polygon|plasma|币", re.I)),
]


def classify_pay(name: str) -> str:
    for code, rx in _PAY_RULES:
        if rx.search(name or ""):
            return code
    return "other"


def pay_codes(names: list[str] | None) -> list[str]:
    out: list[str] = []
    for n in names or []:
        c = classify_pay(n)
        if c not in out:
            out.append(c)
    order = {"ali": 0, "wx": 1, "usdt": 2, "other": 3}
    return sorted(out, key=lambda c: order[c])


# --------------------------------------------------------------------------- #
# 识别 + 各系统读取
# --------------------------------------------------------------------------- #
def detect(url: str) -> str:
    root = _root(url)
    host = parse.urlsplit(root).netloc.lower()
    if "16688." in host:
        return SupplierShop.Kind.S16688
    try:
        j = _get_json(root + "/api/v1/public/config")
        if isinstance(j.get("data"), dict) and "payment_channels" in j["data"]:
            return SupplierShop.Kind.DUJIAO_NEXT
    except CrawlError:
        pass
    try:  # 异次元：收款方式接口很小，用它来试探
        j = _post_form(root + "/user/api/index/pay", {})
        if j.get("code") == 200 and isinstance(j.get("data"), list):
            return SupplierShop.Kind.ACG_FAKA
    except CrawlError:
        pass
    page = _get(root + "/")
    if re.search(r"""href=["'][^"']*/buy/\d+""", page) or "独角数卡" in page or "dujiaoka" in page.lower():
        return SupplierShop.Kind.DUJIAOKA
    raise CrawlError("认不出是哪种发卡网（不是独角数卡 / 新版独角数卡 / 异次元 / 16688）")


def crawl_dujiaoka(url: str) -> Result:
    root = _root(url)
    home = _get(root + "/")
    res = Result(kind=SupplierShop.Kind.DUJIAOKA, name=_title(home))
    seen: dict[str, Item] = {}
    # 每个商品是一个 <a>：有货的 href 指向 /buy/ID；缺货的（hyper 等模板）没有购买链接，里面写着「缺货」
    for m in re.finditer(r"""<a\b([^>]*)>(.*?)</a>""", home, re.S | re.I):
        attrs, txt = m.group(1), _text(m.group(2))
        pm = re.search(r"[¥￥]\s*([\d.,]+)", txt)
        if not txt or not pm:
            continue
        name = re.sub(r"[¥￥]\s*[\d.,]+.*$", "", txt)
        oos = bool(re.match(r"\s*(缺货|售罄|已售罄)", name))
        name = re.sub(r"^\s*(缺货|售罄|已售罄)\s*", "", name).strip()
        if not name:
            continue
        hm = re.search(r"""href=["'][^"']*/buy/(\d+)""", attrs)
        if hm:
            gid = hm.group(1)
            if gid not in seen:
                seen[gid] = Item(ext_id=gid, name=name, price=_dec(pm.group(1)), url=f"/buy/{gid}",
                                 stock="out" if oos else "in", qty=0 if oos else None)
        elif oos and not any(i.name == name for i in seen.values()):
            key = "oos-" + uuid.uuid5(uuid.NAMESPACE_URL, root + name).hex[:12]
            seen[key] = Item(ext_id=key, name=name, price=_dec(pm.group(1)), stock="out", qty=0)
    if not seen:
        raise CrawlError("读不到商品（可能改版了）")
    pays: list[str] = []
    for n, it in enumerate([i for i in seen.values() if i.url][:MAX_DETAIL_PAGES]):
        if n:
            time.sleep(DETAIL_DELAY)
        try:
            page = _get(root + it.url)
        except CrawlError:
            continue
        sm = re.search(r"库存\s*[\(（]\s*(\d+)\s*[\)）]", page)
        if sm:
            it.qty = int(sm.group(1))
            it.stock = "out" if it.qty == 0 else ("low" if it.qty <= 5 else "in")
        pm = re.search(r"[¥￥]\s*([\d.,]+)", _text(re.sub(r"<(del|s|strike)\b.*?</\1>", "", page, flags=re.S | re.I)))
        if it.price is None and pm:
            it.price = _dec(pm.group(1))
        names = [htmllib.unescape(x) for x in re.findall(r"""class=["'][^"']*pay-type[^"']*["'][^>]*data-name=["']([^"']+)""", page)]
        names += [htmllib.unescape(x) for x in re.findall(r"""data-name=["']([^"']+)["'][^>]*class=["'][^"']*pay-type""", page)]
        for x in names:
            if x not in pays:
                pays.append(x)
    res.pays = pays
    res.items = list(seen.values())
    return res


def crawl_dujiao_next(url: str) -> Result:
    root = _root(url)
    cfg = (_get_json(root + "/api/v1/public/config").get("data") or {})
    chans = {c.get("id"): c.get("name") or c.get("channel_type") or "" for c in cfg.get("payment_channels") or []}
    brand = cfg.get("brand") or {}
    res = Result(kind=SupplierShop.Kind.DUJIAO_NEXT, name=str(brand.get("site_name") or "").strip(), pays=[n for n in chans.values() if n])
    page, total_page = 1, 1
    while page <= total_page and page <= 50:
        j = _get_json(f"{root}/api/v1/public/products?page={page}&page_size=100")
        rows = j.get("data") or []
        pg = j.get("pagination") or {}
        total_page = int(pg.get("total_page") or 1)
        for p in rows:
            title = p.get("title")
            if isinstance(title, dict):
                title = title.get("zh-CN") or next((v for v in title.values() if v), "")
            status = (p.get("stock_status") or "").lower()
            stock = "out" if p.get("is_sold_out") or status == "out_of_stock" else ("low" if status == "low_stock" else "in")
            ids = p.get("payment_channel_ids") or []
            res.items.append(Item(
                ext_id=str(p.get("id")), name=str(title or "").strip(), price=_dec(p.get("price_amount")),
                stock=stock, qty=None, url=f"/products/{p.get('slug') or p.get('id')}",
                pays=[chans[i] for i in ids if i in chans] or None,
            ))
        page += 1
    if not res.items:
        raise CrawlError("读不到商品")
    return res


def _acg_stock(v) -> tuple[str, int | None]:
    s = str(v if v is not None else "").strip()
    if re.fullmatch(r"-?\d+", s):
        n = int(s)
        return ("out" if n <= 0 else ("low" if n <= 5 else "in")), n
    if re.search(r"少量|紧张|一般|即将售罄|不多", s):
        return "low", None
    if re.search(r"没有|无货|缺货|售罄|不足|0件", s):
        return "out", 0
    return "in", None


def crawl_acg_faka(url: str) -> Result:
    root = _root(url)
    j = _post_form(root + "/user/api/index/commodity", {"categoryId": 0})
    if j.get("code") != 200:
        raise CrawlError(f"商品接口报错：{j.get('msg') or j.get('code')}")
    data = j.get("data") or []
    rows = data.get("list", []) if isinstance(data, dict) else data
    res = Result(kind=SupplierShop.Kind.ACG_FAKA)
    for p in rows:
        if str(p.get("hide") or "0") == "1" or str(p.get("status", 1)) == "0":
            continue
        stock, qty = _acg_stock(p.get("stock"))
        state = str(p.get("stock_state", ""))
        if state == "0":
            stock = "out"
        elif state == "1" and stock == "in":
            stock = "low"
        if str(p.get("order_paused") or "").lower() in ("1", "true"):  # 暂停下单
            stock = "out"
        res.items.append(Item(ext_id=str(p.get("id")), name=_text(str(p.get("name") or "")), price=_dec(p.get("price")),
                              stock=stock, qty=qty, url=f"/item/{p.get('id')}"))
    try:
        pj = _post_form(root + "/user/api/index/pay", {})
        res.pays = [str(x.get("name") or x.get("handle") or "").strip() for x in (pj.get("data") or []) if isinstance(x, dict)]
    except CrawlError:
        res.pays = []
    try:
        res.name = _title(_get(root + "/"))
    except CrawlError:
        res.name = ""
    if not res.items:
        raise CrawlError("读不到商品")
    return res


def _shop_no_16688(url: str) -> str:
    m = re.search(r"/shop/([A-Za-z0-9_\-]+)", url)
    if not m:
        raise CrawlError("16688 网址里找不到店铺编号（应为 …/shop/店铺编号）")
    return m.group(1)


def crawl_16688(url: str) -> Result:
    shop_no = _shop_no_16688(url)
    base = "https://www.16688.com.cn"
    d = _post_json(base + "/shopApi/shop/detail", {"shop_no": shop_no})
    if d.get("code") != 1:
        raise CrawlError(f"店铺接口报错：{d.get('msg')}")
    res = Result(kind=SupplierShop.Kind.S16688, name=str((d.get("data") or {}).get("name") or shop_no),
                 pays=["支付宝", "微信"])  # 平台统一收款
    g = _post_json(base + "/shopApi/goods/list", {"shop_no": shop_no, "page": 1, "limit": 500})
    if g.get("code") != 1:
        raise CrawlError(f"商品接口报错：{g.get('msg')}")
    for p in (g.get("data") or {}).get("list") or []:
        qty = p.get("stock_available_quantity")
        try:
            qty = int(qty)
        except (TypeError, ValueError):
            qty = None
        status = str(p.get("stock_available_status") or "").lower()
        if qty is not None and qty < 0:  # -1：不限 / 不显示
            stock, qty = "in", None
        elif qty == 0 or status in ("none", "empty", "out"):
            stock = "out"
        elif status == "low" or (qty is not None and qty <= 5):
            stock = "low"
        else:
            stock = "in"
        gno = str(p.get("goods_no"))
        res.items.append(Item(ext_id=gno, name=str(p.get("name") or "").strip(), price=_dec(p.get("price")),
                              stock=stock, qty=qty, url=f"{base}/goods/{gno}"))
    if not res.items:
        raise CrawlError("读不到商品")
    return res


CRAWLERS = {
    SupplierShop.Kind.DUJIAOKA: crawl_dujiaoka,
    SupplierShop.Kind.DUJIAO_NEXT: crawl_dujiao_next,
    SupplierShop.Kind.ACG_FAKA: crawl_acg_faka,
    SupplierShop.Kind.S16688: crawl_16688,
}


# --------------------------------------------------------------------------- #
# 保存 + 变化
# --------------------------------------------------------------------------- #
def save_result(shop: SupplierShop, res: Result) -> None:
    now = timezone.now()
    today = timezone.localdate()
    had_before = shop.last_ok_at is not None
    old = {p.ext_id: p for p in shop.products.all()}
    keep: set[str] = set()
    with transaction.atomic():
        for it in res.items:
            if not it.name or it.ext_id in keep:
                continue
            keep.add(it.ext_id)
            p = old.get(it.ext_id)
            if p is None:
                p = SupplierProduct(shop=shop, ext_id=it.ext_id)
                if had_before and it.stock != "out":
                    p.change, p.change_date = "new", today
            else:
                was_out = (not p.active) or p.stock == "out"
                if was_out and it.stock != "out":
                    p.change, p.change_date, p.prev_price = "restock", today, None
                elif p.price is not None and it.price is not None and it.price != p.price:
                    p.change, p.change_date, p.prev_price = ("dn" if it.price < p.price else "up"), today, p.price
            p.name, p.price, p.stock, p.stock_qty = it.name[:300], it.price, it.stock, it.qty
            p.url, p.pay_methods, p.active, p.last_seen = it.url[:500], it.pays, True, now
            p.save()
        gone = [p.pk for k, p in old.items() if k not in keep and p.active]
        if gone:
            SupplierProduct.objects.filter(pk__in=gone).update(active=False)
        shop.kind = res.kind
        if res.name:
            shop.name = res.name[:120]
        shop.pay_methods = res.pays
        shop.last_run_at = shop.last_ok_at = now
        shop.last_error = ""
        shop.fail_streak = 0
        shop.product_count = len(keep)
        shop.in_stock_count = sum(1 for it in res.items if it.stock != "out")
        shop.save()


def crawl_shop(shop: SupplierShop) -> bool:
    """抓一家；成功返回 True。失败写入 last_error / fail_streak。"""
    try:
        kind = shop.kind or detect(shop.url)
        try:
            res = CRAWLERS[kind](shop.url)
        except CrawlError:
            if not shop.kind:
                raise
            # 对方可能换了系统：重新识别一次
            kind2 = detect(shop.url)
            if kind2 == kind:
                raise
            res = CRAWLERS[kind2](shop.url)
        save_result(shop, res)
        return True
    except Exception as e:  # noqa: BLE001 —— 任何错误都记下来，不影响其他店
        msg = str(e) if isinstance(e, CrawlError) else f"程序出错：{type(e).__name__}: {e}"
        SupplierShop.objects.filter(pk=shop.pk).update(
            last_run_at=timezone.now(), last_error=msg[:300], fail_streak=shop.fail_streak + 1)
        shop.refresh_from_db()
        return False


def write_status(started, finished) -> dict:
    shops = list(SupplierShop.objects.filter(enabled=True))
    status = {
        "started_at": timezone.localtime(started).isoformat(timespec="seconds"),
        "finished_at": timezone.localtime(finished).isoformat(timespec="seconds"),
        "total": len(shops),
        "ok": sum(1 for s in shops if not s.last_error),
        "failed": [
            {"name": s.display_name or s.url, "url": s.url, "error": s.last_error, "streak": s.fail_streak}
            for s in shops if s.last_error
        ],
        "products": sum(s.product_count for s in shops),
    }
    try:
        STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATUS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(status, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(STATUS_FILE)
    except OSError:
        pass
    return status


def crawl_all(shop_ids: list[int] | None = None) -> dict:
    started = timezone.now()
    qs = SupplierShop.objects.filter(enabled=True)
    if shop_ids:
        qs = SupplierShop.objects.filter(pk__in=shop_ids)
    for shop in qs:
        crawl_shop(shop)
    return write_status(started, timezone.now())


def is_stale(shop: SupplierShop, hours: int = 26) -> bool:
    return not shop.last_ok_at or timezone.now() - shop.last_ok_at > timedelta(hours=hours)
