# File: item_wise_day_end_report.py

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
            "fieldname": "item_name",
            "label": _("Item Name"),
            "fieldtype": "Data",
            "width": 140
        },
        {
            "fieldname": "description",
            "label": _("Item Description"),
            "fieldtype": "Data", # Using Data to keep row height normal. Use 'Small Text' for multiline.
            "width": 200
        },
        {
            "fieldname": "posting_date",
            "label": _("Date"),
            "fieldtype": "Date",
            "width": 100
        },
        # --- FINANCIAL COLUMNS ---
        {
            "fieldname": "amount",
            "label": _("Amount"),
            "fieldtype": "Currency",
            "options": "currency",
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
            "label": _("Total (Net)"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120
        },
        # --- HIDDEN CURRENCY (Required for Totals) ---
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
    
    # Filter: Customer
    if filters.get("customer"):
        conditions += " AND si.customer = %(customer)s"
        
    # Filter: Date Range
    conditions += " AND si.posting_date BETWEEN %(from_date)s AND %(to_date)s"

    # SQL Query: Join Parent (Sales Invoice) and Child (Sales Invoice Item)
    sql_query = """
        SELECT
            si.name as invoice_no,
            si.posting_date,
            si.customer,
            si.custom_source_job_card as source_job_card,
            si.company,
            si.is_return,
            sii.item_name,
            sii.description,
            sii.amount as item_amount
        FROM
            `tabSales Invoice` si
        JOIN
            `tabSales Invoice Item` sii ON sii.parent = si.name
        WHERE
            si.docstatus = 1
            {conditions}
        ORDER BY
            si.posting_date DESC, si.name DESC
    """.format(conditions=conditions)

    items = frappe.db.sql(sql_query, filters, as_dict=1)
    
    # Fetch default currency for the footer
    company_currency = frappe.get_cached_value('Company', frappe.defaults.get_user_default("Company"), 'default_currency')

    data = []
    
    for row in items:
        # Inject Currency
        row["currency"] = company_currency

        # --- Logic: Sale vs Return ---
        if row.is_return:
            # If Return Invoice:
            # Amount column is 0
            row["amount"] = 0.0
            # Return Amount is the Item's value
            row["return_amount"] = row["item_amount"]
            # Total is Negative (Sales - Return)
            row["total"] = -1 * row["item_amount"]
        else:
            # If Normal Sale:
            row["amount"] = row["item_amount"]
            row["return_amount"] = 0.0
            row["total"] = row["item_amount"]
        
        data.append(row)

    return data