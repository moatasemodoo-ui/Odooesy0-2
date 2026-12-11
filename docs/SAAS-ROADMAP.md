# خارطة طريق SaaS — SaaS Roadmap

## الوضع اليوم (Ready)

نموذج التسليم الأساسي والوحيد حالياً: **تثبيت مستقل لكل عميل** — نسخة
مستودع + `docker-compose.yml` + قاعدة بيانات وملف `.env` خاصان بالعميل
على خادمه أو على خادم مُدار له. لا توجد طبقة SaaS ولا كود تعدد مستأجرين
في هذه النسخة، وهذا قرار مقصود: البساطة والعزل الكامل بين العملاء أولاً.

المُجهَّز مسبقاً للمستقبل (تكوين ووثائق فقط):
- `deploy/saas/odoo-saas.conf`: إعداد خادم متعدد القواعد — `dbfilter`
  حسب النطاق الفرعي، `list_db = False`، `proxy_mode = True`، وإرشادات
  العمال (workers).
- `esy_admin_tools`: نسخ احتياطي لكل قاعدة (قابل لإعادة الاستخدام لكل
  مستأجر) + سجل تدقيق.
- `ODOO_DB_NAME` كمصدر وحيد لاسم القاعدة في نموذج العميل الواحد — يقابله
  في SaaS اسم قاعدة = النطاق الفرعي للمستأجر.

## ما تحتاجه طبقة SaaS مستقبلاً

1. **توفير المستأجر (Provisioning)**: خدمة صغيرة (خارج Odoo) تستقبل طلب
   الاشتراك فتنفذ: إنشاء قاعدة باسم النطاق الفرعي ← تحميل العربية
   `--load-language=ar_001` ← تثبيت الوحدات الـ29 ← إنشاء شركة ومستخدم
   مدير ← تفعيل النسخ الآلي. كلها خطوات CLI موجودة اليوم في `README.md`.
2. **الاشتراكات والفوترة**: خيارات — (أ) وحدة Odoo Subscriptions من
   Enterprise (ترخيص منفصل)، (ب) فوترة خارجية (Stripe/Paddle) تُفعّل/
   تُعطّل القاعدة عبر API، (ج) فوترة يدوية في مرحلة أولى. التعطيل عند
   عدم الدفع = إيقاف الوصول (حظر على مستوى الوكيل) لا حذف البيانات، مع
   فترة سماح وتصدير كامل للعميل.
3. **النطاقات وTLS**: نطاق فرعي لكل مستأجر (`<client>.odooesy.com`) +
   شهادة Wildcard (Let's Encrypt DNS-01) على وكيل عكسي واحد يمرر
   `X-Forwarded-*` — يطابق `dbfilter = ^%d$` في إعداد SaaS.
4. **النسخ لكل مستأجر**: جدولة `esy_admin_tools` داخل كل قاعدة + نسخ
   خارجي (تخزين كائنات) مع اختبار استعادة دوري؛ الاحتفاظ والتشفير
   مسؤولية طبقة التشغيل.
5. **عزل الموارد**: حدود ذاكرة/زمن في الإعداد (موجودة)، ومراقبة لكل
   قاعدة (حجم، مستخدمون، زمن استجابة)، وخيار نقل مستأجر كبير إلى مثيل
   مستقل (نفس إجراء التثبيت الفردي — لا حاجة لترحيل كود).
6. **الأمان**: `list_db = False` دائماً، مدير قواعد البيانات مغلق
   نهائياً، أسرار لكل مثيل من مدير أسرار (لا ملفات `.env` على القرص في
   الإنتاج السحابي)، وتدوير وفق `SECURITY_ROTATION.md`.

## خطوات التحويل الدقيقة (عند اتخاذ قرار SaaS)

1. تجهيز خادم (أو مثيل) جديد بإعداد `deploy/saas/odoo-saas.conf`
   والوكيل العكسي بـ Wildcard TLS — دون لمس تثبيتات العملاء الحالية.
2. ترحيل/إنشاء أول مستأجر تجريبي: قاعدة باسم نطاقه الفرعي بالإجراء
   القياسي (عربية أولاً ثم الوحدات الـ29) واستيراد بياناته إن وجدت.
3. التحقق: الدخول من النطاق الفرعي يفتح قاعدته فقط؛ نطاق فرعي غير
   معروف لا يعرض أي قاعدة؛ طباعة PDF تعمل (`report.url` داخلي).
4. بناء خدمة التوفير والفوترة (البند ١ و٢ أعلاه) وربطها بمراقبة
   الاستخدام.
5. الإطلاق التدريجي: العملاء الجدد على SaaS أولاً؛ القائمون يبقون على
   تثبيتاتهم المستقلة ما لم يطلبوا النقل.

---

*English: Ready ships per-client installs only. This roadmap + the
prepared `deploy/saas/odoo-saas.conf` (host-subdomain `dbfilter`,
`list_db = False`, `proxy_mode = True`, worker guidance) are the only
SaaS artefacts — no SaaS code exists yet. A future layer needs tenant
provisioning (a scripted version of the standard install: language first,
then the 29 addons), subscription/billing (external billing or manual
first), wildcard TLS + one subdomain per tenant, per-tenant backups via
`esy_admin_tools`, and resource isolation/monitoring. Switch-over steps
are listed above; existing per-client installs are never touched by the
conversion.*
