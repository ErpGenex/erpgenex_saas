from frappe.model.document import Document
from omnexa_accounting.utils.enterprise_codes import ensure_invoice_name


class SaaSSourceDownloadLink(Document):

	def autoname(self):
		ensure_invoice_name(self, prefix="SSDL-", digits=5)
	pass
