import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';

import '../models/dairy_models.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';
import '../utils/format.dart';
import '../widgets/order_details.dart';
import '../widgets/ui.dart';
import 'delivery_places_screen.dart';
import 'error_view.dart';
import '../widgets/floating_nav_bar.dart';

/// Next 14 days of milk. A day's order can be placed, changed or cancelled till its cut-off time;
/// after that it is locked and only shown.
class DailyOrdersScreen extends StatefulWidget {
  const DailyOrdersScreen({super.key});

  @override
  State<DailyOrdersScreen> createState() => _DailyOrdersScreenState();
}

class _DailyOrdersScreenState extends State<DailyOrdersScreen> {
  List<DayPlan> _days = [];
  List<ProductItem> _products = [];
  List<DeliveryPlace> _places = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final results = await Future.wait([
        ApiService.getDays(days: 14),
        ApiService.getProducts(),
        ApiService.getDeliveryPlaces().catchError((_) => <DeliveryPlace>[]),
      ]);
      setState(() {
        _days = results[0] as List<DayPlan>;
        _products = results[1] as List<ProductItem>;
        _places = results[2] as List<DeliveryPlace>;
      });
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _openPlaces() async {
    final changed = await Navigator.push<bool>(context, MaterialPageRoute(builder: (_) => const DeliveryPlacesScreen()));
    if (changed == true && mounted) _load();
  }

  Future<void> _open(DayPlan day) async {
    final updated = await showDayOrderSheet(context, day, products: _products, places: _places);
    if (updated != null) {
      setState(() => _days = _days.map((d) => d.date == updated.date ? updated : d).toList());
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('My Daily Milk')),
      body: _loading && _days.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : _error != null && _days.isEmpty
          ? ErrorView(message: _error!, onRetry: _load)
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                physics: const AlwaysScrollableScrollPhysics(),
                // Room for the floating bottom bar
                padding: EdgeInsets.fromLTRB(16, 16, 16, navBarListPadding(context)),
                children: [
                  const InfoBanner(
                    'Tap a day to order. You can change or cancel an order till its cut-off time. '
                    'After that it is locked and you can only view it.',
                    icon: Icons.schedule_rounded,
                  ),
                  const SizedBox(height: 8),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: TextButton.icon(
                      onPressed: _openPlaces,
                      icon: const Icon(Icons.location_on_outlined, size: 20),
                      label: Text(_places.isEmpty
                          ? 'Need milk at more than one place? Add delivery places'
                          : 'Delivery places (${_places.length}): ${_places.map((p) => p.name).join(', ')}'),
                    ),
                  ),
                  const SizedBox(height: 4),
                  ..._days.map(_dayTile),
                ],
              ),
            ),
    );
  }

  Widget _dayTile(DayPlan d) {
    final isToday = d.date == ApiService.isoDate(DateTime.now());
    final (label, color) = dayStatus(d);
    final deadline = DateFormat('h:mm a, dd MMM').format(d.orderDeadline);
    final sub = d.status == 'delivered' && d.items.any((i) => i.deliveredQuantity != null)
        ? 'Delivered ${d.deliveredWhat}'
        : d.editable
        ? (d.hasOrder ? 'Change or cancel till $deadline' : 'Order till $deadline')
        : (d.hasOrder ? (d.status == 'out_for_delivery' ? 'On the way' : 'Locked • view only') : 'Orders closed');
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Material(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: () => _open(d),
          child: Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: isToday ? AppTheme.primaryBlue : AppTheme.border, width: isToday ? 1.5 : 1),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SizedBox(
                  width: 46,
                  child: Column(
                    children: [
                      Text(
                        DateFormat('EEE').format(d.day).toUpperCase(),
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w700,
                          color: isToday ? AppTheme.primaryBlue : AppTheme.textMuted,
                        ),
                      ),
                      Text(DateFormat('dd').format(d.day), style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800)),
                      Text(DateFormat('MMM').format(d.day), style: const TextStyle(fontSize: 11, color: AppTheme.textMuted)),
                    ],
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: d.hasOrder
                                ? Text(
                                    rupees(d.totalAmount),
                                    style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: AppTheme.navy),
                                  )
                                : Text(
                                    isToday ? 'Today' : 'No order',
                                    style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: AppTheme.textMuted),
                                  ),
                          ),
                          StatusChip(label, color: color),
                        ],
                      ),
                      if (d.hasOrder) ...[
                        const SizedBox(height: 4),
                        Text(
                          daySummaryText(d),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 13, color: AppTheme.textMain),
                        ),
                      ],
                      const SizedBox(height: 6),
                      Row(
                        children: [
                          Icon(
                            d.editable ? Icons.edit_calendar_outlined : Icons.lock_outline,
                            size: 15,
                            color: d.editable ? AppTheme.primaryBlue : AppTheme.textMuted,
                          ),
                          const SizedBox(width: 5),
                          Expanded(
                            child: Text(
                              sub,
                              style: TextStyle(fontSize: 12, color: d.editable ? AppTheme.primaryBlue : AppTheme.textMuted),
                            ),
                          ),
                          if (d.hasOrder || d.editable)
                            const Icon(Icons.chevron_right, size: 20, color: AppTheme.textMuted),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Status label and colour of a day.
(String, Color) dayStatus(DayPlan d) {
  if (!d.hasOrder) return (d.status == 'cancelled' ? 'Cancelled' : 'No order', AppTheme.textMuted);
  switch (d.status) {
    case 'delivered':
    case 'invoiced':
    case 'paid':
      return ('Delivered', AppTheme.freshGreen);
    case 'out_for_delivery':
      return ('On the way', AppTheme.warmAmber);
    default:
      return d.editable ? ('Ordered', AppTheme.primaryBlue) : ('Locked', AppTheme.navy);
  }
}

/// One line for a day's card: '500 pouch • Cow Milk Brand Pouch - 1 L', or '4 products • 1,250 L'.
String daySummaryText(DayPlan d) {
  if (d.items.length == 1) {
    final i = d.items.first;
    return '${qtyUnit(i.quantity, i.unit)} • ${i.productName}';
  }
  return '${d.items.length} products${d.totalLitres > 0 ? ' • ${qty(d.totalLitres)} Liter milk' : ''}';
}

List<OrderLineView> dayLines(DayPlan d) => d.items
    .map(
      (i) => OrderLineView(
        name: i.productName,
        unit: i.unit,
        qty: i.quantity,
        rate: i.rate,
        amount: i.amount,
        delivered: i.deliveredQuantity,
      ),
    )
    .toList();

/// Opens a day. An ordered day shows its details first (products, quantity x rate, total), with
/// Change / Cancel while it is still open; an open day without an order goes straight to the order form.
/// Returns the updated day after a save or cancel, or null.
Future<DayPlan?> showDayOrderSheet(BuildContext context, DayPlan day,
    {List<ProductItem>? products, List<DeliveryPlace>? places}) async {
  final messenger = ScaffoldMessenger.of(context);
  final when = DateFormat('EEEE, dd MMM').format(day.day);
  if (day.editable && day.hasOrder) {
    final deadline = DateFormat('h:mm a, dd MMM').format(day.orderDeadline);
    final (label, color) = dayStatus(day);
    final action = await showOrderDetailsSheet<String>(
      context,
      title: when,
      subtitle: [
        '${day.items.length} product${day.items.length == 1 ? '' : 's'}',
        if (day.totalLitres > 0) '${qty(day.totalLitres)} Liter milk',
        'rates include GST',
      ].join(' • '),
      statusText: label,
      statusColor: color,
      lines: dayLines(day),
      total: day.totalAmount,
      note: SheetNote(
        '${day.parts.isNotEmpty ? '${partsText(day.parts)}\n\n' : ''}'
        'You can change or cancel this order till $deadline. After that it is locked.',
        icon: Icons.edit_calendar_outlined,
        color: AppTheme.primaryBlue,
      ),
      actions: [
        ElevatedButton.icon(
          onPressed: () => Navigator.pop(context, 'change'),
          icon: const Icon(Icons.edit_outlined, size: 18),
          label: const Text('Change Order'),
        ),
        if (day.canCancel)
          OutlinedButton.icon(
            onPressed: () => Navigator.pop(context, 'cancel'),
            style: OutlinedButton.styleFrom(
              foregroundColor: AppTheme.alertRose,
              side: const BorderSide(color: AppTheme.alertRose),
            ),
            icon: const Icon(Icons.cancel_outlined, size: 18),
            label: const Text('Cancel Order'),
          ),
      ],
    );
    if (!context.mounted) return null;
    if (action == 'cancel') return _cancelDay(context, day);
    if (action != 'change') return null;
  }
  if (!day.editable) {
    if (!day.hasOrder) {
      messenger.showSnackBar(
        SnackBar(
          content: Text(
            day.ordersClosed
                ? 'Orders for ${DateFormat('dd MMM').format(day.day)} closed at '
                      '${DateFormat('h:mm a, dd MMM').format(day.orderDeadline)}. Please call the dairy.'
                : 'This day can no longer be ordered.',
          ),
        ),
      );
      return null;
    }
    final (label, color) = dayStatus(day);
    await showOrderDetailsSheet<void>(
      context,
      title: when,
      subtitle: 'Your order',
      statusText: label,
      statusColor: color,
      lines: dayLines(day),
      total: day.totalAmount,
      note: SheetNote(
        (day.parts.isNotEmpty ? '${partsText(day.parts)}\n\n' : '') +
        (day.status == 'delivered'
            ? 'Delivered. You are billed only for what was delivered.'
            : day.status == 'out_for_delivery'
            ? 'Your order is on the way.'
            : 'Locked at ${DateFormat('h:mm a, dd MMM').format(day.orderDeadline)}. Please call the dairy for any change.'),
        icon: day.status == 'delivered' ? Icons.check_circle_outline : Icons.lock_outline,
      ),
    );
    return null;
  }
  List<ProductItem> list = products ?? [];
  List<DeliveryPlace>? placeList = places;
  try {
    if (list.isEmpty) list = await ApiService.getProducts();
    placeList ??= await ApiService.getDeliveryPlaces();
  } on ApiException catch (e) {
    messenger.showSnackBar(SnackBar(content: Text(e.message), backgroundColor: AppTheme.alertRose));
    return null;
  }
  if (!context.mounted) return null;
  final updated = await showModalBottomSheet<DayPlan>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    backgroundColor: Colors.white,
    builder: (_) => _DayEditor(day: day, products: list, places: placeList ?? const []),
  );
  if (updated != null) {
    messenger.showSnackBar(
      SnackBar(
        content: Text(
          updated.hasOrder
              ? '${DateFormat('EEE, dd MMM').format(updated.day)}: order saved, ${rupees(updated.totalAmount)}'
              : '${DateFormat('EEE, dd MMM').format(updated.day)}: order cancelled',
        ),
        backgroundColor: updated.hasOrder ? AppTheme.freshGreen : AppTheme.navy,
      ),
    );
  }
  return updated;
}

/// Cancels a day's order after asking. Returns the updated day, or null.
Future<DayPlan?> _cancelDay(BuildContext context, DayPlan day) async {
  final messenger = ScaffoldMessenger.of(context);
  final deadline = DateFormat('h:mm a, dd MMM').format(day.orderDeadline);
  final ok = await showDialog<bool>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: const Text('Cancel this order?'),
      content: Text(
        '${DateFormat('EEEE, dd MMM').format(day.day)} • ${rupees(day.totalAmount)}\n\n'
        'No milk will come on this day. You can order again till $deadline.',
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Go back')),
        ElevatedButton(
          style: ElevatedButton.styleFrom(backgroundColor: AppTheme.alertRose),
          onPressed: () => Navigator.pop(ctx, true),
          child: const Text('Cancel Order'),
        ),
      ],
    ),
  );
  if (ok != true) return null;
  try {
    final updated = await ApiService.setDay(day.day, [
      for (final i in day.items) {'product_id': i.productId, 'quantity': 0.0},
    ], parts: const []);
    messenger.showSnackBar(
      SnackBar(content: Text('${DateFormat('EEE, dd MMM').format(day.day)}: order cancelled'), backgroundColor: AppTheme.navy),
    );
    return updated;
  } on ApiException catch (e) {
    messenger.showSnackBar(SnackBar(content: Text(e.message), backgroundColor: AppTheme.alertRose));
    return null;
  }
}

class _DayEditor extends StatefulWidget {
  final DayPlan day;
  final List<ProductItem> products;
  final List<DeliveryPlace> places;

  const _DayEditor({required this.day, required this.products, this.places = const []});

  @override
  State<_DayEditor> createState() => _DayEditorState();
}

/// One quantity box: a product (at a delivery place, in a packet size).
class _Slot {
  final DeliveryPlace? place;
  final ProductItem product;
  final PackSize? pack;
  const _Slot(this.place, this.product, this.pack);

  String get key => '${place?.id ?? ''}|${product.id}|${pack?.litres ?? ''}';
  bool get whole => pack != null || product.whole;
  String get unitText => pack != null ? 'packets' : unitName(product.unit);
  /// The quantity in the product's unit (litres for packets)
  double units(double q) => q * (pack?.litres ?? 1);
}

class _DayEditorState extends State<_DayEditor> {
  final Map<String, TextEditingController> _qty = {};
  late final List<ProductItem> _products;
  late final List<_Slot> _slots;
  bool _saving = false;
  String? _error;

  List<DeliveryPlace?> get _places => widget.places.isEmpty ? [null] : widget.places;

  @override
  void initState() {
    super.initState();
    // Products on sale, plus any already on this day's order
    _products = [...widget.products];
    for (final i in widget.day.items) {
      if (!_products.any((p) => p.id == i.productId)) {
        _products.add(
          ProductItem(
            id: i.productId,
            sku: '',
            name: i.productName,
            category: '',
            unit: i.unit,
            packSize: '',
            b2bPrice: i.rate,
            price: i.rate,
          ),
        );
      }
    }
    _slots = [
      for (final place in _places)
        for (final p in _products)
          if (p.packs.isEmpty) _Slot(place, p, null) else for (final pack in p.packs) _Slot(place, p, pack),
    ];
    // Current order: from its parts, or (older orders) the total per product
    final current = <String, double>{};
    if (widget.day.parts.isNotEmpty) {
      for (final x in widget.day.parts) {
        current['${x.pointId ?? ''}|${x.productId}|${x.packLitres ?? ''}'] = x.quantity;
      }
    } else if (widget.places.isEmpty) {
      for (final i in widget.day.items) {
        current['|${i.productId}|'] = (current['|${i.productId}|'] ?? 0) + i.quantity;
      }
    }
    for (final s in _slots) {
      final v = current[s.key] ?? 0;
      _qty[s.key] = TextEditingController(text: v > 0 ? qty(v).replaceAll(',', '') : '')..addListener(() => setState(() {}));
    }
  }

  @override
  void dispose() {
    for (final c in _qty.values) {
      c.dispose();
    }
    super.dispose();
  }

  double _value(_Slot s) => double.tryParse(_qty[s.key]!.text) ?? 0.0;

  /// Rate for a product on this day: the order's own rate if already on it, else today's rate.
  double _rate(ProductItem p) {
    final onOrder = widget.day.items.where((i) => i.productId == p.id);
    return onOrder.isNotEmpty ? onOrder.first.rate : p.price;
  }

  /// Total per product in its unit (packets added up as litres): what is billed.
  Map<int, double> get _totals {
    final t = <int, double>{};
    for (final s in _slots) {
      final v = _value(s);
      if (v > 0) t[s.product.id] = (t[s.product.id] ?? 0) + s.units(v);
    }
    return t;
  }

  List<OrderLineView> get _lines {
    final t = _totals;
    return _products
        .where((p) => (t[p.id] ?? 0) > 0)
        .map((p) => OrderLineView(name: p.name, unit: p.unit, qty: t[p.id]!, rate: _rate(p), amount: t[p.id]! * _rate(p)))
        .toList();
  }

  double get _total => _lines.fold(0.0, (sum, l) => sum + l.amount);

  bool get _isChange => widget.day.hasOrder;

  void _step(_Slot s, int by) {
    final next = (_value(s) + by).clamp(0, 100000).toDouble();
    _qty[s.key]!.text = next > 0 ? qty(next).replaceAll(',', '') : '';
  }

  /// 'Kandivali: 20 x 500 ML, 10 x 1 L Cow Milk' lines for the confirmation
  String get _splitText {
    final byPlace = <String, List<String>>{};
    for (final s in _slots) {
      final v = _value(s);
      if (v <= 0) continue;
      final what = s.pack != null ? '${qty(v)} x ${s.pack!.label}' : qtyUnit(v, s.product.unit);
      byPlace.putIfAbsent(s.place?.name ?? '', () => []).add('$what ${s.product.name}');
    }
    final onlyTotals = widget.places.isEmpty && _slots.every((s) => s.pack == null);
    if (onlyTotals) return '';
    return byPlace.entries.map((e) => '${e.key.isEmpty ? '' : '${e.key}: '}${e.value.join(', ')}').join('\n');
  }

  Future<void> _save({bool cancel = false}) async {
    final wanted = _slots.where((s) => _value(s) > 0).toList();
    if (!cancel) {
      final bad = wanted.where((s) => s.whole && _value(s) != _value(s).roundToDouble()).toList();
      if (bad.isNotEmpty) {
        final s = bad.first;
        setState(() => _error = s.pack != null
            ? 'Enter whole packets of ${s.product.name} (${s.pack!.label})'
            : '${s.product.name} is sold per ${unitName(s.product.unit)}; enter a whole number');
        return;
      }
      if (wanted.isEmpty) {
        setState(() => _error = 'Enter a quantity for at least one product');
        return;
      }
    }
    final deadline = DateFormat('h:mm a, dd MMM').format(widget.day.orderDeadline);
    final split = cancel ? '' : _splitText;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(cancel ? 'Cancel this order?' : (_isChange ? 'Save the changes?' : 'Place this order?')),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(DateFormat('EEEE, dd MMM').format(widget.day.day), style: const TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(height: 10),
              if (!cancel) OrderLinesTable(lines: _lines, total: _total),
              if (split.isNotEmpty) ...[
                const SizedBox(height: 10),
                Text(split, style: const TextStyle(fontSize: 13)),
              ],
              const SizedBox(height: 10),
              Text(
                cancel
                    ? 'No milk will come on this day. You can order again till $deadline.'
                    : 'You can change or cancel it till $deadline. After that it is locked.',
                style: const TextStyle(fontSize: 13, color: AppTheme.textMuted),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Go back')),
          ElevatedButton(
            style: cancel ? ElevatedButton.styleFrom(backgroundColor: AppTheme.alertRose) : null,
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(cancel ? 'Cancel Order' : (_isChange ? 'Save Changes' : 'Place Order')),
          ),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      final parts = cancel
          ? <Map<String, dynamic>>[]
          : wanted
              .map((s) => {
                    'product_id': s.product.id,
                    'quantity': _value(s),
                    'point_id': s.place?.id,
                    'pack_litres': s.pack?.litres,
                  })
              .toList();
      final updated = await ApiService.setDay(widget.day.day, const [], parts: parts);
      if (mounted) Navigator.pop(context, updated);
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final lines = _lines;
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: ConstrainedBox(
        constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * 0.9),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 0, 20, 8),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '${_isChange ? 'Change order' : 'Order'} • ${DateFormat('EEE, dd MMM').format(widget.day.day)}',
                    style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: AppTheme.navy),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'Change or cancel till ${DateFormat('h:mm a, dd MMM').format(widget.day.orderDeadline)} • rates include GST',
                    style: const TextStyle(fontSize: 12.5, color: AppTheme.textMuted),
                  ),
                  if (widget.places.isNotEmpty)
                    const Padding(
                      padding: EdgeInsets.only(top: 4),
                      child: Text('Enter what each place needs. You get one bill for all places.',
                          style: TextStyle(fontSize: 12.5, color: AppTheme.primaryBlue)),
                    ),
                ],
              ),
            ),
            Flexible(
              child: ListView(
                shrinkWrap: true,
                padding: const EdgeInsets.fromLTRB(20, 4, 20, 8),
                children: [
                  for (final place in _places) ...[
                    if (place != null) _placeHeader(place),
                    for (final entry in _groups(place).entries) _groupCard(entry.key, entry.value),
                  ],
                  if (lines.isNotEmpty) ...[
                    const SizedBox(height: 6),
                    const Text(
                      'ORDER SUMMARY',
                      style: TextStyle(
                        fontSize: 11.5,
                        fontWeight: FontWeight.w800,
                        color: AppTheme.textMuted,
                        letterSpacing: 0.6,
                      ),
                    ),
                    const SizedBox(height: 8),
                    OrderLinesTable(lines: lines, total: _total),
                  ],
                  if (_error != null) ...[
                    const SizedBox(height: 10),
                    Text(_error!, style: const TextStyle(color: AppTheme.alertRose)),
                  ],
                ],
              ),
            ),
            SafeArea(
              top: false,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(20, 8, 20, 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    ElevatedButton(
                      onPressed: _saving || lines.isEmpty ? null : () => _save(),
                      child: _saving
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                            )
                          : Text(
                              lines.isEmpty
                                  ? 'Enter a quantity'
                                  : '${_isChange ? 'Save Changes' : 'Place Order'} • ${rupees(_total)}',
                            ),
                    ),
                    if (widget.day.canCancel)
                      TextButton.icon(
                        onPressed: _saving ? null : () => _save(cancel: true),
                        icon: const Icon(Icons.cancel_outlined, size: 18, color: AppTheme.alertRose),
                        label: const Text('Cancel this order', style: TextStyle(color: AppTheme.alertRose)),
                      ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  /// Slots of one place, by product group (sizes of one product together)
  Map<String, List<_Slot>> _groups(DeliveryPlace? place) {
    final groups = <String, List<_Slot>>{};
    for (final s in _slots.where((s) => s.place?.id == place?.id)) {
      groups.putIfAbsent(s.product.group, () => []).add(s);
    }
    return groups;
  }

  Widget _placeHeader(DeliveryPlace place) {
    final litres = _slots.where((s) => s.place?.id == place.id && s.product.unit == 'L').fold(0.0, (t, s) => t + s.units(_value(s)));
    return Padding(
      padding: const EdgeInsets.only(top: 6, bottom: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(Icons.location_on_outlined, color: AppTheme.primaryBlue, size: 20),
          const SizedBox(width: 6),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(place.name, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: AppTheme.navy)),
                if (place.address.isNotEmpty)
                  Text(place.address, style: const TextStyle(fontSize: 12, color: AppTheme.textMuted)),
              ],
            ),
          ),
          if (litres > 0)
            Text('${qty(litres)} Liter', style: const TextStyle(fontWeight: FontWeight.w700, color: AppTheme.primaryBlue)),
        ],
      ),
    );
  }

  Widget _groupCard(String name, List<_Slot> slots) {
    final hasSizes = slots.length > 1 || slots.first.product.variantName.isNotEmpty || slots.first.pack != null;
    final desc = slots.first.product.description;
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 12, 14, 4),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(name, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700)),
                if (slots.first.pack != null)
                  Text('${rupees(_rate(slots.first.product))} / Liter', style: const TextStyle(fontSize: 12, color: AppTheme.textMuted)),
                if (desc.isNotEmpty) Text(desc, style: const TextStyle(fontSize: 12, color: AppTheme.textMuted)),
              ],
            ),
          ),
          for (final s in slots) _slotRow(s, hasSizes),
          const SizedBox(height: 6),
        ],
      ),
    );
  }

  Widget _slotRow(_Slot s, bool hasSizes) {
    final v = _value(s);
    final p = s.product;
    final label = s.pack != null ? '${s.pack!.label} packet' : (p.variantName.isNotEmpty ? p.variantName : p.name);
    final rateText = s.pack != null
        ? '${rupees(_rate(p) * s.pack!.litres)} / packet'
        : '${rupees(_rate(p))} / ${unitName(p.unit)}';
    return Padding(
      padding: const EdgeInsets.fromLTRB(14, 6, 8, 6),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (hasSizes) Text(label, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
                Text(rateText, style: const TextStyle(fontSize: 12.5, color: AppTheme.textMuted)),
                if (v > 0)
                  Text(
                    s.pack != null
                        ? '${qty(s.units(v))} Liter • ${rupees(s.units(v) * _rate(p))}'
                        : rupees(v * _rate(p)),
                    style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700, color: AppTheme.primaryBlue),
                  ),
              ],
            ),
          ),
          _stepButton(Icons.remove, v > 0 ? () => _step(s, -1) : null),
          SizedBox(
            width: 72,
            child: TextField(
              controller: _qty[s.key],
              textAlign: TextAlign.center,
              keyboardType: s.whole ? TextInputType.number : const TextInputType.numberWithOptions(decimal: true),
              inputFormatters: [FilteringTextInputFormatter.allow(s.whole ? RegExp(r'^\d*') : RegExp(r'^\d*\.?\d{0,2}'))],
              style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
              decoration: InputDecoration(
                hintText: '0',
                isDense: true,
                contentPadding: const EdgeInsets.symmetric(vertical: 10, horizontal: 4),
                helperText: s.unitText,
                helperStyle: const TextStyle(fontSize: 10.5),
                border: const OutlineInputBorder(),
              ),
            ),
          ),
          _stepButton(Icons.add, () => _step(s, 1)),
        ],
      ),
    );
  }

  Widget _stepButton(IconData icon, VoidCallback? onTap) => IconButton(
    onPressed: onTap,
    icon: Icon(icon, size: 20),
    style: IconButton.styleFrom(
      backgroundColor: onTap == null ? null : AppTheme.primaryBlue.withValues(alpha: 0.08),
      foregroundColor: AppTheme.primaryBlue,
    ),
  );
}
