from frappe.model.document import Document
from omnexa_accounting.utils.enterprise_codes import ensure_invoice_name


class SaaSSourcePurchase(Document):

	def autoname(self):
		ensure_invoice_name(self, prefix="SSP-", digits=5)
	pass
