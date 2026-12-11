# قائمة أول نشر — First Deployment Checklist (نسخة Ready)

قائمة تحقق عملية لنشر OdooESY Ready عند عميل جديد. النموذج: تثبيت مستقل
لكل عميل (قاعدة بيانات وملف `.env` خاصان به). ضع علامة ✓ عند إتمام كل بند
ولا تنتقل لما بعده قبل التحقق منه.

## ١. قبل التثبيت — الأسرار والبيئة

- [ ] نسخة خاصة بالعميل من هذا المستودع (مجلد مستقل أو
  `COMPOSE_PROJECT_NAME=odoo-esy-<client>`).
- [ ] `cp .env.example .env` وملء كل قيمة `CHANGE_ME` بقيم حقيقية مولّدة بـ
  `openssl rand -hex 32` — خصوصاً `POSTGRES_PASSWORD` و`ODOO_ADMIN_PASSWD`
  و`FLOUSFLOW_WHATSAPP_CONNECTOR_SECRET`.
- [ ] `ODOO_DB_NAME` = اسم قاعدة العميل (يُستخدم كما هو في كل أمر `-d`).
- [ ] **تدوير الأسرار**: إن كان أي سر قديم (مفتاح بوابة واتساب، كلمة مرور
  قاعدة، نسخة قاعدة منشورة) قد تسرب في أي وقت، نفّذ `SECURITY_ROTATION.md`
  كاملاً قبل النشر — الأسرار القديمة تعتبر مخترقة حتى لو بُدّلت في الشجرة.
- [ ] `.env` غير موجود في Git (`git status` نظيف منه) ولا يُرسل بالبريد أو
  المحادثات.

## ٢. التثبيت — العربية أولاً، ثم الوحدات الـ29

- [ ] `docker compose up -d db` وانتظار جاهزية PostgreSQL (healthcheck).
- [ ] **تحميل العربية قبل أي وحدة** (إلزامي — أودو يحمّل ترجمات كل وحدة
  للغات المفعّلة وقت تثبيتها فقط؛ تخطي هذه الخطوة يجعل قوائم بلا ترجمة
  تظهر بالإنجليزية):
  `docker compose run --rm web odoo -c /etc/odoo/odoo.conf -d <ODOO_DB_NAME> -i base --load-language=ar_001 --stop-after-init`
- [ ] **تفعيل الإنجليزية أيضاً** (إلزامي — خطوة تحميل العربية تترك
  `en_US` غير مفعّلة، وبدونها يتجاهل أودو تفضيل الإنجليزية عند المستخدم
  ويرجع للغة الشركة، فلا يمكن الوصول للواجهة الإنجليزية أبداً):
  `printf "env['res.lang']._activate_lang('en_US')\nenv.cr.commit()\n" | docker compose run --rm -T web odoo shell -c /etc/odoo/odoo.conf -d <ODOO_DB_NAME> --no-http`
  ثم التحقق: الإعدادات ← اللغات — يجب أن تظهر العربية والإنجليزية مفعّلتين.
- [ ] تثبيت الوحدات الـ29 بالأمر الكامل في `README.md` (قسم التثبيت) مع
  `--stop-after-init`، ومراجعة السجل: **صفر** `ERROR`/`CRITICAL`.
- [ ] `docker compose up -d` وفتح الواجهة: كل التطبيقات ظاهرة وأيقوناتها
  سليمة، ولا شريط أخطاء في الأعلى.

## ٣. أول دخول — الإعدادات الأساسية

- [ ] الدخول بـ `admin` و**تغيير كلمة مرور المدير فوراً** (كلمة قوية
  محفوظة في مدير كلمات مرور العميل).
- [ ] ضبط بيانات الشركة (الاسم، الشعار، العنوان، الرقم الضريبي) والعملة
  الافتراضية وخطة الحسابات المناسبة (يمن/سعودية) والضرائب الافتراضية.
- [ ] لغة كل مستخدم: العربية للمستخدمين العرب (تفضيلات المستخدم ← اللغة).
- [ ] إنشاء مستخدمين حقيقيين بالمجموعات الصحيحة — لا تشارك حساب `admin`
  للعمل اليومي، ولا تمنح `base.group_system` إلا لمسؤول النظام.

## ٤. خلف الوكيل العكسي — Reverse proxy

- [ ] نشر وكيل عكسي (Nginx/Caddy) بـ TLS أمام `ODOO_HTTP_PORT` (المنفذ
  مربوط بـ 127.0.0.1 فقط افتراضياً — أبقِه كذلك).
- [ ] `proxy_mode = True` مفعّل في `odoo.conf` (افتراضي في هذه النسخة).
- [ ] ضبط **`report.url`** في الإعدادات ← المعاملات (System Parameters) على
  عنوان الخادم الداخلي (مثل `http://127.0.0.1:8069`) — بدونه تفشل طباعة
  PDF للتقارير خلف الوكيل.
- [ ] حظر الوصول العام إلى `/web/database/manager` (على مستوى الوكيل أو
  الجدار الناري) — أو إبقاء `list_db = True` للصيانة مع الحظر فقط.
- [ ] اختبار طباعة فاتورة + تقرير (كشف حساب شريك) PDF بنجاح.

## ٥. واتساب (إن كان ضمن النطاق)

- [ ] بناء خدمة `connector` من مستودع الموصّل (انظر `docker-compose.yml`)
  وضبط `WHATSAPP_SESSIONS` بنفس `connector_session_key` للأرقام في Odoo.
- [ ] تطابق `FLOUSFLOW_WHATSAPP_CONNECTOR_SECRET` في الطرفين تماماً،
  ومسح QR من سجلات الموصّل وتأكد حالة الرقم «متصل» في Odoo.
- [ ] أو/و ربط Meta Cloud API الرسمي من إعدادات `flousflow_whatsapp_meta`.
- [ ] حملات واتساب لا تُرسل إلا لجهات فعّلت الموافقة (`whatsapp_opt_in`) —
  لا تفعّلها جماعياً.

## ٦. النسخ الاحتياطي والتشغيل

- [ ] تفعيل النسخ الآلي في `esy_admin_tools` (مجلد النسخ + مدة الاحتفاظ)
  وتنفيذ «نسخ الآن» مرة يدوياً للتأكد.
- [ ] **اختبار استعادة** نسخة واحدة على قاعدة تجريبية قبل التسليم.
- [ ] تفعيل سجل التدقيق (Audit) في `esy_admin_tools` للنماذج الحساسة.
- [ ] مراجعة سجلات أول ٢٤ ساعة (`docker compose logs web`) — لا أخطاء
  متكررة، وزمن الاستجابة طبيعي.
- [ ] تسليم العميل: بيانات الدخول، ودليل المستخدم `docs/USER-GUIDE.md`،
  وخطة التحديث `docs/UPDATE-PROCEDURE.md`.

## ٧. تحقق نهائي سريع (قبول)

- [ ] دورة بيع كاملة: عرض سعر ← أمر بيع ← فاتورة ← دفع ← طباعة.
- [ ] تقرير ميزانية عمومية وكشف حساب شريك يُطبعان بالعربية بأرقام صحيحة.
- [ ] رسالة واتساب تجريبية تصل (إن فُعّل).
- [ ] الوضع الداكن وقائمة «مرتجعات المبيعات» ظاهرتان بالعربية في واجهة
  مستخدم عربي (دليل اكتمال الترجمات).

---

*English summary: per-client install; generate real secrets in `.env` and
rotate anything ever exposed (SECURITY_ROTATION.md); load Arabic
(`-i base --load-language=ar_001`) BEFORE installing the 29 addons; verify
zero install errors; change the admin password; put a TLS reverse proxy in
front, set `report.url` to the internal address for PDF printing, restrict
the database manager; configure + test `esy_admin_tools` backups with one
restore drill; run the acceptance checks in §7.*
