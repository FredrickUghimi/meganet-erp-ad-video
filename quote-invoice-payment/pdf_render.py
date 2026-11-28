"""Renders the video's quotation through the app's OWN PDF renderer (apps.documents.pdf.render_pdf + the real
quotation.html template + the real data), with the currency symbol blanked so no symbol shows. Output PNG via pdftoppm.
usage (from the backend checkout, same env as seed): OUT_DIR=<dir> python3 manage.py shell < pdf_render.py"""
import os, subprocess
from apps.business_settings import currencies
from apps.business_settings.models import BusinessSettings
from apps.core.tenancy import tenant_context
from apps.documents.models import Quotation
from apps.documents.pdf import render_pdf
from apps.organizations.models import Organization
currencies.CURRENCIES = {k: (n, "") for k, (n, s) in currencies.CURRENCIES.items()}
org = Organization.objects.get(name="Demo Trading Company")
with tenant_context(org):
    q = Quotation.objects.get(quotation_number="QUO-000001")
    b = BusinessSettings.objects.get(organization=org)
    pdf = render_pdf("documents/quotation.html", {"quotation": q, "business": b})
out = os.environ["OUT_DIR"]; open(out + "/quotation.pdf", "wb").write(pdf)
subprocess.check_call(["pdftoppm", "-png", "-r", "130", "-singlefile", out + "/quotation.pdf", out + "/quotation_pdf"])
print("pdf ok", len(pdf))
