# File: payment_wise_day_end_report.py

import frappe
from frappe import _

def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    return columns, data

def get_columns():
    return [
        {
            "fieldname": "customer",
            "label": _("Customer"),
            "fieldtype": "Link",
            "options": "Customer",
            "width": 140
        },
        {
            "fieldname": "source_job_card", 
            "label": _("Job Card No"),
            "fieldtype": "Link",
            "options": "Service Job Card", 
            "width": 140
        },
        {
            "fieldname": "invoice_no",
            "label": _("Invoice No"),
            "fieldtype": "Link",
            "options": "Sales Invoice",
            "width": 140
        },
        {
            "fieldname": "posting_date",
            "label": _("Date"),
            "fieldtype": "Date",
            "width": 100
        },
        {
            "fieldname": "paid_amount",
            "label": _("Paid Amount"),
            "fieldtype": "Currency",
            "options": "currency", # Trigger for total row
            "width": 120
        },
        {
            "fieldname": "mode_of_payment",
            "label": _("Payment Mode"),
            "fieldtype": "Data",
            "width": 140
        },
        {
            "fieldname": "reference_no",
            "label": _("Payment Ref"),
            "fieldtype": "Link",
            "options": "Payment Entry",
            "width": 140
        },
        # --- HIDDEN CURRENCY ---
        {
            "fieldname": "currency",
            "label": _("Currency"),
            "fieldtype": "Link",
            "options": "Currency",
            "hidden": 1,
            "width": 50
        }
    ]

def get_data(filters):
    conditions = ""
    
    # Filter: Customer (applied to the Payment Entry Party)
    if filters.get("customer"):
        conditions += " AND pe.party = %(customer)s"
        
    # Filter: Date Range
    conditions += " AND pe.posting_date BETWEEN %(from_date)s AND %(to_date)s"

    # Filter: Payment Mode
    if filters.get("mode_of_payment"):
        conditions += " AND pe.mode_of_payment = %(mode_of_payment)s"

    # SQL Query: Left Joins are key here
    # 1. Start with Payment Entry (pe)
    # 2. LEFT JOIN Reference (ref) to get Invoice details (if any)
    # 3. LEFT JOIN Sales Invoice (si) to get Job Card (if any)
    
    sql_query = """
        SELECT
            pe.name as reference_no,
            pe.posting_date,
            pe.party_name as customer,
            pe.mode_of_payment,
            
            /* If we have a reference (Invoice), use allocated amount. 
               If not (Unallocated), use the full paid amount. */
            COALESCE(ref.allocated_amount, pe.paid_amount) as paid_amount,
            
            ref.reference_name as invoice_no,
            si.custom_source_job_card as source_job_card
            
        FROM
            `tabPayment Entry` pe
        LEFT JOIN
            `tabPayment Entry Reference` ref ON ref.parent = pe.name
        LEFT JOIN
            `tabSales Invoice` si ON ref.reference_name = si.name
        WHERE
            pe.docstatus = 1
            AND pe.party_type = 'Customer'
            {conditions}
        ORDER BY
            pe.posting_date DESC, pe.name DESC
    """.format(conditions=conditions)

    payments = frappe.db.sql(sql_query, filters, as_dict=1)
    
    # Fetch default currency for footer
    company_currency = frappe.get_cached_value('Company', frappe.defaults.get_user_default("Company"), 'default_currency')

    data = []
    
    for row in payments:
        row["currency"] = company_currency
        
        # If there is no invoice linked, invoice_no and source_job_card will automatically be None/Null
        # which will show as empty in the grid (exactly as requested).
        
        data.append(row)

    return data