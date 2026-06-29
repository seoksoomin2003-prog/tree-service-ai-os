import os
from datetime import datetime
from weasyprint import HTML, CSS
from jinja2 import Environment, FileSystemLoader

# Assuming templates are in app/templates/pdf
TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "..", "templates", "pdf")

class PDFService:
    def __init__(self):
        self.env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
        
    def generate_quote_pdf(self, quote_data: dict, tenant_data: dict, customer_data: dict, output_path: str):
        """
        Generate a PDF for a quote using WeasyPrint and Jinja2 templates.
        Uses Next.js inspired design system matching the frontend.
        """
        template = self.env.get_template("quote.html")
        
        # Prepare context data
        context = {
            "quote": quote_data,
            "tenant": tenant_data,
            "customer": customer_data,
            "generated_at": datetime.now().strftime("%B %d, %Y")
        }
        
        # Render HTML string
        rendered_html = template.render(context)
        
        # Base CSS matching the Next.js Tailwind design (vibrant, modern, clean)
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
                color: #3b82f6; /* Blue 500 */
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
                text-align: left;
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
            }
            .total-section {
                text-align: right;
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
