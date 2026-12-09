# Tunnelify Panel 🛡

[English](#english) | [فارسی](#persian)

---

<a id="english"></a>
## English

**Tunnelify Panel** is a free, open-source (MIT) self-hosted web panel for managing VLESS users on 3x-ui servers, with a built-in clean-IP scanner. Persian RTL first, with an English toggle. Stdlib-only Python — no pip packages, no external CDN or fonts (offline-first).

> **Not the shop bot.** This panel is different from Mori's `@tunnelifybot` shop bot — same brand family, different product. The shop bot sells VPN subscriptions; this panel is a free tool anyone can self-host to manage their own 3x-ui servers. No payments, no shop, no resellers here.

### Features

- **Dashboard** — servers with live user/traffic totals
- **Users** — create, search, toggle, extend, reset traffic, delete
- **VLESS links + QR codes** — per user, with copy buttons (QR via Nayuki's qrcodegen, MIT, vendored in `static/qrcodegen.js`)
- **Clean-IP scanner** — TCP-connect timing to Cloudflare IPs, fastest 10
- **Multi-server** — manage several 3x-ui panels from one place
- **Demo mode** — fake data, zero network access; explore safely
- **Admin login** — salted-hash password, token session (real mode only)

### Quick start

```bash
git clone https://github.com/morinohikarii/tunnelify-panel.git
cd tunnelify-panel
python3 panel.py --demo        # demo mode: http://127.0.0.1:8080
```

Demo mode runs with fake servers and fake users — nothing touches the network. Click around, create users, run the scanner, open a user to see the VLESS link + QR.

### Point it at a real 3x-ui panel

```bash
cp config.example.json config.json
# edit config.json:
#   "demo_mode": false
#   "servers": [{ "id": "sg", "name": "Singapore",
#                  "host": "sg.example.com",
#                  "panel": "http://127.0.0.1:28765/mori-panel",
#                  "user": "mori",
#                  "pass_file": "/root/panel-password.txt",   # or "password": "..."
#                  "inbound_id": 1 }]
python3 panel.py
```

On first start in real mode, the panel generates a random admin password, prints it **once**, and saves only its salted hash to `config.json`. Log in with it in the UI (top-right "Login" button).

The panel talks to 3x-ui the same way the official UI does: session cookie + CSRF token, `GET /panel/api/inbounds/list`, `POST /panel/api/clients/add`, `GET /panel/api/clients/get/{email}`, `POST /panel/api/clients/update` (full client object — partial bodies zero other fields), `POST /panel/api/clients/del/{email}`.

### Config reference (`config.json`)

| Key | Default | What it does |
|---|---|---|
| `demo_mode` | `true` | Fake data, no network. Set `false` for real servers |
| `host` / `port` | `127.0.0.1` / `8080` | Listen address |
| `servers` | `[]` | 3x-ui servers (see above) |
| `admin_pass` | `{"salt":"","hash":""}` | Empty = generate a random admin password on first real-mode start |
| `servers[].pass_file` | — | Path to a file holding the panel password (preferred over `password`) |
| `servers[].inbound_id` | `0` | `0` = auto, first VLESS inbound |

Per-server fields: `id`, `name`, `host` (public host used in VLESS links), `panel` (panel base URL, e.g. `http://127.0.0.1:28765/mori-panel`), `user`, `password` or `pass_file`, `inbound_id`, `ready`.

### API

| Method & path | What it does |
|---|---|
| `GET /api/status` | Servers + totals |
| `GET /api/users?server=ID` | Users of a server (with VLESS links) |
| `POST /api/users` | Create user `{server, email, gb, days}` |
| `POST /api/users/{email}/toggle` | Enable/disable |
| `POST /api/users/{email}/extend` | Extend expiry `{server, days}` |
| `POST /api/users/{email}/reset` | Reset traffic counters |
| `DELETE /api/users/{email}?server=ID` | Delete user |
| `GET /api/scan` | Clean-IP scan (cached 60s) |
| `GET /api/config` | Public-safe settings |
| `POST /api/login` | Admin login → token |
| `POST /api/servers` | Add a server to the config |

In demo mode no login is required. In real mode, mutating endpoints need the `X-Admin-Token` header or the `tp_token` cookie.

### Tests

```bash
python3 test_panel.py   # stdlib unittest, no network to real servers
```

### Honest limits

- **No volumetric DDoS protection.** This panel manages users; it does not shield your network. For that you still need upstream protection (Cloudflare, your host's mitigation).
- **`limitIp` enforcement needs a real VPS, not Altare.** The panel sets `limitIp: 1` on clients, but Xray has no native limit and 3x-ui needs fail2ban/firewall to enforce it — which does not work inside Altare's proot containers (no `CAP_NET_ADMIN`). The setting is ready and activates after migrating the panel to a real VPS.
- The clean-IP scanner measures TCP connect time only — a fast handshake suggests a clean route, it does not guarantee throughput.
- The panel stores the admin password only as a salted SHA-256 hash; panel passwords for 3x-ui live in `config.json` (or a `pass_file`) — keep that file private (`chmod 600`, never commit it).

### Layout

```
panel.py               # stdlib HTTP server + JSON API + 3x-ui client + demo mode
scanner.py             # clean-IP scanner (TCP timing, threaded, stdlib only)
static/
  index.html           # single-page app (Persian RTL first, EN toggle)
  app.js               # UI logic, i18n, QR rendering
  style.css            # dark navy glass, teal → violet gradient
  qrcodegen.js         # Nayuki QR Code generator (MIT, vendored)
config.example.json    # copy to config.json and edit
test_panel.py          # unit + stub-server + demo smoke tests
```

### Requirements

Python 3.10+, stdlib only.

### Serverless variant (no server needed)

There is also a **Cloudflare Workers + D1** version in its own repo,
[**Tunnelify Less**](https://github.com/morinohikarii/tunnelify-less) —
same panel concept, no server at all: VLESS/Trojan/Shadowsocks over
WS+TLS, D1 user storage, subscription links (base64/Clash/Sing-box),
quota sentinel for the Workers free tier, and the same Persian-first UI.
Deploy it with your own Cloudflare account (`npx wrangler deploy`); see
the Tunnelify Less README for the full guide. (A copy of the code also
lives in [`serverless/`](serverless/) of this repo.)

### نسخه‌ی سرورلس (بدون نیاز به سرور)

یه نسخه‌ی **Cloudflare Workers + D1** هم تو ریپوی جدا،
[**Tunnelify Less**](https://github.com/morinohikarii/tunnelify-less)
هست — همون مفهوم پنل، بدون هیچ سروری: VLESS/Trojan/Shadowsocks روی
WS+TLS، ذخیره‌ی کاربر تو D1، لینک ساب (base64/Clash/Sing-box)، نگهبان
سهمیه‌ی پلن رایگان ورکرها، و همون رابط فارسی. با حساب Cloudflare خودت
نصبش کن (`npx wrangler deploy`)؛ راهنمای کامل تو ریدمی Tunnelify Less
هست. (یه کپی از کدش هم تو پوشه‌ی [`serverless/`](serverless/) همین
ریپو هست.)

---

<a id="persian"></a>
## فارسی

**پنل تانلیفای** یه پنل وب رایگان و متن‌باز (MIT) برای مدیریت کاربرهای VLESS روی سرورهای 3x-ui هست، با اسکنر آی‌پی تمیز داخلی. اول فارسی و راست‌چین، با دکمه‌ی تغییر به انگلیسی. فقط پایتون خالص — بدون هیچ پکیج pip، بدون CDN و فونت خارجی (آفلاین کار می‌کنه).

> **این ربات فروشگاه نیست.** این پنل با ربات فروشگاهی `@tunnelifybot` موری فرق داره — همون خانواده‌ی برند، ولی محصولی جداست. ربات فروشگاه اشتراک VPN می‌فروشه؛ این پنل یه ابزار رایگانه که هر کسی می‌تونه روی سرور خودش اجراش کنه و سرورهای 3x-ui خودش رو مدیریت کنه. اینجا پرداخت، فروشگاه و نمایندگی نیست.

### قابلیت‌ها

- **داشبورد** — سرورها با تعداد کاربر و مصرف لحظه‌ای
- **کاربران** — ساخت، جستجو، فعال/غیرفعال، تمدید، ریست مصرف، حذف
- **لینک VLESS + QR** — برای هر کاربر، با دکمه‌ی کپی (QR با کتابخانه‌ی qrcodegen نایوکی، MIT، تو `static/qrcodegen.js`)
- **اسکنر آی‌پی تمیز** — اندازه‌گیری زمان اتصال TCP به آی‌پی‌های Cloudflare، ۱۰ تای سریع‌تر
- **چند سرور** — مدیریت چند پنل 3x-ui از یه جا
- **حالت دمو** — داده‌ی تقلبی، بدون هیچ دسترسی شبکه؛ با خیال راحت بگرد
- **ورود ادمین** — رمز با هش نمکی، نشست توکنی (فقط حالت واقعی)

### شروع سریع

```bash
git clone https://github.com/morinohikarii/tunnelify-panel.git
cd tunnelify-panel
python3 panel.py --demo        # حالت دمو: http://127.0.0.1:8080
```

حالت دمو با سرورها و کاربرهای تقلبی اجرا می‌شه — هیچی به شبکه نمی‌رسه. بگرد، کاربر بساز، اسکنر رو اجرا کن، روی یه کاربر بزن تا لینک VLESS و QR رو ببینی.

### وصل کردن به یه پنل واقعی 3x-ui

```bash
cp config.example.json config.json
# تو config.json ویرایش کن:
#   "demo_mode": false
#   "servers": [{ "id": "sg", "name": "Singapore",
#                  "host": "sg.example.com",
#                  "panel": "http://127.0.0.1:28765/mori-panel",
#                  "user": "mori",
#                  "pass_file": "/root/panel-password.txt",   # یا "password": "..."
#                  "inbound_id": 1 }]
python3 panel.py
```

اولین باری که تو حالت واقعی اجرا می‌شه، پنل یه رمز ادمین تصادفی می‌سازه، **فقط یه بار** نشونش می‌ده و فقط هش نمکی‌ش رو تو `config.json` ذخیره می‌کنه. با همون رمز از دکمه‌ی «ورود» بالای صفحه وارد شو.

پنل دقیقاً مثل خود رابط 3x-ui باهاش حرف می‌زنه: کوکی نشست + توکن CSRF، `GET /panel/api/inbounds/list`، `POST /panel/api/clients/add`، `GET /panel/api/clients/get/{email}`، `POST /panel/api/clients/update` (آبجکت کامل کاربر — بدنه‌ی ناقص بقیه‌ی فیلدها رو صفر می‌کنه)، `POST /panel/api/clients/del/{email}`.

### مرجع کانفیگ (`config.json`)

| کلید | پیش‌فرض | کارش |
|---|---|---|
| `demo_mode` | `true` | داده‌ی تقلبی، بدون شبکه. برای سرور واقعی `false` کن |
| `host` / `port` | `127.0.0.1` / `8080` | آدرس گوش دادن |
| `servers` | `[]` | سرورهای 3x-ui (بالا) |
| `admin_pass` | `{"salt":"","hash":""}` | خالی = اولین اجرای حالت واقعی یه رمز ادمین تصادفی می‌سازه |
| `servers[].pass_file` | — | مسیر فایل حاوی رمز پنل (بهتر از `password`) |
| `servers[].inbound_id` | `0` | `0` = خودکار، اولین اینباند VLESS |

فیلدهای هر سرور: `id`، `name`، `host` (هاست عمومی که تو لینک VLESS میاد)، `panel` (آدرس پایه‌ی پنل، مثل `http://127.0.0.1:28765/mori-panel`)، `user`، `password` یا `pass_file`، `inbound_id`، `ready`.

### API

| متد و مسیر | کارش |
|---|---|
| `GET /api/status` | سرورها + مجموع‌ها |
| `GET /api/users?server=ID` | کاربرهای یه سرور (با لینک VLESS) |
| `POST /api/users` | ساخت کاربر `{server, email, gb, days}` |
| `POST /api/users/{email}/toggle` | فعال/غیرفعال |
| `POST /api/users/{email}/extend` | تمدید انقضا `{server, days}` |
| `POST /api/users/{email}/reset` | ریست شمارنده‌های مصرف |
| `DELETE /api/users/{email}?server=ID` | حذف کاربر |
| `GET /api/scan` | اسکن آی‌پی تمیز (کش ۶۰ ثانیه) |
| `GET /api/config` | تنظیمات عمومی |
| `POST /api/login` | ورود ادمین ← توکن |
| `POST /api/servers` | افزودن سرور به کانفیگ |

تو حالت دمو ورود لازم نیست. تو حالت واقعی، endpointهای تغییردهنده به هدر `X-Admin-Token` یا کوکی `tp_token` نیاز دارن.

### تست‌ها

```bash
python3 test_panel.py   # تست واحد با stdlib، بدون اتصال به سرور واقعی
```

### محدودیت‌های صادقانه

- **محافظت DDoS حجمی نداره.** این پنل کاربرها رو مدیریت می‌کنه؛ شبکه‌ت رو محافظت نمی‌کنه. برای اون هنوز به محافظت بالادستی نیاز داری (Cloudflare، محافظت DDoS هاستت).
- **اعمال `limitIp` به VPS واقعی نیاز داره، نه Altare.** پنل `limitIp: 1` رو روی کاربرها می‌ذاره، ولی Xray به‌خودی‌خود limit نداره و 3x-ui برای اعمالش به fail2ban/فایروال نیاز داره — که تو کانتینرهای proot التار کار نمی‌کنه (`CAP_NET_ADMIN` نیست). تنظیم آماده‌ست و بعد از مهاجرت پنل به VPS واقعی فعال می‌شه.
- اسکنر آی‌پی تمیز فقط زمان اتصال TCP رو می‌سنجه — هندشیک سریع یعنی مسیر احتمالاً تمیزه، ولی سرعت واقعی رو تضمین نمی‌کنه.
- رمز ادمین فقط به‌صورت هش نمکی SHA-256 ذخیره می‌شه؛ رمز پنل‌های 3x-ui تو `config.json` (یا `pass_file`) هست — اون فایل رو خصوصی نگه دار (`chmod 600`، هیچ‌وقت کامیتش نکن).

### ساختار

```
panel.py               # سرور HTTP با stdlib + API جیسون + کلاینت 3x-ui + حالت دمو
scanner.py             # اسکنر آی‌پی تمیز (زمان‌سنجی TCP، چندنخی، فقط stdlib)
static/
  index.html           # تک‌صفحه (اول فارسی راست‌چین، دکمه‌ی EN)
  app.js               # منطق رابط، ترجمه، رندر QR
  style.css            # شیشه‌ای سرمه‌ای تیره، گرادیان فیروزه‌ای ← بنفش
  qrcodegen.js         # مولد QR نایوکی (MIT، وندورشده)
config.example.json    # کپی کن به config.json و ویرایش کن
test_panel.py          # تست واحد + سرور stub + تست دود دمو
```

### نیازمندی‌ها

پایتون 3.10 به بالا، فقط stdlib.
