FROM odoo:19.0

USER root

RUN pip3 install --no-cache-dir --break-system-packages html2text || (apt-get update && apt-get install -y --no-install-recommends python3-html2text && rm -rf /var/lib/apt/lists/*)

# Arabic report font (OdooESY professional PDF design, odoo_esy_brand
# 19.0.5.0.0): wkhtmltopdf must find "Noto Kufi Arabic" (Regular+Bold)
# or Arabic PDFs fall back to fonts without proper Arabic shaping.
# The TTFs (SIL Open Font License) are bundled in docker/fonts/ so the
# build does not depend on distro font packages.
COPY docker/fonts/NotoKufiArabic-Regular.ttf docker/fonts/NotoKufiArabic-Bold.ttf /usr/share/fonts/truetype/odooesy/
RUN fc-cache -f >/dev/null 2>&1 || true

USER odoo
