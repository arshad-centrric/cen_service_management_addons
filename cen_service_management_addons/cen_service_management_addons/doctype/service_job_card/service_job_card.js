// frappe.listview_settings['Service Job Card'] = {
//     onload: function(listview) {
//         console.log("Job Card List Script is LOADED!"); // Check console for this
//     },
//     get_indicator: function(doc) {
//         console.log("Checking row:", doc.name, "Status:", doc.invoice_status); // Debug each row

//         const status = doc.invoice_status || "To Be Billed"; 

//         if (status === "Paid") {
//             return [__("Paid"), "green", "invoice_status,=,Paid"];
//         } 
//         else if (status === "Unpaid") {
//             return [__("Unpaid"), "orange", "invoice_status,=,Unpaid"];
//         }
//         else if (status === "Overdue") {
//             return [__("Overdue"), "red", "invoice_status,=,Overdue"];
//         }
//         else if (status === "Draft") {
//             return [__("Draft"), "gray", "invoice_status,=,Draft"];
//         }
//         else if (status === "Cancelled") {
//             return [__("Cancelled"), "red", "invoice_status,=,Cancelled"];
//         }
//         else if (status === "Credit Note") {
//              return [__("Credit Note"), "blue", "invoice_status,=,Credit Note"];
//         }
        
//         return [__("To Be Billed"), "gray", "invoice_status,=,To Be Billed"];
//     }
// };

