import logging

from odoo import models
from odoo.tools.pdf import merge_pdf

_logger = logging.getLogger(__name__)

# Informes de factura que se imprimen en tandas. wkhtmltopdf falla (código -11)
# cuando recibe demasiados documentos en una sola llamada (con 50 ya falla por memoria en Gañafote).
CHUNKED_REPORTS = {
    "account.report_invoice_with_payments",
    "account.report_invoice",
}
CHUNK_SIZE = 20


class IrActionsReport(models.Model):
    _inherit = "ir.actions.report"

    def _use_chunked_rendering(self, report_ref, res_ids):
        return bool(
            report_ref in CHUNKED_REPORTS
            and res_ids
            and len(res_ids) > CHUNK_SIZE
            and self._get_report(report_ref).report_type == "qweb-pdf"
        )

    def _render_qweb_pdf(self, report_ref, res_ids=None, data=None):
        if isinstance(res_ids, int):
            res_ids = [res_ids]
        if self._use_chunked_rendering(report_ref, res_ids):
            return self._render_qweb_pdf_in_chunks(report_ref, res_ids, data)
        return super()._render_qweb_pdf(report_ref, res_ids=res_ids, data=data)

    def _render_qweb_pdf_in_chunks(self, report_ref, res_ids, data=None):
        """Renderiza ``res_ids`` en tandas de ``CHUNK_SIZE`` y une los PDF resultantes."""
        pdfs = []
        for start in range(0, len(res_ids), CHUNK_SIZE):
            chunk = res_ids[start:start + CHUNK_SIZE]
            _logger.info(
                "PDF por tandas %s: documentos %s-%s de %s",
                report_ref, start + 1, start + len(chunk), len(res_ids),
            )
            pdf_content, _report_type = self._render_pdf_chunk(report_ref, chunk, dict(data or {}))
            pdfs.append(pdf_content)
        return merge_pdf(pdfs), "pdf"

    def _render_pdf_chunk(self, report_ref, chunk, data):
        return super()._render_qweb_pdf(report_ref, res_ids=chunk, data=data)
