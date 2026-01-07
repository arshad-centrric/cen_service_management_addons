import frappe

def update_job_card_invoice_status(doc, method):
    """
    Updates the 'invoice_status' field on the Service Job Card 
    whenever a linked Sales Invoice is touched.
    """
    # 1. Check if this Invoice is linked to a Job Card
    # Ensure 'custom_source_job_card' matches your actual field name in Sales Invoice
    job_card_id = doc.get("custom_source_job_card")
    
    if not job_card_id:
        return

    # 2. Find the "Best" Status for this Job Card
    # We search for ANY Sales Invoice linked to this Job Card that is:
    # - Not a Return Invoice (is_return=0)
    # - Not Cancelled (docstatus < 2)
    
    valid_invoice = frappe.db.get_value(
        "Sales Invoice",
        {
            "custom_source_job_card": job_card_id,
            "docstatus": ["<", 2], # 0=Draft, 1=Submitted
            "is_return": 0
        },
        ["status", "name"],
        as_dict=True
    )

    # 3. Determine the Status
    if valid_invoice:
        # Uses the standard status (Draft, Unpaid, Overdue, Paid)
        new_status = valid_invoice.status
    else:
        # If no valid invoice exists, reset to default
        new_status = "To Be Billed"

    # 4. Update the Service Job Card
    # We use update_modified=False to avoid changing the "Modified By" timestamp repeatedly
    frappe.db.set_value("Service Job Card", job_card_id, "invoice_status", new_status, update_modified=False)