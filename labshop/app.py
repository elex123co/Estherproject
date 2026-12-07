"""Kora Goods: a small fictional web shop used as the *protected asset* in the Viona lab.

It exists so the lab has something realistic to browse, search, log in to and check out of.
It takes no payment details and sells nothing. Run it inside the isolated lab network only.

    python labshop/app.py            # serves on http://0.0.0.0:9000
"""
from __future__ import annotations

import html
import os
import secrets
import time
from typing import Annotated

import uvicorn
from fastapi import Cookie, FastAPI, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse

PRODUCTS = [
    {"id": 1, "name": "Ankara tote bag", "price": 18500, "tag": "Bags", "blurb": "Hand-stitched cotton tote with an inner zip pocket."},
    {"id": 2, "name": "Shea butter, 250 g", "price": 4200, "tag": "Care", "blurb": "Unrefined shea butter for skin and hair."},
    {"id": 3, "name": "Clay water jug", "price": 9800, "tag": "Home", "blurb": "Keeps water cool. Glazed inside, raw outside."},
    {"id": 4, "name": "Woven raffia basket", "price": 12000, "tag": "Home", "blurb": "Medium storage basket with a lid."},
    {"id": 5, "name": "Black soap, 3 bars", "price": 3500, "tag": "Care", "blurb": "Traditional black soap, cut by hand."},
    {"id": 6, "name": "Leather sandals", "price": 22000, "tag": "Shoes", "blurb": "Flat sandals, vegetable-tanned leather."},
    {"id": 7, "name": "Indigo table runner", "price": 7600, "tag": "Home", "blurb": "Hand-dyed cotton, 180 cm."},
    {"id": 8, "name": "Beaded bracelet set", "price": 5400, "tag": "Jewellery", "blurb": "Set of three glass-bead bracelets."},
]
BY_ID = {p["id"]: p for p in PRODUCTS}
USERS = {"demo": "demo-pass"}  # lab account only. The login page exists so brute-force tests have something to hit.
SESSIONS: dict[str, dict] = {}
LOG: list[dict] = []

app = FastAPI(title="Kora Goods (lab shop)", docs_url=None, redoc_url=None)

CSS = """
:root{--bg:#0f1720;--surface:#161f2b;--line:#263445;--text:#e6edf3;--muted:#92a0b0;--accent:#4cc2d9;--warn:#e0b252}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif}
a{color:var(--accent);text-decoration:none}header{display:flex;gap:16px;align-items:center;padding:12px 20px;border-bottom:1px solid var(--line);background:var(--surface);flex-wrap:wrap}
.brand{font-weight:650;font-size:18px;color:var(--text)}nav{display:flex;gap:16px;margin-left:auto}main{max-width:980px;margin:0 auto;padding:20px}
.lab{background:#2a2410;color:var(--warn);border-bottom:1px solid #4a3f17;padding:8px 20px;font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:14px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:14px;display:flex;flex-direction:column;gap:6px}
.tag{font-size:12px;color:var(--muted)}.price{font-weight:600}.muted{color:var(--muted)}
button,.btn,input{font:inherit}button,.btn{background:var(--accent);color:#06222a;border:0;border-radius:6px;padding:8px 14px;cursor:pointer;font-weight:600;display:inline-block}
input[type=text],input[type=password],input[type=search]{background:var(--bg);color:var(--text);border:1px solid var(--line);border-radius:6px;padding:8px 10px;width:100%;max-width:340px}
table{width:100%;border-collapse:collapse}td,th{padding:8px;border-bottom:1px solid var(--line);text-align:left}
form.inline{display:inline}.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.err{color:#f08a8a}.ok{color:#7fd6a0}
"""


def money(n: int) -> str:
    return f"NGN {n:,}"


def page(title: str, body: str, user: str | None = None) -> HTMLResponse:
    who = f'<span class="muted">Signed in as {html.escape(user)}</span> <a href="/logout">Sign out</a>' if user else '<a href="/login">Sign in</a>'
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} - Kora Goods</title><style>{CSS}</style></head><body>
<div class="lab">Lab shop. Fictional store for the Viona detection lab. No real products and no payments are taken.</div>
<header><a class="brand" href="/">Kora Goods</a>
<form action="/search" method="get" class="inline"><input type="search" name="q" placeholder="Search products" aria-label="Search"></form>
<nav><a href="/cart">Cart</a>{who}</nav></header><main>{body}</main></body></html>"""
    return HTMLResponse(doc)


def session_of(sid: str | None) -> dict:
    if sid and sid in SESSIONS:
        return SESSIONS[sid]
    return {"user": None, "cart": {}}


def product_card(p: dict) -> str:
    return f"""<div class="card"><span class="tag">{html.escape(p['tag'])}</span>
<a href="/product/{p['id']}"><strong>{html.escape(p['name'])}</strong></a><span class="muted">{html.escape(p['blurb'])}</span>
<span class="price">{money(p['price'])}</span></div>"""


@app.middleware("http")
async def access_log(request, call_next):
    start = time.time()
    response = await call_next(request)
    LOG.append({"t": round(start, 3), "ip": request.client.host if request.client else "-", "method": request.method,
                "path": request.url.path, "status": response.status_code})
    del LOG[:-2000]
    return response


@app.get("/", response_class=HTMLResponse)
def home(sid: Annotated[str | None, Cookie()] = None):
    s = session_of(sid)
    return page("Home", "<h1>Everyday goods, made by hand</h1><div class='grid'>" + "".join(product_card(p) for p in PRODUCTS) + "</div>", s["user"])


@app.get("/product/{pid}", response_class=HTMLResponse)
def product(pid: int, sid: Annotated[str | None, Cookie()] = None):
    s = session_of(sid)
    p = BY_ID.get(pid)
    if not p:
        missing = page("Not found", "<h1>Product not found</h1><p><a href='/'>Back to the shop</a></p>", s["user"])
        missing.status_code = 404
        return missing
    body = f"""<p class="tag">{html.escape(p['tag'])}</p><h1>{html.escape(p['name'])}</h1><p>{html.escape(p['blurb'])}</p>
<p class="price">{money(p['price'])}</p><form method="post" action="/cart/add"><input type="hidden" name="pid" value="{p['id']}"><button>Add to cart</button></form>"""
    return page(p["name"], body, s["user"])


@app.get("/search", response_class=HTMLResponse)
def search(q: str = "", sid: Annotated[str | None, Cookie()] = None):
    s = session_of(sid)
    needle = q.strip().lower()[:80]
    hits = [p for p in PRODUCTS if needle and (needle in p["name"].lower() or needle in p["tag"].lower() or needle in p["blurb"].lower())]
    body = f"<h1>Search</h1><p class='muted'>{len(hits)} result(s) for {html.escape(q[:80])}</p><div class='grid'>" + "".join(product_card(p) for p in hits) + "</div>"
    return page("Search", body, s["user"])


@app.post("/cart/add")
def cart_add(pid: Annotated[int, Form()], sid: Annotated[str | None, Cookie()] = None):
    resp = RedirectResponse("/cart", status_code=303)
    if sid not in SESSIONS:
        sid = secrets.token_urlsafe(16)
        SESSIONS[sid] = {"user": None, "cart": {}}
        resp.set_cookie("sid", sid, httponly=True, samesite="lax")
    if pid in BY_ID:
        cart = SESSIONS[sid]["cart"]
        cart[pid] = min(cart.get(pid, 0) + 1, 20)
    return resp


@app.get("/cart", response_class=HTMLResponse)
def cart(sid: Annotated[str | None, Cookie()] = None):
    s = session_of(sid)
    if not s["cart"]:
        return page("Cart", "<h1>Your cart</h1><p class='muted'>The cart is empty.</p><p><a href='/'>Keep shopping</a></p>", s["user"])
    rows = "".join(f"<tr><td>{html.escape(BY_ID[i]['name'])}</td><td>{q}</td><td>{money(BY_ID[i]['price'] * q)}</td></tr>" for i, q in s["cart"].items())
    total = sum(BY_ID[i]["price"] * q for i, q in s["cart"].items())
    body = f"<h1>Your cart</h1><table><tr><th>Item</th><th>Qty</th><th>Price</th></tr>{rows}<tr><td colspan='2'><strong>Total</strong></td><td><strong>{money(total)}</strong></td></tr></table><p><a class='btn' href='/checkout'>Checkout</a></p>"
    return page("Cart", body, s["user"])


@app.get("/checkout", response_class=HTMLResponse)
def checkout_form(sid: Annotated[str | None, Cookie()] = None):
    s = session_of(sid)
    if not s["cart"]:
        return RedirectResponse("/cart", status_code=303)
    body = """<h1>Checkout</h1><p class="muted">Lab checkout. It records an order note only. Do not enter any real personal or card details.</p>
<form method="post" action="/checkout"><p><label>Name for the order<br><input type="text" name="name" maxlength="60" required></label></p>
<p><label>Delivery note<br><input type="text" name="note" maxlength="120"></label></p><button>Place test order</button></form>"""
    return page("Checkout", body, s["user"])


@app.post("/checkout", response_class=HTMLResponse)
def checkout(name: Annotated[str, Form()], note: Annotated[str, Form()] = "", sid: Annotated[str | None, Cookie()] = None):
    s = session_of(sid)
    if not s["cart"]:
        return RedirectResponse("/cart", status_code=303)
    s["cart"].clear()
    ref = secrets.token_hex(3).upper()
    return page("Order placed", f"<h1>Test order placed</h1><p class='ok'>Reference {ref}. No payment was taken.</p><p>Thanks, {html.escape(name[:60])}.</p><p><a href='/'>Back to the shop</a></p>", s["user"])


@app.get("/login", response_class=HTMLResponse)
def login_form(sid: Annotated[str | None, Cookie()] = None, error: str = ""):
    msg = "<p class='err'>Wrong username or password.</p>" if error else ""
    body = f"""<h1>Sign in</h1>{msg}<form method="post" action="/login"><p><label>Username<br><input type="text" name="username" required></label></p>
<p><label>Password<br><input type="password" name="password" required></label></p><button>Sign in</button></form>
<p class="muted">Lab account: demo / demo-pass</p>"""
    return page("Sign in", body, session_of(sid)["user"])


@app.post("/login")
def login(username: Annotated[str, Form()], password: Annotated[str, Form()], sid: Annotated[str | None, Cookie()] = None):
    if USERS.get(username) != password:
        return RedirectResponse("/login?error=1", status_code=303)
    resp = RedirectResponse("/", status_code=303)
    if sid not in SESSIONS:
        sid = secrets.token_urlsafe(16)
        SESSIONS[sid] = {"user": None, "cart": {}}
        resp.set_cookie("sid", sid, httponly=True, samesite="lax")
    SESSIONS[sid]["user"] = username
    return resp


@app.get("/logout")
def logout(response: Response, sid: Annotated[str | None, Cookie()] = None):
    SESSIONS.pop(sid or "", None)
    resp = RedirectResponse("/", status_code=303)
    resp.delete_cookie("sid")
    return resp


@app.get("/lab/requests")
def recent_requests(n: int = 50):
    """Recent requests as the shop saw them (the lab's own record of what was sent)."""
    return LOG[-max(1, min(n, 500)):]


if __name__ == "__main__":
    uvicorn.run(app, host=os.environ.get("SHOP_HOST", "0.0.0.0"), port=int(os.environ.get("SHOP_PORT", "9000")), log_level="warning")
