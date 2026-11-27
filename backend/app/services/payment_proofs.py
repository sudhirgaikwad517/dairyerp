"""
Payment screenshots: a customer who paid by UPI / bank sends a photo of the payment from the app.
The dairy sees it in Billing, checks it against the bank, then records the payment (or rejects it).
A screenshot is never money by itself: only a recorded payment changes bills and the ledger.
"""
from datetime import date, datetime
from typing import Dict, List, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.models.entities import Customer, Invoice, PaymentProof
from backend.app.services import notifications
from backend.app.services.attachments import attachments_for

MAX_PENDING = 10  # per customer, so the list cannot be flooded


def target_bill(db: Session, proof: PaymentProof) -> Optional[Invoice]:
    """Bill the payment would be recorded against: the one chosen by the customer if still unpaid, else the oldest unpaid."""
    inv = proof.invoice
    if inv is not None and inv.bill_type is not None and (inv.balance_due or 0) > 0:
        return inv
    return db.query(Invoice).filter(
        Invoice.customer_id == proof.customer_id, Invoice.bill_type.isnot(None), Invoice.balance_due > 0
    ).order_by(Invoice.period_start.asc(), Invoice.id.asc()).first()


def proof_dict(db: Session, p: PaymentProof, for_admin: bool = False) -> Dict:
    inv = p.invoice
    d = {
        "id": p.id,
        "bill_id": p.invoice_id,
        "bill_number": inv.invoice_number if inv else None,
        "bill_period": None,
        "amount": round(p.amount, 2),
        "paid_on": p.paid_on.isoformat(),
        "reference_number": p.reference_number,
        "note": p.note,
        "status": p.status,
        "admin_note": p.admin_note,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "photo_ids": [a.id for a in attachments_for(db, "payment_proof", p.id)],
    }
    if inv is not None and inv.period_start:
        from backend.app.services.billing_service import period_label
        d["bill_period"] = period_label(inv.bill_type, inv.period_start, inv.period_end)
    if for_admin:
        c = p.customer
        d.update({"customer_id": p.customer_id, "customer_name": c.business_name if c else "",
                  "customer_code": c.customer_code if c else ""})
        if p.status == "pending":
            t = target_bill(db, p)
            d["target_bill"] = ({"id": t.id, "invoice_number": t.invoice_number, "balance_due": round(t.balance_due or 0, 2),
                                 "customer_name": d["customer_name"]} if t else None)
    return d


def create_proof(db: Session, customer: Customer, amount: float, paid_on: Optional[date], bill_id: Optional[int],
                 reference: Optional[str], note: Optional[str]) -> PaymentProof:
    if not amount or amount <= 0:
        raise HTTPException(status_code=400, detail="Enter the amount you paid")
    if amount > 1_000_000:
        raise HTTPException(status_code=400, detail="Amount looks too large")
    paid_on = paid_on or date.today()
    if paid_on > date.today():
        raise HTTPException(status_code=400, detail="Payment date cannot be in the future")
    inv = None
    if bill_id:
        inv = db.query(Invoice).filter(Invoice.id == bill_id, Invoice.customer_id == customer.id,
                                       Invoice.bill_type.isnot(None)).first()
        if not inv:
            raise HTTPException(status_code=404, detail="Bill not found")
    pending = db.query(PaymentProof).filter(PaymentProof.customer_id == customer.id,
                                            PaymentProof.status == "pending").count()
    if pending >= MAX_PENDING:
        raise HTTPException(status_code=400, detail="You already have many screenshots waiting. Please wait for the dairy to check them.")
    proof = PaymentProof(customer_id=customer.id, invoice_id=inv.id if inv else None, amount=round(amount, 2),
                         paid_on=paid_on, reference_number=(reference or "").strip()[:100] or None,
                         note=(note or "").strip()[:500] or None, status="pending")
    db.add(proof)
    db.flush()
    where = f" for {inv.invoice_number}" if inv else ""
    notifications.notify_admin(db, "payment_proof", f"Payment screenshot: {notifications.money(proof.amount)}",
                               f"{customer.business_name} sent a payment screenshot of {notifications.money(proof.amount)}"
                               f"{where}, paid on {notifications.day_text(paid_on)}. Check it in Billing and record it.",
                               "bills", customer.id)
    return proof


def list_proofs(db: Session, status: Optional[str] = None, customer_id: Optional[int] = None, limit: int = 100) -> List[PaymentProof]:
    q = db.query(PaymentProof)
    if status:
        q = q.filter(PaymentProof.status == status)
    if customer_id:
        q = q.filter(PaymentProof.customer_id == customer_id)
    return q.order_by(PaymentProof.id.desc()).limit(limit).all()


def pending_proof(db: Session, proof_id: int) -> PaymentProof:
    proof = db.query(PaymentProof).filter(PaymentProof.id == proof_id).first()
    if not proof:
        raise HTTPException(status_code=404, detail="Payment screenshot not found")
    if proof.status != "pending":
        raise HTTPException(status_code=400, detail="This payment screenshot is already checked")
    return proof


def mark_recorded(proof: PaymentProof, payment_id: int) -> None:
    proof.status = "recorded"
    proof.payment_id = payment_id
    proof.reviewed_at = datetime.utcnow()


def reject_proof(db: Session, proof: PaymentProof, note: str) -> None:
    note = (note or "").strip()
    if not note:
        raise HTTPException(status_code=400, detail="Write why it is not accepted, so the customer knows")
    proof.status = "rejected"
    proof.admin_note = note[:500]
    proof.reviewed_at = datetime.utcnow()
    notifications.notify_customer(db, proof.customer_id, "payment_proof_rejected", "Payment screenshot not accepted",
                                  f"Your screenshot of {notifications.money(proof.amount)} paid on "
                                  f"{notifications.day_text(proof.paid_on)} was not accepted. Reason: {proof.admin_note}",
                                  "bills")
