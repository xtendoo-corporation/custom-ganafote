from unittest import mock

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPdfBatch(TransactionCase):
    def setUp(self):
        super().setUp()
        self.report = self.env["ir.actions.report"]
        self.ids = list(range(1, 121))

    def test_chunks_are_rendered_and_merged(self):
        calls = []

        def fake_chunk(report_ref, chunk, data):
            calls.append(list(chunk))
            return b"%PDF-chunk", "pdf"

        with mock.patch.object(type(self.report), "_render_pdf_chunk", side_effect=fake_chunk), \
                mock.patch("odoo.addons.ganafote_pdf_batch.models.ir_actions_report.merge_pdf",
                           side_effect=lambda pdfs: b"".join(pdfs)) as merge, \
                mock.patch.object(type(self.report), "_get_report") as get_report:
            get_report.return_value.report_type = "qweb-pdf"
            pdf, report_type = self.report._render_qweb_pdf(
                "account.report_invoice_with_payments", res_ids=self.ids
            )

        self.assertEqual(report_type, "pdf")
        self.assertEqual([len(c) for c in calls], [20, 20, 20, 20, 20, 20])
        self.assertEqual(sum(calls, []), self.ids)
        self.assertEqual(len(merge.call_args[0][0]), 6)
        self.assertEqual(pdf, b"%PDF-chunk" * 6)

    def test_chunking_decision(self):
        with mock.patch.object(type(self.report), "_get_report") as get_report:
            get_report.return_value.report_type = "qweb-pdf"
            report = self.report
            self.assertTrue(report._use_chunked_rendering("account.report_invoice_with_payments", self.ids))
            self.assertFalse(report._use_chunked_rendering("account.report_invoice_with_payments", [1, 2]))
            self.assertFalse(report._use_chunked_rendering("sale.some_other_report", self.ids))
            self.assertFalse(report._use_chunked_rendering("account.report_invoice_with_payments", []))
            get_report.return_value.report_type = "qweb-html"
            self.assertFalse(report._use_chunked_rendering("account.report_invoice_with_payments", self.ids))
