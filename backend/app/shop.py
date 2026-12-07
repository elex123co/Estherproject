"""Kora Goods: a complete small web shop used as the protected website in the Viona lab.

It is fictional. It sells nothing and takes no payment details. It exists so the project has a real, working
website to browse, search, sign in to and check out of, and something for the detector to watch.

Two ways to run it:
  * Standalone in the lab:   python labshop/app.py            (serves on port 9000)
  * Inside the Viona server: mounted at /shop by backend/app/main.py
"""
from __future__ import annotations

import html
import math
import secrets
import time
from typing import Annotated

from fastapi import Cookie, FastAPI, Form, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

# name, price (NGN), category, art kind, colours, short blurb, long description
PRODUCTS = [
    {"id": 1, "name": "Ankara tote bag", "price": 18500, "cat": "Bags", "art": "tote", "c": ("#c8553d", "#f0b36a"),
     "blurb": "Hand-stitched cotton tote with an inner zip pocket.",
     "desc": "A roomy everyday tote cut from bold Ankara cotton and lined for strength. It has an inner zip pocket for keys and a phone, and reinforced handles that carry a full market shop."},
    {"id": 2, "name": "Shea butter, 250 g", "price": 4200, "cat": "Care", "art": "jar", "c": ("#d9a441", "#f6e3b0"),
     "blurb": "Unrefined shea butter for skin and hair.",
     "desc": "Soft, creamy and unscented. Made from hand-picked nuts and packed without additives, it works on dry skin, hair ends and lips."},
    {"id": 3, "name": "Clay water jug", "price": 9800, "cat": "Home", "art": "jug", "c": ("#9b4a2f", "#e3a27a"),
     "blurb": "Keeps water cool. Glazed inside, raw outside.",
     "desc": "Shaped by hand and fired in small batches. The raw outer clay keeps water naturally cool, and the glazed inside keeps it clean. Holds about two litres."},
    {"id": 4, "name": "Woven raffia basket", "price": 12000, "cat": "Home", "art": "basket", "c": ("#7a6a3a", "#e6d49a"),
     "blurb": "Medium storage basket with a lid.",
     "desc": "Tightly woven raffia with a fitted lid. Good for laundry, toys or kitchen storage, and it looks good left in plain view."},
    {"id": 5, "name": "Black soap, 3 bars", "price": 3500, "cat": "Care", "art": "soap", "c": ("#2f3a34", "#8aa196"),
     "blurb": "Traditional black soap, cut by hand.",
     "desc": "A gentle, deep-cleaning soap made from plantain skin, palm ash and shea. Each bar is cut by hand, so sizes vary slightly."},
    {"id": 6, "name": "Leather sandals", "price": 22000, "cat": "Shoes", "art": "sandal", "c": ("#6b4226", "#d9a56b"),
     "blurb": "Flat sandals, vegetable-tanned leather.",
     "desc": "Flat, light and comfortable. Vegetable-tanned leather that softens with wear and a stitched sole built to be re-soled, not thrown away."},
    {"id": 7, "name": "Indigo table runner", "price": 7600, "cat": "Home", "art": "runner", "c": ("#27407a", "#a9b9e0"),
     "blurb": "Hand-dyed cotton, 180 cm.",
     "desc": "Dyed in natural indigo and finished with a simple resist pattern. 180 cm long, it fits most dining tables."},
    {"id": 8, "name": "Beaded bracelet set", "price": 5400, "cat": "Jewellery", "art": "beads", "c": ("#1f7a6a", "#9ad8c8"),
     "blurb": "Set of three glass-bead bracelets.",
     "desc": "Three stretch bracelets strung with recycled glass beads in matching colours. Wear them together or one at a time."},
    {"id": 9, "name": "Adire scarf", "price": 8900, "cat": "Textiles", "art": "scarf", "c": ("#3b5ba9", "#f4efe6"),
     "blurb": "Light cotton scarf, tie-dyed in the adire style.",
     "desc": "A long, light scarf in the adire resist-dye tradition. Every piece has its own pattern, so no two are the same."},
    {"id": 10, "name": "Carved wooden spoon set", "price": 6300, "cat": "Home", "art": "spoon", "c": ("#8a5a2b", "#e8c996"),
     "blurb": "Three hand-carved cooking spoons.",
     "desc": "Three spoons in different sizes, carved from a single hardwood and finished with food-safe oil. Gentle on every pan."},
    {"id": 11, "name": "Cowrie shell earrings", "price": 4800, "cat": "Jewellery", "art": "earrings", "c": ("#b0476b", "#f3c6d4"),
     "blurb": "Light drop earrings with brass hooks.",
     "desc": "Natural cowrie shells on brass hooks. Light enough to wear all day and small enough to go with anything."},
    {"id": 12, "name": "Palm-leaf hand fan", "price": 2800, "cat": "Home", "art": "fan", "c": ("#4c7a3a", "#cfe3a8"),
     "blurb": "Woven palm-leaf fan with a bound handle.",
     "desc": "A simple, sturdy fan woven from palm leaf, with a bound handle. Useful on a hot day and pretty on a wall."},
]
BY_ID = {p["id"]: p for p in PRODUCTS}
CATEGORIES = ["Home", "Bags", "Care", "Shoes", "Jewellery", "Textiles"]
USERS = {"demo": "demo-pass"}  # lab account only. The login exists so password-guessing tests have something to hit.
DELIVERY_FEE = 1500
FREE_DELIVERY_OVER = 30000
MAX_SESSIONS = 2000

CSS = """
:root{--bg:#faf6f0;--paper:#fffdf9;--ink:#1f2a24;--muted:#6b756f;--line:#e8dfd2;--green:#1f5f4a;--green2:#2c7a60;--clay:#c8553d;--gold:#d9a441;--shadow:0 6px 24px rgba(40,30,10,.08)}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
h1,h2,h3,.brand{font-family:Georgia,"Times New Roman",serif;font-weight:700;letter-spacing:-.01em;line-height:1.2}
a{color:var(--green);text-decoration:none}a:hover{text-decoration:underline}
.lab{background:var(--ink);color:#f3e9d2;text-align:center;font-size:13px;padding:7px 12px}
header.top{background:var(--paper);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:20}
.bar{max-width:1120px;margin:0 auto;padding:12px 20px;display:flex;align-items:center;gap:18px;flex-wrap:wrap}
.brand{font-size:26px;color:var(--green);display:flex;align-items:center;gap:8px}.brand:hover{text-decoration:none}
.brand i{display:inline-block;width:26px;height:26px;border-radius:50%;background:conic-gradient(var(--clay),var(--gold),var(--green2),var(--clay))}
.search{flex:1;min-width:180px;max-width:380px}.search input{width:100%;padding:10px 16px;border:1px solid var(--line);border-radius:999px;background:var(--bg);font:inherit}
nav.main{margin-left:auto;display:flex;gap:20px;align-items:center;flex-wrap:wrap}nav.main a{color:var(--ink);font-weight:500}
.badge{display:inline-block;min-width:20px;padding:0 6px;margin-left:4px;border-radius:999px;background:var(--clay);color:#fff;font-size:12px;text-align:center}
main{max-width:1120px;margin:0 auto;padding:28px 20px 60px}
.hero{display:grid;grid-template-columns:1.1fr .9fr;gap:30px;align-items:center;background:linear-gradient(120deg,#f1e4cd,#f7efe1 60%);border:1px solid var(--line);border-radius:22px;padding:42px;margin-bottom:34px;overflow:hidden}
.hero h1{font-size:44px;margin:0 0 12px}.hero p{font-size:18px;color:#46504a;margin:0 0 22px;max-width:46ch}
.hero .art{display:grid;grid-template-columns:1fr 1fr;gap:12px}.hero .art svg{border-radius:16px;box-shadow:var(--shadow)}
.btn,button{display:inline-block;background:var(--green);color:#fff;border:0;border-radius:999px;padding:11px 24px;font:inherit;font-weight:600;cursor:pointer;transition:transform .12s,background .12s}
.btn:hover,button:hover{background:var(--green2);transform:translateY(-1px);text-decoration:none}
.btn.alt{background:transparent;color:var(--green);border:1.5px solid var(--green)}.btn.alt:hover{background:var(--green);color:#fff}
button.link{background:none;color:var(--clay);padding:0;font-weight:500;border-radius:0}button.link:hover{background:none;text-decoration:underline;transform:none}
.chips{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 22px}.chip{padding:7px 16px;border:1px solid var(--line);border-radius:999px;background:var(--paper);color:var(--ink);font-size:14px}.chip:hover{border-color:var(--green);text-decoration:none}.chip.on{background:var(--green);border-color:var(--green);color:#fff}
.sec{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin:8px 0 16px}.sec h2{margin:0;font-size:28px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(235px,1fr));gap:22px}
.card{background:var(--paper);border:1px solid var(--line);border-radius:16px;overflow:hidden;transition:transform .15s,box-shadow .15s;display:flex;flex-direction:column}
.card:hover{transform:translateY(-3px);box-shadow:var(--shadow)}.card svg{display:block;width:100%;height:auto}
.card .in{padding:14px 16px 18px;display:flex;flex-direction:column;gap:4px;flex:1}.card a.t{color:var(--ink);font-weight:600;font-size:17px}
.tag{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}.price{font-weight:700;color:var(--green)}.muted{color:var(--muted)}
.card .row{margin-top:auto;padding-top:10px;display:flex;align-items:center;justify-content:space-between}
.perks{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:40px 0}.perk{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:18px}.perk strong{display:block;font-family:Georgia,serif;font-size:18px;margin-bottom:4px}
.pd{display:grid;grid-template-columns:1fr 1fr;gap:40px;align-items:start}.pd .pic{border-radius:20px;overflow:hidden;border:1px solid var(--line)}.pd .pic svg{display:block;width:100%;height:auto}
.pd h1{font-size:36px;margin:6px 0 8px}.pd .price{font-size:26px}
select,input[type=text],input[type=password],input[type=search],input[type=number],input[type=tel],textarea{font:inherit;padding:10px 14px;border:1px solid var(--line);border-radius:10px;background:var(--paper);color:var(--ink);width:100%}
input:focus,select:focus,textarea:focus{outline:2px solid var(--green2);outline-offset:1px}
label{display:block;font-weight:600;font-size:14px;margin-bottom:6px}.field{margin-bottom:16px}.qty{width:90px}
.panel{background:var(--paper);border:1px solid var(--line);border-radius:18px;padding:26px}
.narrow{max-width:460px;margin:20px auto}.cols{display:grid;grid-template-columns:1.5fr 1fr;gap:26px;align-items:start}
table{width:100%;border-collapse:collapse}th{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);text-align:left;padding:8px}td{padding:12px 8px;border-top:1px solid var(--line);vertical-align:middle}
td.num,th.num{text-align:right}.ci{display:flex;gap:12px;align-items:center}.ci svg{width:64px;height:64px;border-radius:10px;flex:none}
.sum div{display:flex;justify-content:space-between;padding:6px 0}.sum .tot{border-top:1px solid var(--line);margin-top:8px;padding-top:12px;font-weight:700;font-size:18px}
.ok{color:var(--green)}.err{color:#b3261e}.note{background:#f6efdd;border:1px solid #ecdcb4;border-radius:12px;padding:12px 16px;font-size:14px;margin-bottom:18px}
footer{border-top:1px solid var(--line);background:var(--paper);margin-top:30px}footer .bar{justify-content:space-between;color:var(--muted);font-size:14px}
@media(max-width:820px){.hero{grid-template-columns:1fr;padding:26px}.hero h1{font-size:34px}.pd,.cols,.perks{grid-template-columns:1fr}.search{order:3;max-width:none;flex-basis:100%}nav.main{gap:14px}}
"""

_WRAP = '<svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{label}"><defs><linearGradient id="g{n}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{b}"/><stop offset="1" stop-color="{c2}" stop-opacity=".55"/></linearGradient></defs><rect width="200" height="200" fill="url(#g{n})"/>{shapes}</svg>'


def _shapes(kind: str, c1: str, c2: str) -> str:
    cream = "#fffaf0"
    if kind == "tote":
        return (f'<path d="M70 82c0-34 60-34 60 0" fill="none" stroke="{cream}" stroke-width="7" stroke-linecap="round"/>'
                f'<path d="M48 80h104l10 96H38z" fill="{c1}"/><path d="M48 80h104l3 28H45z" fill="{cream}" opacity=".35"/>'
                f'<circle cx="72" cy="132" r="7" fill="{cream}" opacity=".8"/><circle cx="100" cy="132" r="7" fill="{cream}" opacity=".8"/><circle cx="128" cy="132" r="7" fill="{cream}" opacity=".8"/><circle cx="86" cy="154" r="7" fill="{cream}" opacity=".8"/><circle cx="114" cy="154" r="7" fill="{cream}" opacity=".8"/>')
    if kind == "jar":
        return (f'<rect x="58" y="62" width="84" height="22" rx="6" fill="{c1}"/><rect x="50" y="82" width="100" height="82" rx="14" fill="{cream}"/>'
                f'<rect x="64" y="104" width="72" height="34" rx="6" fill="{c1}" opacity=".85"/><circle cx="100" cy="121" r="9" fill="{cream}"/>')
    if kind == "jug":
        return (f'<path d="M84 44h32v24c26 10 38 36 34 66-3 22-22 34-50 34s-47-12-50-34c-4-30 8-56 34-66z" fill="{c1}"/>'
                f'<path d="M150 90c24 0 24 44-6 48" fill="none" stroke="{c1}" stroke-width="9" stroke-linecap="round"/>'
                f'<path d="M62 118c24 14 52 14 76 0" fill="none" stroke="{cream}" stroke-width="5" opacity=".7"/>')
    if kind == "basket":
        lines = "".join(f'<path d="M{44 + i * 4} {96 + i * 14}h{112 - i * 8}" stroke="{cream}" stroke-width="3" opacity=".6"/>' for i in range(5))
        return (f'<path d="M44 96h112l-12 70H56z" fill="{c1}"/>{lines}<rect x="40" y="78" width="120" height="20" rx="8" fill="{c1}"/>'
                f'<path d="M82 78c0-22 36-22 36 0" fill="none" stroke="{c1}" stroke-width="8" stroke-linecap="round"/>')
    if kind == "soap":
        return (f'<rect x="44" y="100" width="100" height="44" rx="12" fill="{c1}" transform="rotate(-8 94 122)"/>'
                f'<rect x="60" y="70" width="100" height="44" rx="12" fill="{c1}" opacity=".85" transform="rotate(6 110 92)"/>'
                f'<rect x="52" y="132" width="100" height="40" rx="12" fill="{c1}" opacity=".7"/><circle cx="148" cy="64" r="9" fill="{cream}" opacity=".6"/><circle cx="164" cy="82" r="5" fill="{cream}" opacity=".5"/>')
    if kind == "sandal":
        return (f'<g transform="rotate(-18 100 130)"><ellipse cx="100" cy="132" rx="70" ry="24" fill="{c1}"/><ellipse cx="100" cy="127" rx="64" ry="19" fill="{cream}" opacity=".55"/></g>'
                f'<path d="M66 134c14-32 40-40 56-34" fill="none" stroke="{c1}" stroke-width="13" stroke-linecap="round"/>'
                f'<path d="M96 138c12-26 30-36 50-34" fill="none" stroke="{c1}" stroke-width="13" stroke-linecap="round"/>')
    if kind == "runner":
        stripes = "".join(f'<rect x="{30 + i * 22}" y="70" width="10" height="60" fill="{cream}" opacity=".7"/>' for i in range(7))
        return f'<rect x="24" y="64" width="152" height="72" rx="6" fill="{c1}"/>{stripes}<path d="M24 142l8 14M52 142l-4 14M148 142l4 14M176 142l-8 14" stroke="{c1}" stroke-width="4"/>'
    if kind == "beads":
        dots = "".join(f'<circle cx="{100 + 56 * math.cos(a / 12 * 6.283 + 3.6)}" cy="{110 + 50 * math.sin(a / 12 * 6.283 + 3.6)}" r="{10 if a % 2 else 7}" fill="{c1 if a % 3 else cream}"/>' for a in range(12))
        return f'<circle cx="100" cy="110" r="56" fill="none" stroke="{c1}" stroke-width="2" opacity=".4"/>{dots}<circle cx="100" cy="110" r="30" fill="{cream}" opacity=".35"/>'
    if kind == "scarf":
        return (f'<path d="M30 70c40-26 100 26 140-6v50c-40 32-100-20-140 6z" fill="{c1}"/>'
                f'<path d="M30 96c40-26 100 26 140-6" fill="none" stroke="{cream}" stroke-width="5" opacity=".8"/>'
                f'<circle cx="60" cy="86" r="6" fill="{cream}" opacity=".7"/><circle cx="100" cy="98" r="6" fill="{cream}" opacity=".7"/><circle cx="140" cy="84" r="6" fill="{cream}" opacity=".7"/>'
                f'<path d="M36 118v34M52 114v38M164 82v38M148 88v36" stroke="{c1}" stroke-width="4"/>')
    if kind == "spoon":
        return "".join(f'<g transform="rotate({r} 100 110)"><ellipse cx="100" cy="{y}" rx="{w}" ry="{h}" fill="{c1}"/><rect x="96" y="{y}" width="8" height="{l}" rx="4" fill="{c1}"/></g>' for r, y, w, h, l in [(-22, 52, 15, 22, 96), (0, 46, 18, 26, 108), (22, 56, 13, 19, 88)])
    if kind == "earrings":
        return (f'<path d="M70 40c0-14 16-14 16 0v18" fill="none" stroke="{c1}" stroke-width="5"/><path d="M130 40c0-14 16-14 16 0v18" fill="none" stroke="{c1}" stroke-width="5" transform="translate(-16 0)"/>'
                f'<ellipse cx="78" cy="104" rx="20" ry="34" fill="{cream}"/><ellipse cx="78" cy="104" rx="20" ry="34" fill="none" stroke="{c1}" stroke-width="4"/><path d="M78 74c-7 20-7 40 0 60" fill="none" stroke="{c1}" stroke-width="3"/>'
                f'<ellipse cx="122" cy="104" rx="20" ry="34" fill="{cream}"/><ellipse cx="122" cy="104" rx="20" ry="34" fill="none" stroke="{c1}" stroke-width="4"/><path d="M122 74c-7 20-7 40 0 60" fill="none" stroke="{c1}" stroke-width="3"/>')
    # fan
    blades = "".join(f'<path d="M100 150L{100 + 78 * math.cos(a)} {150 - 100 * math.sin(a)}" stroke="{c1 if i % 2 else cream}" stroke-width="16" stroke-linecap="round" opacity=".9"/>' for i, a in enumerate([0.5 + k * 0.36 for k in range(7)]))
    return f'{blades}<rect x="94" y="146" width="12" height="40" rx="6" fill="{c1}"/>'


def art(p: dict) -> str:
    c1, c2 = p["c"]
    return _WRAP.format(n=p["id"], label=html.escape(p["name"]), b="#f5ecdc", c2=c2, shapes=_shapes(p["art"], c1, c2))


def money(n: int) -> str:
    return f"NGN {n:,}"


def create_shop(base: str = "", expose_log: bool = True) -> FastAPI:
    base = base.rstrip("/")
    app = FastAPI(title="Kora Goods", docs_url=None, redoc_url=None, openapi_url=None)
    sessions: dict[str, dict] = {}
    log: list[dict] = []

    def u(path: str) -> str:
        return f"{base}{path}" if path.startswith("/") else path

    def session_of(sid: str | None) -> dict:
        if sid and sid in sessions:
            return sessions[sid]
        return {"user": None, "cart": {}, "orders": []}

    def ensure(resp: Response, sid: str | None) -> str:
        if sid and sid in sessions:
            return sid
        if len(sessions) >= MAX_SESSIONS:
            sessions.pop(next(iter(sessions)))
        sid = secrets.token_urlsafe(16)
        sessions[sid] = {"user": None, "cart": {}, "orders": []}
        resp.set_cookie("sid", sid, httponly=True, samesite="lax", path=base or "/")
        return sid

    def totals(cart: dict[int, int]) -> tuple[int, int, int]:
        sub = sum(BY_ID[i]["price"] * q for i, q in cart.items())
        fee = 0 if (not cart or sub >= FREE_DELIVERY_OVER) else DELIVERY_FEE
        return sub, fee, sub + fee

    def page(title: str, body: str, s: dict, status: int = 200) -> HTMLResponse:
        count = sum(s["cart"].values())
        badge = f'<span class="badge">{count}</span>' if count else ""
        who = (f'<a href="{u("/account")}">{html.escape(s["user"])}</a><a href="{u("/logout")}">Sign out</a>' if s["user"]
               else f'<a href="{u("/login")}">Sign in</a>')
        doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} | Kora Goods</title><style>{CSS}</style></head><body>
<div class="lab">Demo store for the Viona detection lab. Fictional products. No payments are taken.</div>
<header class="top"><div class="bar"><a class="brand" href="{u('/')}"><i></i>Kora Goods</a>
<form class="search" action="{u('/search')}" method="get"><input type="search" name="q" placeholder="Search for bags, soap, baskets" aria-label="Search products"></form>
<nav class="main"><a href="{u('/')}">Shop</a><a href="{u('/about')}">About</a><a href="{u('/cart')}">Cart{badge}</a>{who}</nav></div></header>
<main>{body}</main>
<footer><div class="bar"><span>Kora Goods: everyday goods, made by hand.</span><span>A fictional store built for a final-year network security project.</span></div></footer></body></html>"""
        return HTMLResponse(doc, status_code=status)

    def card(p: dict) -> str:
        return (f'<div class="card"><a href="{u(f"/product/{p["id"]}")}" aria-label="{html.escape(p["name"])}">{art(p)}</a>'
                f'<div class="in"><span class="tag">{html.escape(p["cat"])}</span><a class="t" href="{u(f"/product/{p["id"]}")}">{html.escape(p["name"])}</a>'
                f'<span class="muted">{html.escape(p["blurb"])}</span><div class="row"><span class="price">{money(p["price"])}</span>'
                f'<form method="post" action="{u("/cart/add")}"><input type="hidden" name="pid" value="{p["id"]}"><button type="submit">Add</button></form></div></div></div>')

    @app.middleware("http")
    async def access_log(request, call_next):
        start = time.time()
        response = await call_next(request)
        log.append({"t": round(start, 3), "ip": request.client.host if request.client else "-", "method": request.method,
                    "path": request.url.path, "status": response.status_code})
        del log[:-2000]
        return response

    @app.get("/", response_class=HTMLResponse)
    def home(cat: str = "", sort: str = "", sid: Annotated[str | None, Cookie()] = None):
        s = session_of(sid)
        items = [p for p in PRODUCTS if not cat or p["cat"] == cat]
        if sort == "low":
            items = sorted(items, key=lambda p: p["price"])
        elif sort == "high":
            items = sorted(items, key=lambda p: -p["price"])
        chips = f'<a class="chip{"" if cat else " on"}" href="{u("/")}">All</a>' + "".join(
            f'<a class="chip{" on" if cat == c else ""}" href="{u(f"/?cat={c}")}">{c}</a>' for c in CATEGORIES)
        hero = ""
        if not cat:
            hero = f"""<section class="hero"><div><span class="tag">New this season</span><h1>Everyday goods, made by hand</h1>
<p>Bags, baskets, soap, cloth and more from makers across West Africa. Honest materials, simple designs, made to last.</p>
<a class="btn" href="#shop">Shop now</a> <a class="btn alt" href="{u('/about')}">Our story</a></div>
<div class="art">{art(PRODUCTS[0])}{art(PRODUCTS[8])}{art(PRODUCTS[2])}{art(PRODUCTS[10])}</div></section>"""
        sorter = (f'<span class="muted">Sort: <a href="{u("/?sort=low" + (f"&cat={cat}" if cat else ""))}">Price low to high</a> / '
                  f'<a href="{u("/?sort=high" + (f"&cat={cat}" if cat else ""))}">high to low</a></span>')
        perks = f"""<div class="perks"><div class="perk"><strong>Made by hand</strong>Every item is cut, woven or dyed by a maker, not a machine line.</div>
<div class="perk"><strong>Free delivery over {money(FREE_DELIVERY_OVER)}</strong>Otherwise a flat {money(DELIVERY_FEE)} anywhere in the country.</div>
<div class="perk"><strong>Easy returns</strong>Changed your mind? Send it back within 14 days.</div></div>"""
        body = f"""{hero}<div id="shop" class="sec"><h2>{html.escape(cat) if cat else "All products"}</h2>{sorter}</div><div class="chips">{chips}</div>
<div class="grid">{"".join(card(p) for p in items)}</div>{"" if cat else perks}"""
        return page("Home", body, s)

    @app.get("/product/{pid}", response_class=HTMLResponse)
    def product(pid: int, sid: Annotated[str | None, Cookie()] = None):
        s = session_of(sid)
        p = BY_ID.get(pid)
        if not p:
            return page("Not found", f'<div class="panel narrow"><h1>Product not found</h1><p class="muted">That product does not exist.</p><a class="btn" href="{u("/")}">Back to the shop</a></div>', s, 404)
        related = [q for q in PRODUCTS if q["cat"] == p["cat"] and q["id"] != p["id"]][:4] or [q for q in PRODUCTS if q["id"] != p["id"]][:4]
        opts = "".join(f"<option>{i}</option>" for i in range(1, 11))
        body = f"""<p class="muted"><a href="{u('/')}">Shop</a> / <a href="{u(f"/?cat={p['cat']}")}">{html.escape(p['cat'])}</a> / {html.escape(p['name'])}</p>
<div class="pd"><div class="pic">{art(p)}</div><div><span class="tag">{html.escape(p['cat'])}</span><h1>{html.escape(p['name'])}</h1>
<p class="price">{money(p['price'])}</p><p>{html.escape(p['desc'])}</p>
<form method="post" action="{u('/cart/add')}"><input type="hidden" name="pid" value="{p['id']}">
<div class="field"><label for="q">Quantity</label><select id="q" name="qty" class="qty">{opts}</select></div><button type="submit">Add to cart</button></form>
<p class="muted" style="margin-top:18px">Free delivery over {money(FREE_DELIVERY_OVER)}. Returns within 14 days.</p></div></div>
<div class="sec" style="margin-top:44px"><h2>You may also like</h2></div><div class="grid">{"".join(card(q) for q in related)}</div>"""
        return page(p["name"], body, s)

    @app.get("/search", response_class=HTMLResponse)
    def search(q: str = "", sid: Annotated[str | None, Cookie()] = None):
        s = session_of(sid)
        needle = q.strip().lower()[:80]
        hits = [p for p in PRODUCTS if needle and (needle in p["name"].lower() or needle in p["cat"].lower() or needle in p["blurb"].lower() or needle in p["desc"].lower())]
        shown = html.escape(q.strip()[:80])
        grid = "".join(card(p) for p in hits) if hits else f'<div class="panel"><p>Nothing matched "{shown}". Try "bag", "soap" or "home".</p></div>'
        body = f'<div class="sec"><h2>Search results</h2><span class="muted">{len(hits)} result(s) for "{shown}"</span></div><div class="grid">{grid}</div>'
        return page("Search", body, s)

    @app.post("/cart/add")
    def cart_add(pid: Annotated[int, Form()], qty: Annotated[int, Form()] = 1, sid: Annotated[str | None, Cookie()] = None):
        resp = RedirectResponse(u("/cart"), status_code=303)
        sid = ensure(resp, sid)
        if pid in BY_ID:
            cart = sessions[sid]["cart"]
            cart[pid] = max(1, min(cart.get(pid, 0) + max(1, min(qty, 10)), 20))
        return resp

    @app.post("/cart/update")
    def cart_update(pid: Annotated[int, Form()], qty: Annotated[int, Form()], sid: Annotated[str | None, Cookie()] = None):
        resp = RedirectResponse(u("/cart"), status_code=303)
        if sid in sessions and pid in BY_ID:
            if qty <= 0:
                sessions[sid]["cart"].pop(pid, None)
            else:
                sessions[sid]["cart"][pid] = min(qty, 20)
        return resp

    @app.get("/cart", response_class=HTMLResponse)
    def cart(sid: Annotated[str | None, Cookie()] = None):
        s = session_of(sid)
        if not s["cart"]:
            return page("Cart", f'<div class="panel narrow" style="text-align:center"><h1>Your cart is empty</h1><p class="muted">Nothing here yet. Have a look around.</p><a class="btn" href="{u("/")}">Keep shopping</a></div>', s)
        rows = ""
        for i, q in s["cart"].items():
            p = BY_ID[i]
            rows += (f'<tr><td><div class="ci">{art(p)}<div><a href="{u(f"/product/{i}")}"><strong>{html.escape(p["name"])}</strong></a><br><span class="muted">{money(p["price"])} each</span></div></div></td>'
                     f'<td><form method="post" action="{u("/cart/update")}" style="display:flex;gap:6px;align-items:center"><input type="hidden" name="pid" value="{i}">'
                     f'<input type="number" name="qty" value="{q}" min="0" max="20" style="width:76px" aria-label="Quantity"><button type="submit" class="link">Update</button></form></td>'
                     f'<td class="num"><strong>{money(p["price"] * q)}</strong></td></tr>')
        sub, fee, total = totals(s["cart"])
        fee_txt = "Free" if fee == 0 else money(fee)
        body = f"""<div class="sec"><h2>Your cart</h2></div><div class="cols"><div class="panel"><table><tr><th>Item</th><th>Quantity</th><th class="num">Price</th></tr>{rows}</table></div>
<div class="panel sum"><h3 style="margin-top:0">Order summary</h3><div><span>Subtotal</span><span>{money(sub)}</span></div><div><span>Delivery</span><span>{fee_txt}</span></div>
<div class="tot"><span>Total</span><span>{money(total)}</span></div><p class="muted" style="font-size:14px">Free delivery over {money(FREE_DELIVERY_OVER)}.</p><a class="btn" href="{u('/checkout')}" style="width:100%;text-align:center">Checkout</a></div></div>"""
        return page("Cart", body, s)

    @app.get("/checkout", response_class=HTMLResponse)
    def checkout_form(sid: Annotated[str | None, Cookie()] = None):
        s = session_of(sid)
        if not s["cart"]:
            return RedirectResponse(u("/cart"), status_code=303)
        sub, fee, total = totals(s["cart"])
        lines = "".join(f'<div><span>{html.escape(BY_ID[i]["name"])} x {q}</span><span>{money(BY_ID[i]["price"] * q)}</span></div>' for i, q in s["cart"].items())
        body = f"""<div class="sec"><h2>Checkout</h2></div><div class="cols"><form class="panel" method="post" action="{u('/checkout')}">
<div class="note">This is a demo store. It records a test order only. Do not enter real personal or card details.</div>
<div class="field"><label for="n">Name for the order</label><input id="n" type="text" name="name" maxlength="60" required></div>
<div class="field"><label for="a">Delivery address (test)</label><input id="a" type="text" name="address" maxlength="120" placeholder="Any made-up address"></div>
<div class="field"><label for="d">Delivery note</label><input id="d" type="text" name="note" maxlength="120"></div>
<button type="submit">Place test order</button></form>
<div class="panel sum"><h3 style="margin-top:0">Your order</h3>{lines}<div><span>Delivery</span><span>{"Free" if fee == 0 else money(fee)}</span></div><div class="tot"><span>Total</span><span>{money(total)}</span></div></div></div>"""
        return page("Checkout", body, s)

    @app.post("/checkout", response_class=HTMLResponse)
    def checkout(name: Annotated[str, Form()], address: Annotated[str, Form()] = "", note: Annotated[str, Form()] = "", sid: Annotated[str | None, Cookie()] = None):
        s = session_of(sid)
        if not s["cart"]:
            return RedirectResponse(u("/cart"), status_code=303)
        sub, fee, total = totals(s["cart"])
        ref = secrets.token_hex(3).upper()
        order = {"ref": ref, "total": total, "items": sum(s["cart"].values())}
        s["orders"].append(order)
        s["cart"].clear()
        body = f"""<div class="panel narrow" style="text-align:center"><h1>Thank you, {html.escape(name[:60])}</h1><p class="ok"><strong>Test order {ref} placed.</strong></p>
<p>{order['items']} item(s), total {money(total)}. No payment was taken and nothing will be shipped.</p><a class="btn" href="{u('/')}">Back to the shop</a></div>"""
        return page("Order placed", body, s)

    @app.get("/login", response_class=HTMLResponse)
    def login_form(sid: Annotated[str | None, Cookie()] = None, error: str = ""):
        msg = '<p class="err">Wrong username or password.</p>' if error else ""
        body = f"""<form class="panel narrow" method="post" action="{u('/login')}"><h1 style="margin-top:0">Sign in</h1>{msg}
<div class="field"><label for="u">Username</label><input id="u" type="text" name="username" required autocomplete="username"></div>
<div class="field"><label for="p">Password</label><input id="p" type="password" name="password" required autocomplete="current-password"></div>
<button type="submit">Sign in</button><p class="muted" style="margin-bottom:0">Demo account: <strong>demo</strong> / <strong>demo-pass</strong></p></form>"""
        return page("Sign in", body, session_of(sid))

    @app.post("/login")
    def login(username: Annotated[str, Form()], password: Annotated[str, Form()], sid: Annotated[str | None, Cookie()] = None):
        if USERS.get(username) != password:
            return RedirectResponse(u("/login?error=1"), status_code=303)
        resp = RedirectResponse(u("/account"), status_code=303)
        sid = ensure(resp, sid)
        sessions[sid]["user"] = username
        return resp

    @app.get("/account", response_class=HTMLResponse)
    def account(sid: Annotated[str | None, Cookie()] = None):
        s = session_of(sid)
        if not s["user"]:
            return RedirectResponse(u("/login"), status_code=303)
        orders = "".join(f'<tr><td>{o["ref"]}</td><td>{o["items"]}</td><td class="num">{money(o["total"])}</td></tr>' for o in s["orders"]) or '<tr><td colspan="3" class="muted">No orders yet.</td></tr>'
        body = f"""<div class="panel narrow" style="max-width:640px"><h1 style="margin-top:0">Hello, {html.escape(s['user'])}</h1><p class="muted">Your test orders in this session.</p>
<table><tr><th>Reference</th><th>Items</th><th class="num">Total</th></tr>{orders}</table><p><a class="btn" href="{u('/')}">Keep shopping</a></p></div>"""
        return page("Account", body, s)

    @app.get("/logout")
    def logout(sid: Annotated[str | None, Cookie()] = None):
        sessions.pop(sid or "", None)
        resp = RedirectResponse(u("/"), status_code=303)
        resp.delete_cookie("sid", path=base or "/")
        return resp

    @app.get("/about", response_class=HTMLResponse)
    def about(sid: Annotated[str | None, Cookie()] = None):
        body = """<div class="panel" style="max-width:760px;margin:0 auto"><h1 style="margin-top:0">About Kora Goods</h1>
<p>Kora Goods is a fictional online shop. It was built for a final-year project on detecting network attacks with machine learning, so that the detector has a real website to protect.</p>
<p>The shop works like any small store: you can browse products, search, add items to a cart, sign in and place a test order. It sells nothing, takes no payment details and ships nothing.</p>
<p class="muted">The products, makers and prices are made up.</p></div>"""
        return page("About", body, session_of(sid))

    @app.get("/lab/requests")
    def recent_requests(n: int = 50):
        """Recent requests as the shop saw them (the lab's own record of what was sent)."""
        if not expose_log:
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        return log[-max(1, min(n, 500)):]

    return app
