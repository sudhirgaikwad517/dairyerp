"""
Delivery places and packets.

- A customer (e.g. one brand) may have several delivery places (Kandivali, Mira Road...). Each place can
  be on its own route / delivery boy. The customer orders per place; dispatch makes one delivery per place.
- A litre product may be ordered in packets (500 ML, 1 L). The rate stays per litre and the bill counts
  litres; packets are only for ordering, loading and delivery.

The order items keep the total per product (litres for milk), so pricing, bills, claims and reports
work exactly as before. The parts (OrderPart) record how that total is split.
"""
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.models.entities import Customer, DeliveryPoint, Order, OrderItem, OrderPart, Product
from backend.app.services.order_lines import whole_unit

MAX_PACKS = 4


# ---- Packets ----------------------------------------------------------------

def order_packs(product: Optional[Product]) -> List[float]:
    """Packet sizes (litres) a product is ordered in; empty = ordered in its own unit."""
    if not product or not product.order_packs or (product.unit or "").upper() != "L":
        return []
    out = []
    for x in product.order_packs.split(","):
        try:
            v = round(float(x), 3)
        except ValueError:
            continue
        if v > 0 and v not in out:
            out.append(v)
    return sorted(out)


def clean_packs(values: Optional[List[float]], unit: str) -> Optional[str]:
    """Validate the packet sizes typed in the product form; stored as '0.5,1'."""
    vals = sorted({round(float(v), 3) for v in (values or []) if v is not None and float(v) > 0})
    if not vals:
        return None
    if unit != "L":
        raise HTTPException(status_code=400, detail="Packet sizes can be set only for a product sold per litre (L)")
    if len(vals) > MAX_PACKS:
        raise HTTPException(status_code=400, detail=f"At most {MAX_PACKS} packet sizes")
    if any(v > 100 for v in vals):
        raise HTTPException(status_code=400, detail="Packet size is too large (litres)")
    return ",".join(f"{v:g}" for v in vals)


def pack_label(litres: Optional[float]) -> str:
    """0.5 -> '500 ML', 1 -> '1 L', 0.25 -> '250 ML'."""
    if not litres:
        return ""
    if litres < 1:
        return f"{round(litres * 1000):g} ML"
    return f"{litres:g} L"


def _qty(q: float) -> str:
    return f"{round(q or 0.0, 3):g}"


def part_text(part: OrderPart, product: Optional[Product]) -> str:
    """'20 x 500 ML' or '15 Liter'."""
    if part.pack_litres:
        return f"{_qty(part.quantity)} x {pack_label(part.pack_litres)}"
    unit = product.unit if product else ""
    return f"{_qty(part.quantity)} {'Liter' if unit == 'L' else unit}".strip()


def part_units(part: OrderPart, delivered: bool = False) -> float:
    """The part in the product's unit (litres for milk packets)."""
    q = (part.delivered_quantity or 0.0) if delivered else (part.quantity or 0.0)
    return q * (part.pack_litres or 1.0)


# ---- Delivery places --------------------------------------------------------

def active_points(db: Session, customer_id: int) -> List[DeliveryPoint]:
    return db.query(DeliveryPoint).filter(
        DeliveryPoint.customer_id == customer_id, DeliveryPoint.is_active == True  # noqa: E712
    ).order_by(DeliveryPoint.stop_sequence, DeliveryPoint.id).all()


def point_dict(p: DeliveryPoint, routes: Optional[Dict] = None, drivers: Optional[Dict] = None) -> Dict:
    d = {"id": p.id, "name": p.name, "address": p.address, "contact_person": p.contact_person, "phone": p.phone,
         "route_id": p.route_id, "driver_id": p.driver_id, "stop_sequence": p.stop_sequence or 1,
         "is_active": bool(p.is_active)}
    if routes is not None:
        r = routes.get(p.route_id)
        d["route_name"] = r.route_name if r else None
    if drivers is not None:
        u = drivers.get(p.driver_id)
        d["driver_name"] = (u.full_name or u.username) if u else None
    return d


# ---- Ordering ---------------------------------------------------------------

def clean_parts(db: Session, customer: Customer, parts: List[Dict], products: Dict[int, Product],
                existing_points: Optional[set] = None) -> Tuple[List[Tuple[int, float]], List[Dict]]:
    """
    Check the parts of an order and add them up per product.
    Returns ([(product_id, total in the product's unit)], [clean parts with quantity > 0]).
    """
    points = {p.id: p for p in active_points(db, customer.id)}
    allowed_points = set(points) | (existing_points or set())
    totals: Dict[int, float] = {}
    seen = set()
    clean = []
    for raw in parts:
        pid = raw.get("product_id")
        qty = raw.get("quantity")
        point_id = raw.get("point_id") or None
        pack = raw.get("pack_litres") or None
        p = products.get(pid)
        if not p:
            raise HTTPException(status_code=400, detail="One of the products is not available")
        if qty is None or qty < 0:
            raise HTTPException(status_code=400, detail="Quantity cannot be negative")
        if qty > 100000:
            raise HTTPException(status_code=400, detail=f"Quantity for {p.product_name} is too large")
        if allowed_points:
            if point_id is None and qty > 0:
                raise HTTPException(status_code=400, detail=f"Choose the delivery place for {p.product_name}")
            if point_id is not None and point_id not in allowed_points:
                raise HTTPException(status_code=400, detail="One of the delivery places is not available")
        elif point_id is not None:
            raise HTTPException(status_code=400, detail="This customer has no delivery places")
        packs = order_packs(p)
        if packs:
            if pack is None and qty > 0:
                raise HTTPException(status_code=400, detail=f"Choose the packet size for {p.product_name}")
            if pack is not None:
                pack = round(float(pack), 3)
                if pack not in packs:
                    raise HTTPException(status_code=400, detail=f"{p.product_name} does not come in {pack_label(pack)} packets")
                if abs(qty - round(qty)) > 1e-9:
                    raise HTTPException(status_code=400, detail=f"Enter whole packets of {p.product_name} ({pack_label(pack)})")
        else:
            if pack is not None:
                raise HTTPException(status_code=400, detail=f"{p.product_name} is not ordered in packets")
            if qty > 0 and whole_unit(p.unit) and abs(qty - round(qty)) > 1e-9:
                raise HTTPException(status_code=400, detail=f"{p.product_name} is sold per {p.unit}; enter a whole number")
        key = (point_id, pid, pack)
        if key in seen:
            raise HTTPException(status_code=400, detail="The same product is listed twice")
        seen.add(key)
        if qty <= 0:
            totals.setdefault(pid, 0.0)
            continue
        qty = round(qty, 3)
        totals[pid] = round(totals.get(pid, 0.0) + qty * (pack or 1.0), 3)
        clean.append({"product_id": pid, "point_id": point_id, "pack_litres": pack, "quantity": qty})
    return list(totals.items()), clean


def save_parts(db: Session, order: Order, parts: List[Dict]) -> None:
    db.query(OrderPart).filter(OrderPart.order_id == order.id).delete()
    for x in parts:
        db.add(OrderPart(order_id=order.id, product_id=x["product_id"], point_id=x["point_id"],
                         pack_litres=x["pack_litres"], quantity=x["quantity"]))


def order_parts(db: Session, order_id: int, point_id: Optional[int] = None, any_point: bool = True) -> List[OrderPart]:
    q = db.query(OrderPart).filter(OrderPart.order_id == order_id)
    if not any_point:
        q = q.filter(OrderPart.point_id == point_id) if point_id else q.filter(OrderPart.point_id.is_(None))
    return q.order_by(OrderPart.point_id, OrderPart.product_id, OrderPart.pack_litres, OrderPart.id).all()


def parts_view(db: Session, order: Order, products: Optional[Dict[int, Product]] = None) -> List[Dict]:
    """Order parts for screens: place, product, packets, quantity in the product's unit, delivered."""
    products = products or {p.id: p for p in db.query(Product).all()}
    points = {p.id: p for p in db.query(DeliveryPoint).filter(DeliveryPoint.customer_id == order.customer_id).all()}
    out = []
    for x in order_parts(db, order.id):
        p = products.get(x.product_id)
        pt = points.get(x.point_id)
        out.append({
            "part_id": x.id, "product_id": x.product_id, "product_name": p.product_name if p else "Product",
            "unit": p.unit if p else "", "point_id": x.point_id, "point_name": pt.name if pt else None,
            "pack_litres": x.pack_litres, "pack_label": pack_label(x.pack_litres), "quantity": x.quantity,
            "units": round(part_units(x), 3), "text": part_text(x, p),
            "delivered_quantity": x.delivered_quantity,
        })
    return out


def sync_delivered(db: Session, order: Order) -> None:
    """Order items' delivered quantity = what was handed over at every place, in the product's unit."""
    parts = order_parts(db, order.id)
    if not parts:
        return
    by_product: Dict[int, float] = {}
    for x in parts:
        by_product[x.product_id] = by_product.get(x.product_id, 0.0) + part_units(x, delivered=True)
    for i in db.query(OrderItem).filter(OrderItem.order_id == order.id).all():
        i.delivered_quantity = round(min(by_product.get(i.product_id, 0.0), i.ordered_quantity or 0.0), 3)


def pack_totals(db: Session, order_ids: List[int]) -> Dict[int, Dict[float, float]]:
    """product id -> {packet litres: packets} over the given orders (for loading the vehicle)."""
    out: Dict[int, Dict[float, float]] = {}
    if not order_ids:
        return out
    for x in db.query(OrderPart).filter(OrderPart.order_id.in_(order_ids), OrderPart.pack_litres.isnot(None)).all():
        d = out.setdefault(x.product_id, {})
        d[x.pack_litres] = round(d.get(x.pack_litres, 0.0) + (x.quantity or 0.0), 3)
    return out
