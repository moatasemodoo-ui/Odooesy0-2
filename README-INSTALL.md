# Odoo.Esy — دليل التثبيت / Installation Guide

> **تنبيه نسخة Ready (2026-11-24):** إجراء التثبيت المعتمد لهذه النسخة هو
> الموجود في `README.md` (الجذر) وقائمة `docs/FIRST-DEPLOYMENT-CHECKLIST.md`:
> تحميل العربية (`--load-language=ar_001`) **قبل** تثبيت الوحدات، وتثبيت
> الوحدات الـ29 كلها. قائمة «أول إقلاع» القديمة (10 وحدات) في هذا الدليل
> تخص النسخة السابقة ولا تُستخدم هنا.
> **Ready note:** the authoritative install procedure for this tree is the
> root `README.md` + `docs/FIRST-DEPLOYMENT-CHECKLIST.md` (Arabic first,
> all 29 addons). The legacy 10-module first-boot list below is superseded.

> **ما هو Odoo.Esy؟** نظام إدارة أعمال موحّد عربي أولاً للشركات الصغيرة والمتوسطة.
> الأقسام مترابطة وليست برامج منفصلة: المبيعات والمحاسبة والمخزون والواتساب
> والموارد البشرية تشارك نفس البيانات ونفس العملاء (`res.partner` واحد، وشركة
> واحدة أو عدة شركات في قاعدة واحدة). واجهة عربية وإنجليزية كاملة RTL/LTR،
> يعمل سحابياً باشتراك أو على خادم العميل، ومتعدد الشركات، وقابل للتوسع
> بإضافة وحدات (modules) دون إعادة بناء النظام أو تعديل نواة Odoo.
>
> **What is Odoo.Esy?** One unified, Arabic-first business system for SMEs.
> Departments are interconnected, not separate programs: Sales, Accounting,
> Inventory, WhatsApp and HR share the same data and the same customers.
> Full Arabic/English with RTL/LTR, cloud subscription or on-premise,
> multi-company, and extensible by adding modules — no Odoo core changes.

---

## 1. نموذجا التشغيل — Deployment models

نفس الحزمة ونفس الملفات (`docker-compose.yml` + `odoo.conf` + `.env`) تعمل
في النموذجين. الفرق في من يملك الخادم والنطاق والنسخ الاحتياطي، وليس في البرنامج.

| | (أ) سحابي باشتراك — Cloud / subscription | (ب) محلي — On-premise |
|---|---|---|
| الخادم | خادم تديره FlousFlow / المزوّد | خادم العميل (فعلي أو افتراضي) |
| النشر | حاوية مستقلة لكل عميل: نسخة من هذا المستودع + `COMPOSE_PROJECT_NAME=<client-slug>` + `.env` خاص + مجلدات volumes خاصة | نفس الملفات على خادم العميل |
| قاعدة البيانات | قاعدة مستقلة لكل عميل (لا مشاركة إطلاقاً) | قاعدة مستقلة على خادم العميل |
| النطاق وTLS | نطاق لكل عميل + شهادة TLS عبر reverse proxy (انظر §6) | نطاق/عنوان داخلي للعميل + TLS إن وُجد |
| النسخ الاحتياطي | مسؤولية المزوّد (انظر §7)، مع نسخة قابلة للتسليم للعميل | مسؤولية العميل بمساعدة الدليل (§7) |
| التحديث | دفعات حسب `docs/UPDATE-PROCEDURE.md` | نفس الإجراء، ينفذه العميل أو فريق الدعم |
| الواتساب | خدمة `connector` داخل نفس الحزمة | نفس الخدمة على خادم العميل |

**قاعدة حديدية:** عميل = مشروع Compose مستقل + قاعدة مستقلة + أسرار مستقلة.
لا تُشغَّل قاعدتا عميلين في نفس المشروع، ولا يُعاد استخدام `.env` بين عميلين.

## 2. المتطلبات — Requirements

- خادم Linux (Ubuntu 22.04/24.04 أو ما يعادلها)، 4GB RAM كحد أدنى (8GB موصى به).
- Docker Engine + Docker Compose v2.
- اسم نطاق (سحابي) أو عنوان IP/اسم مضيف (محلي) + شهادة TLS عبر reverse proxy.
- منفذ محلي واحد حر: Odoo (افتراضي 8069)، مربوط على `127.0.0.1` فقط —
  لا يُكشف مباشرة للإنترنت أبداً. (الموصّل لا ينشر أي منفذ: لا خادم HTTP
  فيه إطلاقاً، فلا منفذ 3100 ولا مسار `/health` — انظر ملاحظة الموصل في §3.)

## 3. التثبيت من نسخة نظيفة — Fresh install

```bash
# 1. انسخ الحزمة (سحابي: نسخة لكل عميل؛ محلي: على خادم العميل)
git clone <ODOO_ESY_REPO_URL> odoo-esy-<client-slug>
cd odoo-esy-<client-slug>

# 2. أنشئ ملف الأسرار (لا يُرسَل إلى Git أبداً)
cp .env.example .env
# حرّر .env واملأ كل قيمة CHANGE_ME — أنشئ كل سر بـ: openssl rand -hex 32
#    POSTGRES_PASSWORD ، ODOO_ADMIN_PASSWD ، FLOUSFLOW_WHATSAPP_CONNECTOR_SECRET
#    ODOO_DB_NAME ليس سراً: اسم قاعدة العميل (افتراضي odoo-esy) — غيّره لكل عميل،
#    واستخدم قيمته في كل أمر -d لاحق. إن كان لديك .env قديم يحوي POSTGRES_DB
#    فاستبدله بـ ODOO_DB_NAME (المصدر الوحيد لاسم القاعدة الآن).
# سحابي: أضف COMPOSE_PROJECT_NAME=odoo-esy-<client-slug> (أو استخدم -p)

# 3. شغّل قاعدة البيانات أولاً وانتظر جاهزيتها
docker compose up -d db
docker compose exec db pg_isready -U "${POSTGRES_USER:-odoo}"

# 4. أنشئ قاعدة العميل وثبّت الوحدات الأساسية (أول مرة فقط)
#    odoo-esy هنا هي قيمة ODOO_DB_NAME في .env — إن غيّرتها استبدلها هنا
#    وفي كل أمر -d لاحق. القائمة الكاملة للوحدات (10) موثقة أسفل هذا المربع.
docker compose run --rm web odoo -c /etc/odoo/odoo.conf \
  -d odoo-esy -i odoo_esy_brand,odoo_auto_direction,flousflow_accounting,flousflow_whatsapp,flousflow_whatsapp_meta,flousflow_zatca,mohammed_hr,esy_sale_contract,warehouse_physical_count,sale_return_manager --stop-after-init

> **⚠️ إن كنت تستخدم Git Bash على ويندوز:** Git Bash يحوّل المسارات الشبيهة بـ
> `/etc/odoo/odoo.conf` في الأوامر التي تكتبها إلى `C:/Program Files/Git/etc/odoo/odoo.conf`
> فيفشل Odoo برسالة «the config file ... doesn't exist». الحل: ابدأ كل أمر يحوي
> `/etc/odoo/odoo.conf` بالبادئة `MSYS_NO_PATHCONV=1`، مثلاً:
> `MSYS_NO_PATHCONV=1 docker compose run --rm web odoo -c /etc/odoo/odoo.conf -d odoo-esy ...`
> (أمر `docker compose up -d` لا يحتاجها — فمسار الإعدادات فيه من ملف compose نفسه لا
> من سطر أوامرك.) هذا موثّق لأنه اكتُشف في أول إقلاع حي 2026-11-24.

# 5. شغّل كل الخدمات
docker compose up -d
docker compose ps            # يجب أن تكون web وdb بحالة healthy، وconnector بحالة running
curl -s http://127.0.0.1:8069/web/version
```

> **في كل أوامر `-d <db-name>` في هذا الدليل** (هنا وفي §5 و§7 و§8)،
> `<db-name>` هي قيمة `ODOO_DB_NAME` في `.env` (افتراضياً `odoo-esy`) —
> قاعدة واحدة مستقلة لكل عميل.

### الوحدات المثبَّتة في أول إقلاع — قائمة موحدة

مستخرجة من `__manifest__.py` لكل وحدة وتبعياتها (محقَّقة 2026-11-24 في
الالتزام `a134262`). الترتيب منطقي للقراءة وليس إلزامياً: **Odoo يرتّب
التبعيات تلقائياً** عند التثبيت بـ `-i`، فتثبيت القائمة دفعة واحدة يكفي.
عمود «الاختبارات» هو عدد دوال `def test_*` في ملفات `tests/` لكل وحدة
(الإجمالي 352 — انظر §9).

| # | الوحدة | الوظيفة في أول إقلاع | أهم التبعيات (تُثبَّت تلقائياً) | اختبارات |
|---|---|---|---|---|
| 1 | `odoo_esy_brand` | هوية Odoo.Esy: الشعار وعنوان التبويب وصفحة الدخول | `web`، `minimalism_theme` | 0 |
| 2 | `odoo_auto_direction` | الاتجاه التلقائي RTL/LTR (معيار قبول أساسي للعربية/الإنجليزية) | `web` | 0 |
| 3 | `flousflow_accounting` | المالية والمحاسبة (يشمل تكامل POS الأصلية) | `account`، `sale_stock`، `purchase_stock`، `stock_account`، `point_of_sale`، `project`، `mrp_account`، `analytic`، `hr_expense` | 150 |
| 4 | `flousflow_whatsapp` | صندوق واتساب الجماعي: توزيع، SLA، قفل، ربط CRM/مبيعات/كشوف | `crm`، `hr`، `sale`، `account`، `point_of_sale`، `mail`، `bus`، `contacts` | 150 |
| 5 | `flousflow_whatsapp_meta` | قوالب Meta Cloud API + زر Embedded Signup | `flousflow_whatsapp` | 14 |
| 6 | `flousflow_zatca` | الفوترة الإلكترونية ZATCA (نقل DNS) | `l10n_sa_edi` ⚠️ انظر التحذير أدناه | 0 |
| 7 | `mohammed_hr` | الموارد البشرية: موظفون، حضور، إجازات، رواتب، تقييمات | `hr`، `hr_attendance`، `hr_holidays`، `account` | 12 |
| 8 | `esy_sale_contract` | عقود المبيعات العامة | `sale`، `account`، `mail` | 5 |
| 9 | `warehouse_physical_count` | الجرد الفعلي للمخزون (الوحدة المرجعية بعد التوحيد) | `stock` | 0 |
| 10 | `sale_return_manager` | إدارة مرتجعات المبيعات ومرتجع POS (تتبع) | `sale_stock`، `account`، `point_of_sale` | 7 |

وتُسحب معها تلقائياً: `minimalism_theme` (عبر `odoo_esy_brand` — القاعدة
التقنية للسمة، 5 اختبارات) والوحدات الأصلية `base` و`web` و`mail` و`bus`
و`contacts` و`crm` و`hr` و`sale` و`purchase` و`stock` و`account` و`project`
وغيرها — فلا حاجة لذكرها في `-i`.

> **⚠️ تحذير ZATCA قبل أول إقلاع:** `flousflow_zatca` تعتمد على
> `l10n_sa_edi`، وهي ليست في `custom-addons`، ووجودها في الصورة الرسمية
> `odoo:19.0` **غير محقَّق في بيئة الإعداد** (لا Docker ولا Odoo هنا).
> إن فشل التثبيت على هذه التبعية وحدها: ثبّت باقي القائمة بدونه، وسجّل
> الفشل، وحلّ التبعية قبل إصدار أي فاتورة إلكترونية فعلية — لا تصدر
> فواتير ZATCA قبل تأكيد عملها.

### ما لا يُثبَّت في أول إقلاع (وأسبابه)

| الوحدة | السبب |
|---|---|
| `mohammed_whatsapp_community`، `mohammed_whatsapp_enterprise`، `odoo_whatsapp_integration`، `whatsapp_connector` | وحدات واتساب قديمة/مكررة حلّت محلها `flousflow_whatsapp` (ADR-01)؛ تثبيتها معها يكرر الوظيفة وقد يتعارض |
| `stock_inventory_count_pro` | أُرشفت كاملة؛ نُقلت وظائفها الفريدة إلى `warehouse_physical_count` |
| `warehouse_physical_count_backup` | نسخة احتياطية بلا `__manifest__.py` — ليست وحدة |
| `construction_real_estate`، `travel_tourism`، `international_procurement` | حزم قطاعية لاحقة حسب المرحلة 3، لا من نطاق MVP |
| `telegram_bot_m2o`، `odoo_gpt_chat` | تيليغرام والذكاء الاصطناعي لاحقاً حسب المرحلة 3 |
| `flousflow_receipt_books` | دفاتر إيصالات المندوبين — اختيارية، تُثبَّت عند الحاجة (تعتمد على `flousflow_accounting`) |
| `sale_stock_by_warehouse` | امتداد اختياري للمبيعات حسب المستودع |
| `mohammed_home_launcher`، `web_dark_mode`، `purple_checkbox_theme` | واجهة/تجميل اختيارية تُثبَّت عند الحاجة (`web_dark_mode` له 9 اختبارات) |
| `odoo-minimalism-theme-main` | نسخة مكررة من `minimalism_theme` — لا تُثبَّت |

> **ملاحظة عن الموصل (WhatsApp connector) — محقَّقة 2026-11-24 من مستودع
> `FlousFlow/flousflow_whatsapp_connector` (الفرع `main`):**
>
> 1. **الصورة الافتراضية غير موجودة:** لا يوجد في مستودع الموصّل أي إجراء نشر
>    إلى GHCR ولا أي إشارة إلى `ghcr.io` ولا أي وسم إصدار — فلا تعتمد على سحب
>    صورة جاهزة.
> 2. **الطريقة الوحيدة الموثقة هي البناء من المصدر:** استنسخ مستودع الموصّل
>    إلى `./connector` قبل أول `up` (كتلة `build:` في `docker-compose.yml`
>    مفعّلة افتراضياً)، ثم `docker compose up -d --build`.
> 3. **لا يوجد مسار `/health` ولا خادم HTTP في الموصّل إطلاقاً:** الموصّل عميل
>    صادر فقط إلى Odoo (يستدعي `/flousflow/whatsapp/v1/...`) ولا يستمع على أي
>    منفذ. لذلك لا فحص صحة HTTP له، والحالة المتوقعة بعد الإقلاع السليم هي
>    `running` فقط — وليس `healthy`.
> 4. **كيف تتحقق أن الموصّل يعمل (بدل `/health`):** `docker compose ps`
>    (الحالة `running` وعدم إعادة التشغيل المتكررة)، ثم
>    `docker compose logs connector` (رسالة بدء تشغيل وقراءة جلسات دون خطأ
>    «No WhatsApp sessions configured» أو «Connector secret missing»)، ثم
>    داخل Odoo: حالة الرقم تتحول إلى **Connected** بعد مسح QR.
>    بدون موصّل يعمل، تتوقف رسائل واتساب الواردة والصادرة (تبقى في قائمة
>    الانتظار) — باقي النظام يعمل.

## 4. الإعداد الأولي داخل Odoo — First setup

1. افتح `http://<host>:8069` وسجّل الدخول بحساب المسؤول (admin).
2. **اللغة والاتجاه:** فعّل العربية والإنجليزية من الإعدادات > الترجمات، واجعل
   العربية اللغة الافتراضية للمستخدمين العرب. **معيار قبول:** كل شاشة أساسية
   (مبيعات، محاسبة، مخزون، واتساب، جهات اتصال) يجب أن تعرض سليمة بالعربية
   RTL وبالإنجليزية LTR — أي نص مقطوع أو اتجاه معكوس = خلل مرفوض قبل التسليم.
3. **الشركات والفروع (Multi-Company):**
   - أنشئ الشركة الرئيسية من الإعدادات > الشركات، ثم أضف كل فرع كشركة تابعة
     (Child Company) تحتها — الفروع شركات تابعة، لا قواعد بيانات منفصلة.
   - فعّل "Multi-Company" لكل مستخدم وحدّد الشركات المسموح له بها
     (`Allowed Companies`) وشركته الافتراضية.
   - **العزل مضمون تقنياً** بقواعد سجلات عامة `[('company_id', 'in', company_ids)]`
     على كل نماذج واتساب (`flousflow.whatsapp.*` في
     `odoo-dev/custom-addons/flousflow_whatsapp/security/security.xml`)،
     إضافة إلى قواعد خاصة بكل دور — راجع تقرير المرحلة 8.
   - تحقق: سجّل دخولك كمستخدم فرع (أ) وتأكد أنك لا ترى محادثات أو فواتير فرع (ب).
4. **واتساب:** من إعدادات FlousFlow WhatsApp: أدخل **السر المشترك نفسه**
   الموجود في `.env` (`FLOUSFLOW_WHATSAPP_CONNECTOR_SECRET`) فقط — **لا يوجد
   حقل رابط موصّل في الإعدادات** (حُذف لأنه كان إعداداً ميتاً لا يقرأه أي كود:
   الموصّل هو من يتصل بـ Odoo عبر `ODOO_BASE_URL`، وليس العكس). ثم اربط
   رقماً وفعّل الاستقبال.
5. **الضرائب والفوترة (ZATCA):** أكّد إعدادات الفوترة الإلكترونية قبل إصدار
   أول فاتورة فعلية (الوحدة `flousflow_zatca`).

## 5. إضافة تطبيق/وظيفة جديدة دون إعادة بناء — Extensibility

النظام معياري: أي وظيفة جديدة = وحدة Odoo جديدة في `odoo-dev/custom-addons/`
تورث النماذج والواجهات القائمة — **لا تعديل على نواة Odoo** دون مبرر موثّق.

```bash
# 1. ضع الوحدة الجديدة في odoo-dev/custom-addons/<new_module>/
#    (مع __manifest__.py يصرّح بـ depends على الوحدات التي يبني عليها)
# 2. لا حاجة لإعادة بناء الصورة: المجلد مربوط مباشرة (bind mount :ro)
# 3. حدّث قائمة التطبيقات وثبّت الوحدة:
docker compose exec web odoo -c /etc/odoo/odoo.conf -d <db-name> -u base --stop-after-init
# ثم من الواجهة: التطبيقات > تحديث قائمة التطبيقات > ثبّت الوحدة الجديدة.
# لتحديث وحدة قائمة بعد تعديل كودها:
docker compose exec web odoo -c /etc/odoo/odoo.conf -d <db-name> -u <module_name> --stop-after-init
docker compose restart web
```

## 6. الوصول الآمن — Reverse proxy (TLS)

لا تعرض المنفذ 8069 مباشرة. مثال Nginx (على نفس الخادم أو خادم أمامي):

```nginx
server {
    listen 443 ssl; server_name esy-client.example.com;
    ssl_certificate /etc/letsencrypt/live/esy-client.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/esy-client.example.com/privkey.pem;
    location / {
        proxy_pass http://127.0.0.1:8069;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    location /websocket { proxy_pass http://127.0.0.1:8069; proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; }
}
```

`proxy_mode = True` في `odoo.conf` يجعل Odoo يحترم هذه الترويسات.
صفحة `/web/database/manager` مقيّدة بهذا المستوى (أو تُغلق بـ `list_db = False`
بعد التثبيت إن لم تعد مطلوبة).

## 7. النسخ الاحتياطي والاستعادة — Backup & restore (per client)

```bash
# نسخة احتياطية كاملة (قاعدة + ملفات): نفّذها قبل أي تحديث (انظر docs/UPDATE-PROCEDURE.md)
docker compose exec -T db pg_dump -U "${POSTGRES_USER:-odoo}" -d <db-name> -Fc > backup-<db-name>-$(date +%F).dump
docker compose exec -T web tar czf - /var/lib/odoo > filestore-<db-name>-$(date +%F).tgz
# احتفظ بالنسختين خارج الخادم (سحابي: تخزين الكائنات؛ محلي: قرص خارجي).

# استعادة:
docker compose stop web
docker compose exec -T db dropdb -U "${POSTGRES_USER:-odoo}" --if-exists <db-name>
docker compose exec -T db createdb -U "${POSTGRES_USER:-odoo}" -O "${POSTGRES_USER:-odoo}" <db-name>
docker compose exec -T db pg_restore -U "${POSTGRES_USER:-odoo}" -d <db-name> < backup-<db-name>-<date>.dump
docker compose start web
```

## 8. التحديث والتراجع — Update & rollback

الإجراء الكامل في `docs/UPDATE-PROCEDURE.md` (نسخة احتياطية → عميل تجريبي
أولاً → دفعات → تراجع موثّق). المختصر:

```bash
docker compose pull && docker compose up -d            # تحديث الصور
docker compose exec web odoo -c /etc/odoo/odoo.conf -d <db-name> -u flousflow_whatsapp --stop-after-init
docker compose restart web
# تراجع: أعد نشر الوسم/الالتزام السابق + استعد نسخة ما قبل التحديث (§7).
```

## 9. ما لم يُتحقق بعد — Not yet verified

- هذه الملفات **لم تُشغَّل فعلياً**: لا Docker ولا Odoo في بيئة الإعداد،
  فلم يُختبر الإقلاع ولا التثبيت ولا التحديث. أول نشر تجريبي يجب أن ينفّذ
  كل خطوة أعلاه ويسجّل نتيجتها قبل أي عميل حقيقي.
- صورة الموصّل غير موجودة إطلاقاً (محقَّقة في §3: لا GHCR ولا أي وسم
  إصدار) — البناء من المصدر فقط.
- اختبارات Odoo الـ **352** (محقَّقة 2026-11-24 في `a134262`) لم تُشغَّل
  بعد — التشغيل أولوية أولى قبل أول عميل (انظر
  `docs/FIRST-DEPLOYMENT-CHECKLIST.md` الخطوة 6).
- قواعد السجلات الجديدة في المرحلة 8 (مشرف الرسائل / وكيل التحويل) لم تُختبر
  داخل Odoo بعد — الاختبار اليدوي مطلوب (تقرير المرحلة 8).
- أي أسرار ظاهرة في المستودع العام يجب تدويرها قبل أي نشر (إجراء منفصل،
  ولم يُنفَّذ هنا).
