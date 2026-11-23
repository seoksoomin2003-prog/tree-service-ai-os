import os
from datetime import datetime
from jinja2 import Environment, FileSystemLoader

# Assuming templates are in app/templates/pdf
TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "..", "templates", "pdf")

PDF_TRANSLATIONS = {
    "en-US": {
        "title": "QUOTE",
        "date": "Date",
        "quote_no": "Quote #",
        "prepared_for": "Prepared For:",
        "description": "Description",
        "amount": "Amount",
        "base_cost_label": "Base Services Cost",
        "hazard_premium_label": "Hazard / Risk Premium (AI Assessed)",
        "total_cost_label": "Total Estimated Cost",
        "footer": "This quote is valid for 30 days. Thank you for choosing {company} for your tree service needs."
    },
    "es-ES": {
        "title": "PRESUPUESTO",
        "date": "Fecha",
        "quote_no": "Presupuesto #",
        "prepared_for": "Preparado Para:",
        "description": "Descripción",
        "amount": "Importe",
        "base_cost_label": "Costo de Servicios Base",
        "hazard_premium_label": "Prima de Riesgo (Evaluado por IA)",
        "total_cost_label": "Costo Total Estimado",
        "footer": "Este presupuesto es válido por 30 días. Gracias por elegir a {company}."
    },
    "fr-FR": {
        "title": "DEVIS",
        "date": "Date",
        "quote_no": "Devis #",
        "prepared_for": "Préparé Pour:",
        "description": "Description",
        "amount": "Montant",
        "base_cost_label": "Coût des Services de Base",
        "hazard_premium_label": "Prime de Risque (Évalué par IA)",
        "total_cost_label": "Coût Total Estimé",
        "footer": "Ce devis est valable pendant 30 jours. Merci d'avoir choisi {company}."
    },
    "de-DE": {
        "title": "ANGEBOT",
        "date": "Datum",
        "quote_no": "Angebot #",
        "prepared_for": "Vorbereitet Für:",
        "description": "Beschreibung",
        "amount": "Betrag",
        "base_cost_label": "Basisdienstleistungskosten",
        "hazard_premium_label": "Risikoprämie (KI-bewertet)",
        "total_cost_label": "Geschätzte Gesamtkosten",
        "footer": "Dieses Angebot ist 30 Tage gültig. Vielen Dank, dass Sie sich für {company} entschieden haben."
    },
    "ja-JP": {
        "title": "見積書",
        "date": "日付",
        "quote_no": "見積番号 #",
        "prepared_for": "宛先:",
        "description": "説明",
        "amount": "金額",
        "base_cost_label": "基本サービス料金",
        "hazard_premium_label": "危険手当/リスクプレミアム（AI評価）",
        "total_cost_label": "見積合計金額",
        "footer": "この見積書は30日間有効です。{company}をご利用いただきありがとうございます。"
    },
    "zh-CN": {
        "title": "报价单",
        "date": "日期",
        "quote_no": "报价单号 #",
        "prepared_for": "客户:",
        "description": "说明",
        "amount": "金额",
        "base_cost_label": "基本服务费用",
        "hazard_premium_label": "危险/风险溢价（AI评估）",
        "total_cost_label": "总计估算费用",
        "footer": "本报价有效期为30天。感谢您选择{company}。"
    },
    "ar-SA": {
        "title": "عرض سعر",
        "date": "التاريخ",
        "quote_no": "رقم عرض السعر #",
        "prepared_for": "مُعد خصيصًا لـ:",
        "description": "الوصف",
        "amount": "المبلغ",
        "base_cost_label": "تكلفة الخدمات الأساسية",
        "hazard_premium_label": "رسوم المخاطر الإضافية (مقيّمة بالذكاء الاصطناعي)",
        "total_cost_label": "إجمالي التكلفة التقديرية",
        "footer": "عرض السعر هذا صالح لمدة 30 يومًا. شكرًا لاختياركم {company}."
    }
}

from app.core.pricing import format_currency_python, format_date_python

class PDFService:
    def __init__(self):
        self.env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
        
    def generate_quote_pdf(self, quote_data: dict, tenant_data: dict, customer_data: dict, output_path: str):
        """
        Generate a PDF for a quote using WeasyPrint and Jinja2 templates.
        Uses Next.js inspired design system matching the frontend.
        """
        from weasyprint import HTML, CSS
        template = self.env.get_template("quote.html")
        
        locale_code = tenant_data.get("locale") or "en-US"
        
        formatted_base_cost = format_currency_python(quote_data.get("base_cost", 0.0), locale_code)
        formatted_hazard_premium = format_currency_python(quote_data.get("hazard_premium", 0.0), locale_code)
        formatted_total_estimated = format_currency_python(quote_data.get("total_estimated", 0.0), locale_code)
        formatted_generated_at = format_date_python(datetime.now(), locale_code)
        
        translations = PDF_TRANSLATIONS.get(locale_code, PDF_TRANSLATIONS["en-US"])
        
        context = {
            "quote": quote_data,
            "tenant": tenant_data,
            "customer": customer_data,
            "generated_at": formatted_generated_at,
            "base_cost": formatted_base_cost,
            "hazard_premium": formatted_hazard_premium,
            "total_estimated": formatted_total_estimated,
            "t": translations,
            "locale": locale_code,
        }
        
        rendered_html = template.render(context)
        
        # Logical spacing and layout properties for full LTR and RTL support
        base_css = CSS(string='''
            @page {
                size: A4;
                margin: 2cm;
                @bottom-center {
                    content: "Page " counter(page) " of " counter(pages);
                    font-size: 9pt;
                    color: #64748b;
                }
            }
            body {
                font-family: 'Inter', -apple-system, sans-serif;
                color: #0f172a;
                line-height: 1.5;
            }
            .header {
                display: flex;
                justify-content: space-between;
                margin-bottom: 2rem;
                padding-bottom: 2rem;
                border-bottom: 2px solid #e2e8f0;
            }
            .tenant-name {
                font-size: 24pt;
                font-weight: 900;
                color: #1e293b;
            }
            .title {
                font-size: 20pt;
                font-weight: 800;
                color: #10b981; /* Emerald 500 */
                margin-bottom: 0.5rem;
            }
            .table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 2rem;
                margin-bottom: 2rem;
            }
            .table th {
                background-color: #f8fafc;
                text-align: start;
                padding: 12px;
                font-size: 10pt;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: #64748b;
                border-bottom: 1px solid #cbd5e1;
            }
            .table td {
                padding: 12px;
                border-bottom: 1px solid #e2e8f0;
                text-align: start;
            }
            .total-section {
                text-align: end;
                margin-top: 2rem;
                font-size: 14pt;
                font-weight: bold;
            }
            .total-amount {
                color: #10b981; /* Emerald 500 */
                font-size: 18pt;
            }
            .footer-note {
                margin-top: 4rem;
                font-size: 9pt;
                color: #94a3b8;
                text-align: center;
            }
        ''')
        
        HTML(string=rendered_html).write_pdf(output_path, stylesheets=[base_css])
        return output_path

pdf_service = PDFService()
