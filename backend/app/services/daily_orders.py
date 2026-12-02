"""
Day-by-day ordering (one order per customer per day) and dispatch (turning a day's orders into delivery trips).

Only real orders exist: a customer gets milk on a day only if they (or the admin) ordered for that day.
Customers can place, change or cancel a day's order until the cut-off time set by the admin (see
order_deadline). After that it is locked for them (read only); only the admin can change it.
"""
from datetime import date, datetime, time, timedelta
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.models.entities import (
    BusinessProfile, Customer, Delivery, DeliveryPoint, DeliveryRoute, DeliveryTrip, Order, OrderItem, OrderPart,
    Product, Vehicle
)
from backend.app.services import notifications
from backend.app.services.order_lines import litres_per_unit, order_what, whole_unit
from backend.app.services.order_parts import active_points, clean_parts, parts_view, save_parts
from backend.app.services.order_pricing import fill_order_items, hidden_product_ids

EDITABLE_STATUSES = ("created", "confirmed")
DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
MAX_DAYS_AHEAD = 30
DEFAULT_CUTOFF = "21:00"


def cutoff_time(db: Session) -> time:
    profile = db.query(BusinessProfile).first()
    value = (profile.order_cutoff_time if profile else None) or DEFAULT_CUTOFF
    try:
        hh, mm = value.split(":")
        return time(int(hh), int(mm))
    except (ValueError, AttributeError):
        return time(21, 0)


def cutoff_same_day(cutoff: time) -> bool:
    """
    A cut-off before noon (e.g. 01:00) is after midnight, on the delivery day itself: orders for the
    24th are open till 1 AM on the 24th. From noon on (e.g. 13:00, 21:00) it is the day before.
    """
    return cutoff < time(12, 0)


def order_deadline(db: Session, day: date, cutoff: Optional[time] = None) -> datetime:
    """Last moment a customer can place / change / cancel the order for `day`."""
    cutoff = cutoff or cutoff_time(db)
    return datetime.combine(day if cutoff_same_day(cutoff) else day - timedelta(days=1), cutoff)


def cutoff_text(cutoff: time) -> str:
    """'1:00 AM on the delivery day' / '1:00 PM the day before', for the app and the terms."""
    clock = cutoff.strftime("%I:%M %p").lstrip("0")
    return f"{clock} on the delivery day" if cutoff_same_day(cutoff) else f"{clock} the day before"


def _db_weekday(day: date) -> int:
    return day.isoweekday() % 7  # 0=Sunday .. 6=Saturday


def order_for_day(db: Session, customer_id: int, day: date) -> Optional[Order]:
    """The customer's order for a day. Newest wins if old data has several."""
    return db.query(Order).filter(Order.customer_id == customer_id, Order.delivery_date == day).order_by(
        Order.id.desc()
    ).first()


def _order_items(db: Session, order: Order) -> List[Dict]:
    out = []
    for i in db.query(OrderItem).filter(OrderItem.order_id == order.id).order_by(OrderItem.id).all():
        p = db.query(Product).filter(Product.id == i.product_id).first()
        out.append({"product_id": i.product_id, "product_name": p.product_name if p else "Product",
                    "unit": p.unit if p else "L", "quantity": i.ordered_quantity, "rate": i.unit_price,
                    "amount": i.total_amount, "delivered_quantity": i.delivered_quantity,
                    "litres": round((i.ordered_quantity or 0) * litres_per_unit(p), 3)})
    return out


def customer_days(db: Session, customer: Customer, start: date, days: int) -> List[Dict]:
    now = datetime.now()
    cutoff = cutoff_time(db)
    result = []
    for n in range(days):
        day = start + timedelta(days=n)
        order = order_for_day(db, customer.id, day)
        if order and order.status == "cancelled":
            order_active = False
        else:
            order_active = order is not None
        deadline = order_deadline(db, day, cutoff)
        open_for_orders = now <= deadline
        # Till the cut-off the customer can place, change or cancel; not once it is on a delivery trip
        editable = open_for_orders and (not order_active or order.status in EDITABLE_STATUSES)
        items = _order_items(db, order) if order_active else []
        delivery = None
        if order_active:
            ds = db.query(Delivery).filter(Delivery.order_id == order.id).all()
            if ds:
                # One delivery per place: done when every place got its milk
                done = all(d.status in ("delivered", "partially_delivered") for d in ds)
                status = ("partially_delivered" if any(d.status == "partially_delivered" for d in ds) else "delivered") \
                    if done else next((d.status for d in ds if d.status not in ("delivered", "partially_delivered")), ds[0].status)
                delivery = {"status": status, "delivered_litres": round(sum(d.total_delivered_litres or 0 for d in ds), 3),
                            "shortage_litres": round(sum(d.total_shortage_litres or 0 for d in ds), 3),
                            "places": len(ds)}
        if order_active:
            status = order.status
        elif order and order.status == "cancelled":
            status = "cancelled"
        else:
            status = "no_order"
        result.append({
            "date": day.isoformat(),
            "day_name": DAY_NAMES[_db_weekday(day)],
            "items": items,
            # How the order is split per delivery place and packet size (empty: not split)
            "parts": parts_view(db, order) if order_active else [],
            "total_qty": round(sum(i["quantity"] for i in items), 2),
            "total_amount": round(sum(i["amount"] for i in items), 2),
            "total_litres": round(sum(i["litres"] for i in items), 3),
            "source": "order" if order_active else "none",
            "status": status,
            "order_number": order.order_number if order_active else None,
            "editable": editable,
            "can_cancel": editable and order_active,
            "order_deadline": deadline.isoformat(timespec="minutes"),
            "orders_closed": not open_for_orders,
            "delivery": delivery,
        })
    return result


def set_day_quantity(db: Session, customer: Customer, day: date, items: List[Tuple[int, float]],
                     placed_by: str, is_admin: bool = False, parts: Optional[List[Dict]] = None) -> Order:
    """
    Create or change the customer's order for one day. All quantities 0 cancels the order.
    Customers: place, change or cancel until the cut-off time (order_deadline); then it is locked.
    Admin: any time before dispatch.
    `parts` (optional) splits the order per delivery place and packet size:
    [{product_id, quantity, point_id, pack_litres}]; the items are then the totals of the parts.
    A customer with delivery places must order with parts (which place gets what).
    """
    now = datetime.now()
    today = now.date()
    if day < today:
        raise HTTPException(status_code=400, detail="You cannot change a past day")
    if day > today + timedelta(days=MAX_DAYS_AHEAD):
        raise HTTPException(status_code=400, detail=f"Orders can be placed up to {MAX_DAYS_AHEAD} days ahead")
    if not is_admin:
        deadline = order_deadline(db, day)
        if now > deadline:
            raise HTTPException(
                status_code=400,
                detail=f"Orders for {day:%d %b} closed at {deadline:%I:%M %p} on {deadline:%d %b}. "
                       f"The order is locked now; please call the dairy."
            )
    from backend.app.services.billing_service import bill_for_delivery_day  # avoid import cycle
    billed = bill_for_delivery_day(db, customer.id, day)
    if billed:
        raise HTTPException(status_code=400, detail=f"{day:%d %b} is already billed in {billed.invoice_number}. "
                                                    f"Delete that bill first to change this day.")
    order = order_for_day(db, customer.id, day)
    products = {p.id: p for p in db.query(Product).all()}
    # Products already on this day's order may stay on it even if they were switched off since
    already = {i.product_id for i in db.query(OrderItem).filter(OrderItem.order_id == order.id).all()} if order else set()
    clean = None
    if parts is not None:
        used_points = {x.point_id for x in db.query(OrderPart).filter(OrderPart.order_id == order.id).all()
                       if x.point_id} if order and is_admin else set()
        items, clean = clean_parts(db, customer, parts, products, used_points)
    elif any(q and q > 0 for _, q in items) and active_points(db, customer.id):
        raise HTTPException(status_code=400, detail=(
            "This customer has delivery places. Choose which place gets each product "
            "(please update the app if you do not see the places)."))
    seen = set()
    # Products the dairy does not offer this customer: only the admin can order them
    hidden = set() if is_admin else hidden_product_ids(customer)
    for pid, qty in items:
        p = products.get(pid)
        if pid in seen:
            raise HTTPException(status_code=400, detail="The same product is listed twice")
        seen.add(pid)
        if qty is None or qty < 0:
            raise HTTPException(status_code=400, detail="Quantity cannot be negative")
        if not p or (not p.is_active and not (is_admin and pid in already) and qty > 0):
            raise HTTPException(status_code=400, detail="One of the products is not available")
        if qty > 0 and pid in hidden and pid not in already:
            raise HTTPException(status_code=400, detail=f"{p.product_name} is not available for you")
        if qty > 0 and whole_unit(p.unit) and abs(qty - round(qty)) > 1e-9:
            raise HTTPException(status_code=400, detail=f"{p.product_name} is sold per {p.unit}; enter a whole number")
        if qty > 100000:
            raise HTTPException(status_code=400, detail=f"Quantity for {p.product_name} is too large")
    wanted = [(pid, round(qty, 3)) for pid, qty in items if qty and qty > 0]
    if order and order.status not in EDITABLE_STATUSES and order.status != "cancelled":
        raise HTTPException(status_code=400, detail="This day's milk is already out for delivery and cannot be changed")
    if not wanted and (order is None or order.status == "cancelled"):
        raise HTTPException(status_code=400, detail="There is no order for this day to cancel")

    previous_what = order_what(db, order) if order and order.status != "cancelled" else None
    if not order:
        order = Order(
            order_number=f"ORD-{day:%Y%m%d}-{customer.customer_code[-3:]}-{db.query(Order).count() + 1}",
            customer_id=customer.id, branch_id=customer.branch_id, order_date=today, delivery_date=day,
            status="confirmed",
        )
        db.add(order)
        db.flush()
    else:
        db.query(OrderItem).filter(OrderItem.order_id == order.id).delete()

    order.is_standing_order = False
    order.order_date = today
    stamp = now.strftime("%d %b %H:%M")
    if wanted:
        order.status = "confirmed"
        order.notes = f"Set by {placed_by} on {stamp}"
        fill_order_items(db, order, customer, wanted)
        save_parts(db, order, clean or [])
    else:
        save_parts(db, order, [])
        order.status = "cancelled"
        order.notes = f"Cancelled by {placed_by} on {stamp}"
        order.subtotal = order.tax_amount = order.transport_charge = order.total_amount = order.total_litres = 0.0
    db.flush()
    what = order_what(db, order) if wanted else None
    if is_admin:
        notifications.order_set_by_dairy(db, customer, day, what, previous_what)
    elif what is None:
        notifications.order_cancelled_by_customer(db, customer, day, previous_what, order_deadline(db, day))
    elif previous_what is None:
        notifications.order_confirmed(db, customer, day, what, order.total_amount or 0.0, order.order_number,
                                      order_deadline(db, day))
    elif previous_what != what:
        notifications.order_changed_by_customer(db, customer, day, what, previous_what, order.total_amount or 0.0,
                                                order_deadline(db, day))
    db.commit()
    db.refresh(order)
    return order


def dispatch_day(db: Session, day: date) -> Dict:
    """
    Put every confirmed order for the day onto its route's delivery trip (one trip per route per day),
    so delivery boys see the stops. Orders already on a trip are left alone. Dispatched orders
    become 'out_for_delivery' and can no longer be changed by the customer.
    """
    orders = db.query(Order).filter(
        Order.delivery_date == day, Order.status.in_(EDITABLE_STATUSES), Order.total_amount > 0
    ).all()
    routes = {r.id: r for r in db.query(DeliveryRoute).all()}
    created_trips, added, skipped = [], [], []
    trips: Dict[int, DeliveryTrip] = {}

    def get_trip(route: DeliveryRoute) -> DeliveryTrip:
        trip = trips.get(route.id)
        if not trip:
            trip = db.query(DeliveryTrip).filter(
                DeliveryTrip.route_id == route.id, DeliveryTrip.trip_date == day,
                DeliveryTrip.status.in_(["scheduled", "in_transit"])
            ).first()
        if not trip:
            vehicle = db.query(Vehicle).filter(Vehicle.id == route.default_vehicle_id).first()
            n = db.query(DeliveryTrip).filter(DeliveryTrip.route_id == route.id, DeliveryTrip.trip_date == day).count() + 1
            trip = DeliveryTrip(
                trip_number=f"TRIP-{day:%Y%m%d}-{route.id:02d}" + (f"-{n}" if n > 1 else ""),
                route_id=route.id, vehicle_id=route.default_vehicle_id, driver_id=route.default_driver_id,
                trip_date=day, departure_time=datetime.now(), opening_km=vehicle.current_odometer_km if vehicle else 0.0,
                status="in_transit", total_milk_litres_loaded=0.0,
                total_transport_cost=route.fixed_daily_cost or 0.0,  # fixed per route per day
            )
            db.add(trip)
            db.flush()
            created_trips.append(trip.trip_number)
        trips[route.id] = trip
        return trip

    def stop_route(customer: Customer, point: Optional[DeliveryPoint]):
        """Route of a stop, or the reason it cannot go out."""
        route = routes.get(point.route_id if point and point.route_id else customer.assigned_route_id)
        where = f" ({point.name})" if point else ""
        if not route:
            return None, f"No route assigned{where}"
        if not route.default_driver_id or not route.default_vehicle_id:
            return None, f"{route.route_name} has no default driver/vehicle{where}"
        return route, None

    for order in sorted(orders, key=lambda o: (o.customer.assigned_route_id or 0, o.customer.route_stop_sequence or 0)):
        customer = order.customer
        if db.query(Delivery).filter(Delivery.order_id == order.id).first():
            continue
        # One stop per delivery place on the order (none: one stop at the customer's address)
        parts = db.query(OrderPart).filter(OrderPart.order_id == order.id).all()
        point_ids = sorted({x.point_id for x in parts if x.point_id})
        points = {p.id: p for p in db.query(DeliveryPoint).filter(DeliveryPoint.id.in_(point_ids)).all()} if point_ids else {}
        stops = [(points.get(pid), pid) for pid in point_ids] or [(None, None)]
        plan, problem = [], None
        for point, pid in stops:
            route, problem = stop_route(customer, point)
            if problem:
                break
            plan.append((point, route))
        if problem:  # the whole order waits, so no place is sent half an order
            skipped.append({"customer": customer.business_name, "reason": problem})
            continue

        products = {p.id: p for p in db.query(Product).all()}
        for point, route in plan:
            trip = get_trip(route)
            if point:
                litres = round(sum((x.quantity or 0) * (x.pack_litres or litres_per_unit(products.get(x.product_id)))
                                   for x in parts if x.point_id == point.id), 3)
            else:
                litres = order.total_litres
            seq = db.query(Delivery).filter(Delivery.trip_id == trip.id).count() + 1
            db.add(Delivery(
                trip_id=trip.id, order_id=order.id, customer_id=customer.id, delivery_sequence=seq,
                status="pending", total_ordered_litres=litres, total_delivered_litres=0.0,
                point_id=point.id if point else None,
            ))
            trip.total_milk_litres_loaded = (trip.total_milk_litres_loaded or 0.0) + litres
            db.flush()
        order.status = "out_for_delivery"
        what = order_what(db, order)
        notifications.order_dispatched(db, customer, day, what)
        added.append({"customer": customer.business_name, "litres": order.total_litres, "what": what,
                      "amount": order.total_amount,
                      "trip": ", ".join(sorted({trips[r.id].trip_number for _, r in plan})),
                      "places": [p.name for p, _ in plan if p]})

    db.commit()
    return {"date": day.isoformat(), "trips_created": created_trips, "orders_dispatched": added, "skipped": skipped}
