# دليل مطوّر Odoo.Esy

> البنية معيارية (modules) فوق Odoo 19 Community. لا تعديل على نواة Odoo. الإضافة الجديدة تُضاف دون إعادة بناء النظام.

## 1. بنية المستودع (نسخة العمل)

```
repo/
├── docker-compose.yml      # web (odoo:19.0) + db (postgres:16) + connector (Baileys)
├── odoo.conf               # addons_path يشمل odoo-dev/custom-addons
├── .env.example            # كل الأسرار عبر متغيرات بيئة — لا قيم مصلّبة
├── README-INSTALL.md       # تثبيت سحابي ومحلي، تحديث، تراجع، نسخ احتياطي
├── SECURITY_ROTATION.md    # خطة تدوير الأسرار (توثيق فقط)
├── docs/
│   ├── USER-GUIDE.md
│   ├── DEVELOPER-GUIDE.md  # هذا الملف
│   ├── ADR-FINAL.md        # سجل القرارات النهائي
│   └── UPDATE-PROCEDURE.md # إجراء التحديث التدريجي
└── odoo-dev/custom-addons/ # إضافات المنتج (المملوكة + طرف ثالث موثق)
    ├── flousflow_whatsapp/        # نواة واتساب الجماعي v19.0.1.3.0
    ├── flousflow_whatsapp_meta/   # جسر Meta Cloud API + Embedded Signup
    ├── flousflow_accounting/      # المحاسبة الموسعة
    ├── flousflow_zatca/           # رقعة نقل ZATCA
    ├── odoo_esy_brand/            # هوية Odoo.Esy (طبقة فوق minimalism_theme)
    ├── minimalism_theme/          # الثيم الأساس 19.0.1.7.0 (لا تعديل لنواته)
    └── ...                        # حزم عمودية: عقارات، سفر، مشتريات دولية
```

## 2. قواعد التطوير الملزمة

1. **لا تعديل على نواة Odoo** دون مبرر موثق؛ التوسيع بالوراثة (`_inherit`) ووراثة العروض فقط.
2. **لا وظيفة مكررة**: قبل بناء وظيفة جديدة، تحقق أن Odoo أو إضافة موجودة لا توفرها.
3. **شركة أولاً**: كل نموذج متعدد الشركات يحمل `company_id` وقواعد سجلات؛ لا `sudo()` قبل فحص الصلاحية.
4. **لغتان دائماً**: كل سلسلة ظاهرة للمستخدم لها ترجمة عربية وإنجليزية؛ لا اتجاه مصلّب (`direction: rtl` ممنوع خارج `html[dir="rtl"]`)؛ افحص التغطية بـ `python3 tools/check_translations.py`.
5. **لا أسرار في Git**: الأسرار متغيرات بيئة فقط؛ `.gitignore` يغطي `*.key` و`*.dump` و`*.sql` و`.wwebjs_cache/` و`*.zip`.

## 3. واتساب — كيف يعمل (الاتجاه الصحيح)

الوسيط الخارجي Baileys (`FlousFlow/flousflow_whatsapp_connector`) هو من يتصل بـ Odoo، وليس العكس:

```
WhatsApp → Baileys connector → POST /flousflow/whatsapp/v1/events (HMAC-SHA256)
Odoo outbox ← connector يسحب /outbox/claim كل ثانيتين → يرسل → /outbox/<id>/ack
```

- التوقيع: `X-FlousFlow-Timestamp` + `X-FlousFlow-Nonce` + `X-FlousFlow-Signature`، نافذة ±300 ثانية، Nonce لمرة واحدة.
- السر من متغير البيئة `FLOUSFLOW_WHATSAPP_CONNECTOR_SECRET` فقط. لا منفذ استماع 3100 في الوسيط؛ حقل `connector_url` الميت حُذف من `flousflow_whatsapp` في v19.0.1.3.0.
- **إصلاحات v19.0.1.3.0**: SLA للردود اللاحقة (`last_inbound_at` + `response_due_at`)، قيد فريد على المحادثة المفتوحة عبر `active_conversation_key` المخزّن + `UNIQUE(company_id, number_id, active_conversation_key)` + `pg_advisory_xact_lock`، و`IntegrityError` → HTTP 409 في `controllers/connector.py`، وفحص الصلاحية قبل `sudo()` في ربط Lead، ومحرك قوالب `flousflow.whatsapp.template*` المنقول من `whatsapp_connector`، وEmbedded Signup المعاد كتابته في `flousflow_whatsapp_meta/models/embedded_signup.py`.
- **قيد الترقية**: قبل ترقية قاعدة فيها محادثتان مفتوحتان لنفس (شركة، رقم، هاتف)، أغلق كل ما عدا الأحدث وإلا فشل إنشاء القيد الفريد.

## 4. إضافة تطبيق/وظيفة جديدة دون إعادة بناء

1. أنشئ مجلد إضافة جديد تحت `odoo-dev/custom-addons/` مع `__manifest__.py` (اعتماديات دقيقة، ترخيص موثق).
2. ورّث النماذج الموجودة (`res.partner`، `sale.order`، `account.move`) بدل نسخها — الأقسام تشارك نفس البيانات.
3. أضف عروضك وصلاحياتك (`security/ir.model.access.csv` + قواعد سجلات `company_id`) وترجماتك (`i18n/ar.po` + `en`).
4. أعد تشغيل الحاوية مع `-u <technical_name>` واختبر باللغتين وبالشركتين.

## 5. الاختبارات

- تشغيل اختبارات وحدة: `odoo-bin --test-enable -i flousflow_whatsapp -d <test_db> --stop-after-init` (وسم `flousflow_whatsapp`).
- فحص الترجمة: `python3 tools/check_translations.py` (النتيجة وقت التنفيذ: 1601/1603 = 99.9%).
- فحص نحوي: `python3 -m py_compile` لكل ملف Python، و`node --check` لملفات JS.
- **لم تُشغَّل اختبارات Odoo الـ 352 في بيئة التنفيذ** (لا Odoo ولا Docker هنا) — تشغيلها أولوية أولى على جهاز صاحب المشروع قبل أول عميل.

## 6. النشر: سحابي ومحلي بنفس الملفات

- **سحابي (اشتراك)**: مشروع Compose مستقل لكل عميل (`COMPOSE_PROJECT_NAME` + ملف `.env` خاص + قاعدة مستقلة + وسيط وسر HMAC مستقلان).
- **محلي**: نفس الملفات على خادم العميل. الفروقات موثقة في `README-INSTALL.md`.
- **Multi-Company**: فروع/شركات تابعة لكيان واحد داخل قاعدة العميل الواحد، بعزل `company_id` وقواعد السجلات.
- التحديث تدريجي: نسخة احتياطية → عميل تجريبي → دفعات → تراجع موثق (`docs/UPDATE-PROCEDURE.md`).
