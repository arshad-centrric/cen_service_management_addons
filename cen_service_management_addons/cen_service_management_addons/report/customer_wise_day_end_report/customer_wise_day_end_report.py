# File: customer_wise_day_end_report.py

import frappe
from frappe import _

def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    # We do NOT return a chart or report_summary here, 
    # relying on the standard JS grid to generate the footer.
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
        # --- NUMERIC COLUMNS WITH CURRENCY OPTIONS ---
        {
            "fieldname": "amount",
            "label": _("Amount"),
            "fieldtype": "Currency",
            "options": "currency",  # Links to the hidden currency column
            "width": 120
        },
        {
            "fieldname": "return_amount",
            "label": _("Return Amount"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120
        },
        {
            "fieldname": "total",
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
            "hidden": 1, # This hides it from the grid but keeps it for logic
            "width": 50
        }
    ]

def get_data(filters):
    conditions = ""
    
    if filters.get("customer"):
        conditions += " AND si.customer = %(customer)s"
    
    conditions += " AND si.posting_date BETWEEN %(from_date)s AND %(to_date)s"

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

    # --- Pre-fetch Payment Modes ---
    invoice_ids = [d.invoice_no for d in invoices]
    payment_map = {}

    # 1. Payment Entry Link
    linked_payments = frappe.db.sql("""
        SELECT ref.reference_name as invoice, pe.mode_of_payment
        FROM `tabPayment Entry` pe
        JOIN `tabPayment Entry Reference` ref ON pe.name = ref.parent
        WHERE ref.reference_name IN %(invoices)s AND pe.docstatus = 1
    """, {"invoices": invoice_ids}, as_dict=1)

    for lp in linked_payments:
        payment_map.setdefault(lp.invoice, set()).add(lp.mode_of_payment)

    # 2. Internal Invoice Payment
    internal_payments = frappe.db.sql("""
        SELECT parent as invoice, mode_of_payment 
        FROM `tabSales Invoice Payment` 
        WHERE parent IN %(invoices)s
    """, {"invoices": invoice_ids}, as_dict=1)

    for ip in internal_payments:
        payment_map.setdefault(ip.invoice, set()).add(ip.mode_of_payment)

    # --- Fetch Default Currency ---
    # We assume the first invoice's company currency, or fallback to system default
    company = invoices[0].company if invoices else frappe.defaults.get_user_default("Company")
    company_currency = frappe.get_cached_value('Company', company, 'default_currency')

    data = []
    
    for inv in invoices:
        row = inv
        
        # --- INJECT CURRENCY FOR TOTALS ---
        row["currency"] = company_currency

        # --- Handle Values ---
        if inv.is_return:
            row["amount"] = 0.0
            row["return_amount"] = inv.grand_total
            row["total"] = -1 * inv.grand_total 
            row["due_amount"] = -1 * inv.outstanding_amount
            row["paid_amount"] = row["total"] - row["due_amount"]
        else:
            row["amount"] = inv.grand_total
            row["return_amount"] = 0.0
            row["total"] = inv.grand_total
            row["due_amount"] = inv.outstanding_amount
            row["paid_amount"] = inv.grand_total - inv.outstanding_amount

        # --- Payment Mode ---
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

        # Filter Logic
        if filters.get("mode_of_payment"):
            if filters.get("mode_of_payment") not in row["payment_mode"]:
                continue

        data.append(row)

    return data