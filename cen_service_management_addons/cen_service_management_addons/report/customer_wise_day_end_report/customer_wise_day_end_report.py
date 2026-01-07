# File: customer_wise_day_end_report.py

import frappe
from frappe import _

def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    # We return standard columns and data. 
    # The JS grid handles the footer totals automatically based on currency field.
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
        # --- SINGLE AMOUNT COLUMN (Positive for Sales, Negative for Returns) ---
        {
            "fieldname": "amount",
            "label": _("Total"),
            "fieldtype": "Currency",
            "options": "currency", 
            "width": 120
        },
        {
            "fieldname": "paid_amount",
            "label": _("Paid Amount"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120
        },
        {
            "fieldname": "payment_mode",
            "label": _("Payment Mode"),
            "fieldtype": "Data",
            "width": 140
        },
        {
            "fieldname": "due_amount",
            "label": _("Due Amount"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120
        },
        # --- HIDDEN CURRENCY COLUMN (REQUIRED FOR TOTALS) ---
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
    
    # 1. Dynamic Conditions
    if filters.get("customer"):
        conditions += " AND si.customer = %(customer)s"
    
    conditions += " AND si.posting_date BETWEEN %(from_date)s AND %(to_date)s"

    # 2. SQL Query 
    # We fetch raw values directly from DB. 
    # ERPNext automatically stores Return Invoices as negative numbers.
    sql_query = """
        SELECT
            si.name as invoice_no,
            si.posting_date,
            si.customer,
            si.custom_source_job_card as source_job_card,
            si.grand_total,
            si.outstanding_amount,
            si.is_return,
            si.company
        FROM
            `tabSales Invoice` si
        WHERE
            si.docstatus = 1
            {conditions}
        ORDER BY
            si.posting_date DESC, si.name DESC
    """.format(conditions=conditions)

    invoices = frappe.db.sql(sql_query, filters, as_dict=1)

    if not invoices:
        return []

    # 3. Pre-fetch Payment Modes (Optimization)
    invoice_ids = [d.invoice_no for d in invoices]
    payment_map = {}

    # A. Fetch from Payment Entry
    linked_payments = frappe.db.sql("""
        SELECT ref.reference_name as invoice, pe.mode_of_payment
        FROM `tabPayment Entry` pe
        JOIN `tabPayment Entry Reference` ref ON pe.name = ref.parent
        WHERE ref.reference_name IN %(invoices)s AND pe.docstatus = 1
    """, {"invoices": invoice_ids}, as_dict=1)

    for lp in linked_payments:
        payment_map.setdefault(lp.invoice, set()).add(lp.mode_of_payment)

    # B. Fetch from Sales Invoice Payment (POS / Internal)
    internal_payments = frappe.db.sql("""
        SELECT parent as invoice, mode_of_payment 
        FROM `tabSales Invoice Payment` 
        WHERE parent IN %(invoices)s
    """, {"invoices": invoice_ids}, as_dict=1)

    for ip in internal_payments:
        payment_map.setdefault(ip.invoice, set()).add(ip.mode_of_payment)

    # 4. Fetch Default Currency
    # Uses first invoice's company or system default
    company = invoices[0].company if invoices else frappe.defaults.get_user_default("Company")
    company_currency = frappe.get_cached_value('Company', company, 'default_currency')

    data = []
    
    for inv in invoices:
        row = inv
        
        # --- Inject Currency ---
        row["currency"] = company_currency

        # --- Map Values ---
        # Since DB stores Returns as Negative, we use values as-is.
        row["amount"] = inv.grand_total
        row["due_amount"] = inv.outstanding_amount

        # Calculate Paid Amount
        # Formula: Paid = Total - Due
        # Works for Sales: 500 - 100 = 400
        # Works for Returns: -500 - (-500) = 0
        row["paid_amount"] = inv.grand_total - inv.outstanding_amount

        # --- Payment Mode Logic ---
        modes = payment_map.get(inv.invoice_no, [])
        if modes:
            row["payment_mode"] = ", ".join(list(modes))
        else:
            if inv.is_return:
                row["payment_mode"] = "Credit Note"
            elif inv.outstanding_amount > 0:
                row["payment_mode"] = "Unpaid / Credit"
            else:
                row["payment_mode"] = "Linked Payment" 

        # --- Filter by Payment Mode (Python Side) ---
        if filters.get("mode_of_payment"):
            # If a filter is active, skip rows that don't match
            current_mode = row.get("payment_mode", "")
            if filters.get("mode_of_payment") not in current_mode:
                continue

        data.append(row)

    return data