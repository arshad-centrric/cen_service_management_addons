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
            "options": "currency", 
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
            "fieldtype": "Data", # Changed to Data because it might be a Payment Entry OR an Invoice Name
            "width": 140
        },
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
    conditions_pe = ""
    conditions_pos = ""
    
    # --- 1. BUILD CONDITIONS ---
    
    # Filter: Date Range
    conditions_pe += " AND pe.posting_date BETWEEN %(from_date)s AND %(to_date)s"
    conditions_pos += " AND si.posting_date BETWEEN %(from_date)s AND %(to_date)s"

    # Filter: Customer
    if filters.get("customer"):
        conditions_pe += " AND pe.party = %(customer)s"
        conditions_pos += " AND si.customer = %(customer)s"
        
    # Filter: Payment Mode
    if filters.get("mode_of_payment"):
        conditions_pe += " AND pe.mode_of_payment = %(mode_of_payment)s"
        conditions_pos += " AND sip.mode_of_payment = %(mode_of_payment)s"

    # --- 2. SQL QUERY (UNION) ---
    # We combine two queries: 
    # A. Standard Payment Entries
    # B. Payments inside Invoices (POS style)

    sql_query = """
        /* QUERY A: STANDARD PAYMENT ENTRIES */
        SELECT
            pe.name as reference_no,
            pe.posting_date,
            pe.party_name as customer,
            pe.mode_of_payment,
            
            /* Handle Refunds: If type is 'Pay', flip sign */
            (CASE WHEN pe.payment_type = 'Pay' THEN -1 ELSE 1 END) * COALESCE(ref.allocated_amount, pe.paid_amount) as paid_amount,
            
            ref.reference_name as invoice_no,
            si.custom_source_job_card as source_job_card
            
        FROM `tabPayment Entry` pe
        LEFT JOIN `tabPayment Entry Reference` ref ON ref.parent = pe.name
        LEFT JOIN `tabSales Invoice` si ON ref.reference_name = si.name
        WHERE pe.docstatus = 1 AND pe.party_type = 'Customer'
        {conditions_pe}

        UNION ALL

        /* QUERY B: INVOICE PAYMENTS (POS / DIRECT) */
        SELECT
            sip.parent as reference_no, /* The Invoice itself is the reference */
            si.posting_date,
            si.customer,
            sip.mode_of_payment,
            
            /* Handle Refunds: If Invoice is Return, flip sign */
            (CASE WHEN si.is_return = 1 THEN -1 ELSE 1 END) * sip.amount as paid_amount,
            
            si.name as invoice_no,
            si.custom_source_job_card as source_job_card
            
        FROM `tabSales Invoice Payment` sip
        JOIN `tabSales Invoice` si ON sip.parent = si.name
        WHERE si.docstatus = 1
        {conditions_pos}
        
        ORDER BY posting_date DESC, reference_no DESC
    """.format(conditions_pe=conditions_pe, conditions_pos=conditions_pos)

    payments = frappe.db.sql(sql_query, filters, as_dict=1)
    
    # Fetch default currency for footer
    company_currency = frappe.get_cached_value('Company', frappe.defaults.get_user_default("Company"), 'default_currency')

    data = []
    
    for row in payments:
        row["currency"] = company_currency
        
        # Clean up Reference No for POS
        # If the reference is the same as the invoice, it looks cleaner to show "Internal" or just the Invoice Name
        if row["reference_no"] == row["invoice_no"]:
             # Optional: You can mark it as 'Invoice Payment' or keep the Invoice ID
             pass 

        data.append(row)

    return data