# OdooESY | أودو إيزي — النسخة الجاهزة (Ready)

**OdooESY** نظام إدارة أعمال متكامل مبني على **Odoo Community 19**، عربي أولاً
(واجهة عربية كاملة مع RTL + الإنجليزية)، موجّه للشركات الصغيرة والمتوسطة في
اليمن والسعودية: محاسبة كاملة مع تقارير مالية، فوترة إلكترونية (ZATCA)،
واتساب للأعمال، مبيعات ومخزون وموارد بشرية، وحلول قطاعية (إنشاءات وعقارات،
سياحة، مشتريات دولية، ورش نجارة). الاسم ESY من «Enhanced System Yemen» ويُنطق «Odoo Easy».

> هذه هي النسخة الحالية الكاملة من النظام: **39 وحدة** في الشجرة
> (منها طبقة SaaS والموقع التسويقي)، تثبيت نظيف مختبَر، واجهة عربية
> كاملة. لا تُعدَّل نواة Odoo أبداً — كل التخصيص بوحدات إضافية
> ووراثة (`_inherit`) فقط.
>
<!-- screenshots: ضع لقطات الشاشة هنا — لوحة المعلومات التنفيذية، المحاسبة بالعربية، واتساب -->

## الوحدات (39 وحدة في الشجرة — 26 في التثبيت الافتراضي) — Feature list

**المحاسبة والمالية**
- `flousflow_accounting` — المحاسبة الكاملة + محرك تقارير: الميزانية
  العمومية، قائمة الدخل، ميزان المراجعة، دفتر الأستاذ العام، دفتر أستاذ
  الشريك، كشف حساب الشريك، الأرصدة المتقادمة، البنود المفتوحة، التدفقات
  النقدية، تدقيق اليوميات ودفتر النقدية والبنك، تقارير الضريبة وإقرارات
  القيمة المضافة، استيراد كشوف البنك والمطابقة البنكية، الأصول الثابتة
  والإهلاك، الموازنات والفعلي مقابل المخطط، متابعة التحصيل وكشوف الحساب.
- `flousflow_receipt_books` — دفاتر سندات القبض والصرف.
- `flousflow_zatca` — الفوترة الإلكترونية السعودية (ZATCA / فاتورة).

**واتساب للأعمال**
- `flousflow_whatsapp` — المحادثات والقوالب والفرق وحملات واتساب (للمشتركين
  الموافقين فقط) وساعات العمل والتوجيه.
- `flousflow_whatsapp_meta` — ربط Meta WhatsApp Cloud API الرسمي.
- موصّل واتساب (Baileys) مصدره في `odoo-dev/whatsapp-connector/` مع
  زر «إنشاء رمز QR» ودعم متعدد المستأجرين.

**المبيعات والمخزون**
- `esy_sale_contract` — عقود البيع وأوامر البيع منها.
- `sale_return_manager` — مرتجعات المبيعات (سليم/تالف/استبدال) وإشعارات دائنة.
- `sale_stock_by_warehouse` — مخزون المنتج حسب المستودع.
- `warehouse_physical_count` — الجرد الفعلي للمستودعات.

**الموارد البشرية** — `mohammed_hr`: الحضور والإجازات والقروض وكشوف الرواتب.

**حلول قطاعية**
- `construction_real_estate` — الإنشاءات والعقارات (مشاريع، وحدات، عقود،
  خطابات ضمان).
- `travel_tourism` — السياحة والسفر (حجوزات وبرامج).
- `international_procurement` — المشتريات الدولية والشحن والجمارك.
- `carpentry_workshop` — المنجرة: طلبات الورشة وحجوزاتها، خطة إنتاج
  مرحلية تراعي العطل والإجازات، خامات ومخزون، أجور العمال، ودفعات
  العملاء مع طباعة عرض السعر والعقد (وحدة قطاعية — تُضاف للعميل فوق
  أي باقة SaaS).

**منصة Ready (جديدة في هذه النسخة)**
- `esy_dashboard` — لوحة معلومات تنفيذية (مؤشرات مبيعات ومحاسبة ومخزون
  وموارد بشرية وواتساب ومكتب مساعدة).
- `esy_approvals` — محرك موافقات متعدد الخطوات (مدفوعات، مشتريات، خصومات).
- `esy_admin_tools` — سجل تدقيق (Audit Log) ونسخ احتياطي آلي مجدول.
- `esy_helpdesk` — مكتب مساعدة بتذاكر واتفاقيات مستوى خدمة (SLA) ورضا
  العملاء (CSAT) عبر واتساب.

**الواجهة والتجربة**
- `odoo_esy_brand` — هوية OdooESY. `minimalism_theme` — سمة بسيطة بوضع
  نهاري/ليلي (نظام الثيم الوحيد).
  `mohammed_home_launcher` —
  مشغّل التطبيقات. `odoo_auto_direction` — اتجاه RTL/LTR تلقائي حسب اللغة.
  `purple_checkbox_theme` — خانات اختيار بنفسجية.

**تكاملات وقطاعية إضافية** — `telegram_bot_m2o` (بوت تيليجرام)،
`esy_ai_assistant` (مساعد ذكي)، `esy_bill_ocr` (قارئ فواتير)،
`esy_signature` (توقيع)، `esy_clinic` (عيادة)، `esy_reports_hub`
(مركز تقارير)، `esy_documents` (مستندات)، `supermarket_management`
(سوبرماركت)، `poultry_farm` (دواجن)، `esy_payroll` (رواتب)،
`flousflow_pos_camera_scanner` (ماسح كاميرا)، وطبقة SaaS
(`esy_saas_manager`، `esy_saas_billing`، `esy_saas_agent`) والموقع
التسويقي (`odoo_esy_website`).

## التثبيت — Installation

### Docker Compose (الأسرع)

```bash
cp .env.example .env        # املأ كل قيمة CHANGE_ME — الأسرار بـ: openssl rand -hex 32
docker compose up -d db     # قاعدة البيانات أولاً، انتظر جاهزيتها

# ١) حمّل العربية قبل تثبيت أي وحدة (إلزامي لظهور الترجمات كاملة)
docker compose run --rm web odoo -c /etc/odoo/odoo.conf \
  -d odoo-esy -i base --load-language=ar_001 --stop-after-init

# ١.٥) فعّل الإنجليزية أيضاً (إلزامي — خطوة `--load-language` تترك en_US
# غير مفعّلة، وبدون تفعيلها يتجاهل أودو تفضيل الإنجليزية عند أي مستخدم
# ويرجع للغة الشركة العربية، فتصبح الواجهة الإنجليزية غير قابلة للوصول)
printf "env['res.lang']._activate_lang('en_US')\nenv.cr.commit()\n" | \
  docker compose run --rm -T web odoo shell -c /etc/odoo/odoo.conf \
  -d odoo-esy --no-http

# ٢) ثبّت الوحدات الافتراضية الـ26 (odoo-esy = قيمة ODOO_DB_NAME في .env)
docker compose run --rm web odoo -c /etc/odoo/odoo.conf -d odoo-esy \
  -i carpentry_workshop,construction_real_estate,esy_admin_tools,esy_approvals,esy_dashboard,esy_documents,esy_helpdesk,esy_reports_hub,esy_sale_contract,flousflow_accounting,flousflow_receipt_books,flousflow_whatsapp,flousflow_whatsapp_meta,flousflow_zatca,international_procurement,minimalism_theme,mohammed_home_launcher,mohammed_hr,odoo_auto_direction,odoo_esy_brand,purple_checkbox_theme,sale_return_manager,sale_stock_by_warehouse,telegram_bot_m2o,travel_tourism,warehouse_physical_count \
  --stop-after-init

docker compose up -d        # تشغيل كل الخدمات
```

لماذا العربية أولاً؟ أودو يحمّل ترجمات الوحدة فقط للغات المفعّلة وقت
تثبيتها؛ تحميل `ar_001` قبل الوحدات يضمن ظهور كل القوائم بالعربية من أول
تشغيل. على قاعدة قائمة: الإعدادات ← الترجمات ← تحميل ترجمة (ar_001، مع
الكتابة فوق الموجود).

ثم أكمل قائمة أول نشر: `docs/FIRST-DEPLOYMENT-CHECKLIST.md` (تغيير كلمة
مرور المدير، ضبط `report.url` خلف الوكيل العكسي، النسخ الاحتياطي).

### التثبيت اليدوي (Manual)

PostgreSQL 16 + كود Odoo 19.0 الرسمي + Python 3.12:
ضع `odoo-dev/custom-addons` في `addons_path`، أنشئ قاعدة البيانات، ثم
نفّذ الخطوتين نفسهما أعلاه بـ `odoo-bin` (`-i base --load-language=ar_001`
أولاً، ثم تثبيت الوحدات).

## الإعدادات — Configuration (`.env`)

كل الأسرار من `.env` فقط (لا تُكتب في أي ملف آخر ولا تُرفع إلى Git):
`POSTGRES_USER`، `POSTGRES_PASSWORD`، `ODOO_DB_NAME` (اسم قاعدة العميل —
مصدر وحيد)، `ODOO_HTTP_PORT`، `ODOO_ADMIN_PASSWD` (كلمة مرور مدير قواعد
البيانات)، `FLOUSFLOW_WHATSAPP_CONNECTOR_SECRET` (سر HMAC المشترك مع موصّل
واتساب — يجب أن يطابق الطرفين)، `CONNECTOR_IMAGE`، `WHATSAPP_SESSIONS`.
التفاصيل والتعليقات داخل `.env.example` نفسه.

**بوابة واتساب:** خدمة `connector` في `docker-compose.yml` تُبنى من مستودع
الموصّل المنفصل (انظر التعليقات في ملف Compose و`README-INSTALL.md`)؛
ولربط Meta الرسمي استخدم `flousflow_whatsapp_meta`.

## التحديث — Update procedure

انظر `docs/UPDATE-PROCEDURE.md`: نسخة احتياطية أولاً، ثم
`docker compose pull`/`build`، ثم ترقية الوحدات المتغيرة
(`-u <module> --stop-after-init`)، ثم اختبار سريع قبل الإطلاق.

## الأمان — Security notes

- **دوّر الأسرار قبل أي نشر**: إن سبق نشر أي سر (مفتاح بوابة، كلمة مرور
  قاعدة، نسخة قاعدة بيانات) في أي مكان، فهو مُخترَق — اتبع
  `SECURITY_ROTATION.md` خطوة بخطوة.
- غيّر كلمة مرور مستخدم `admin` بعد أول دخول، ولا تعرض منفذ قاعدة
  البيانات ولا صفحة مدير قواعد البيانات للإنترنت.
- النسخ الاحتياطي الآلي: فعّل `esy_admin_tools` (نسخ يومي + احتفاظ قابل
  للضبط) واختبر الاستعادة مرة واحدة على الأقل.

## السحابة — SaaS (مبني ومُختبَر 2026-11-26)

نموذجان من نفس الشجرة: **تثبيت مستقل لكل عميل** (قاعدة و`.env` خاصان
به)، و**SaaS كامل**: خادم واحد وقاعدة منفصلة لكل عميل تُوجَّه بالنطاق
الفرعي (`dbfilter`، `list_db = False`)، مع:

- `esy_saas_manager` — لوحة تحكم المزوّد (قاعدة `control`): الباقات
  الثلاث، التجارب (14 يومًا بالشاملة)، الانتهاء وسلّم السماح،
  الإيقاف/التجديد وترقية الباقات عن بُعد.
- `esy_saas_agent` — وكيل داخل قاعدة كل عميل يفرض الباقة والانتهاء
  وحد المستخدمين (تنبيهات 7/3/1 أيام ← سماح اطّلاع فقط ← منع الدخول،
  وحساب المزوّد يدخل دائمًا).
- `tools/saas/provision_tenant.py` — توفير عميل جديد بأمر واحد.
- التشغيل والأمان: `docs/SAAS-OPERATIONS.md` +
  `deploy/saas/SECURITY-CHECKLIST.md`. الدومين والخادم قرارا المالك
  ولم يُشتريا بعد — الطبقة مُثبتة محليًا بعميلين حيّين.

## الترخيص — License

مبني على **Odoo Community** (LGPLv3). «Odoo» علامة تجارية لشركة Odoo SA؛
استخدام الاسم هنا وصفي فقط («مبني على Odoo Community»). وحدات OdooESY
الإضافية ملك لأصحابها وفق تراخيصها المذكورة في بيانات كل وحدة.

---

# OdooESY | Ready (English)

**OdooESY** is an Arabic-first business suite built on **Odoo Community 19**
(full Arabic RTL UI + English) for SMEs in Yemen and Saudi Arabia: complete
accounting with a financial-reporting engine, ZATCA e-invoicing, WhatsApp
Business, sales/inventory/HR, and sector solutions (construction & real
estate, travel, international procurement, carpentry workshops). ESY = "Enhanced System Yemen",
pronounced "Odoo Easy".

This **Ready** tree is the fully rebuilt, fully verified edition: clean
install of the full default set, **100% Arabic translations (4,693
strings)**, and a new financial-reports pack. Odoo core is never
modified — customisation is by addon modules and `_inherit` only.
