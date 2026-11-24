from copy import deepcopy
from types import SimpleNamespace

from lxml import etree

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestReportBankAccounts(TransactionCase):
    def test_company_bank_accounts(self):
        reports = (
            ("ganafote_report_saleorder_document", "doc"),
            ("ganafote_report_invoice_document", "o"),
        )
        for report, record_name in reports:
            view = self.env.ref(f"ganafote_document_format.{report}")
            arch = etree.fromstring(view.arch_db.encode())
            bank_image = arch.xpath("//img[@alt='Caja Rural']")[0]
            bank_block = bank_image.getparent().getparent().getparent()
            for company_id in (1, 2, 3, 4, 5, 6):
                with self.subTest(report=report, company_id=company_id):
                    record = SimpleNamespace(company_id=SimpleNamespace(id=company_id))
                    html = self.env["ir.qweb"]._render(
                        deepcopy(bank_block),
                        {
                            record_name: record,
                            "is_gnf_global": company_id == 3,
                        },
                    )
                    content = " ".join(etree.HTML(str(html)).xpath("//text()")).split()
                    content = " ".join(content)
                    expected = ["ES61 3187 0022 6966 8329 1527"]
                    if company_id == 1:
                        expected = [
                            "ES65 3187 0022 6266 8329 0925",
                            "ES74 0049 0012 7123 1219 3764",
                        ]
                    elif company_id == 5:
                        expected = ["ES91 3187 0022 6167 5322 6924"]
                    elif company_id == 3 and record_name == "o":
                        expected = ["ES36 3187 0022 6367 5069 9123"]
                    self.assertEqual(content.count("IBAN"), len(expected))
                    for iban in expected:
                        self.assertIn(iban, content)
