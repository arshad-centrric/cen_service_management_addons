import frappe
from frappe.model.document import Document
from frappe.model.mapper import get_mapped_doc
from frappe.utils import nowdate

class ServiceJobCard(Document):
    pass

@frappe.whitelist()
def make_sales_invoice(source_name, target_doc=None):
    doc = get_mapped_doc("Service Job Card", source_name, {
        "Service Job Card": {
            "doctype": "Sales Invoice",
            "field_map": {
                "customer": "customer",
                "name": "custom_source_job_card", 
            }
        },
        "Service Job Card Item": {
            "doctype": "Sales Invoice Item",
            "field_map": {
                "service_item": "item_code",
                "qty": "qty",
                "description": "description"
            },
        }
    }, target_doc)

    doc.due_date = doc.posting_date or nowdate()

    # Force system to fetch Item Name, UOM, Price, and Income Account
    doc.run_method("set_missing_values")
    doc.run_method("calculate_taxes_and_totals")

    return doc