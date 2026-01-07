import frappe

# --- 1. The Core Logic (Reusable) ---
def sync_job_card_status(job_card_id):
    """
    Looks at the Sales Invoice linked to the Job Card ID 
    and updates the Job Card's status field.
    """
    if not job_card_id:
        return

    # Find the linked Sales Invoice status from the Database
    # We query the DB directly to ensure we get the latest 'Paid'/'Unpaid' status
    valid_invoice = frappe.db.get_value(
        "Sales Invoice",
        {
            "custom_source_job_card": job_card_id,
            "docstatus": ["<", 2],  # Not Cancelled
            "is_return": 0          # Not a Return
        },
        "status"
    )

    # Determine Status
    new_status = valid_invoice if valid_invoice else "To Be Billed"

    # Update the Job Card (update_modified=False prevents "Modified By" timestamp jumps)
    frappe.db.set_value("Service Job Card", job_card_id, "invoice_status", new_status, update_modified=False)


# --- 2. Hook for Sales Invoice ---
# Triggers when Invoice is Created, Saved, or Cancelled
def update_job_card_invoice_status(doc, method):
    job_card_id = doc.get("custom_source_job_card")
    sync_job_card_status(job_card_id)


# --- 3. Hook for Payment Entry ---
# Triggers when a Payment is Submitted or Cancelled
def update_job_card_from_payment(doc, method):
    """
    When a Payment is made, find the Invoices it paid, 
    then find the Job Cards for those Invoices and update them.
    """
    # Loop through the "Payment References" table to find linked Invoices
    for ref in doc.get("references") or []:
        if ref.reference_doctype == "Sales Invoice" and ref.reference_name:
            
            # Fetch the Job Card ID linked to this specific Invoice
            job_card_id = frappe.db.get_value("Sales Invoice", ref.reference_name, "custom_source_job_card")
            
            if job_card_id:
                sync_job_card_status(job_card_id)