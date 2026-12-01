import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../models/dairy_models.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';
import '../widgets/ui.dart';
import 'error_view.dart';

/// The customer's own delivery places (e.g. one brand, several shops). The customer adds, changes or
/// removes them; when ordering they choose how much of each product goes to each place.
class DeliveryPlacesScreen extends StatefulWidget {
  const DeliveryPlacesScreen({super.key});

  @override
  State<DeliveryPlacesScreen> createState() => _DeliveryPlacesScreenState();
}

class _DeliveryPlacesScreenState extends State<DeliveryPlacesScreen> {
  List<DeliveryPlace>? _places;
  String? _error;
  bool _changed = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _error = null);
    try {
      final places = await ApiService.getDeliveryPlaces();
      if (mounted) setState(() => _places = places);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    }
  }

  void _snack(String text, {bool error = false}) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(text), backgroundColor: error ? AppTheme.alertRose : AppTheme.freshGreen),
    );
  }

  Future<void> _edit([DeliveryPlace? place]) async {
    final saved = await showDialog<DeliveryPlace>(context: context, builder: (_) => _PlaceDialog(place: place));
    if (saved == null || !mounted) return;
    _changed = true;
    _snack(place == null ? '${saved.name} added' : '${saved.name} saved');
    _load();
  }

  Future<void> _remove(DeliveryPlace place) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Remove ${place.name}?'),
        content: const Text('Milk can no longer be ordered for this place. Past deliveries and bills stay as they are.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: TextButton.styleFrom(foregroundColor: AppTheme.alertRose),
            child: const Text('Remove'),
          ),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    try {
      await ApiService.removeDeliveryPlace(place.id);
      _changed = true;
      if (!mounted) return;
      _snack('${place.name} removed');
      _load();
    } on ApiException catch (e) {
      if (mounted) _snack(e.message, error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final places = _places;
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) Navigator.pop(context, _changed);
      },
      child: Scaffold(
        appBar: AppBar(title: const Text('Delivery Places')),
        floatingActionButton: places == null
            ? null
            : FloatingActionButton.extended(
                onPressed: () => _edit(),
                icon: const Icon(Icons.add_location_alt_outlined),
                label: const Text('Add Place'),
              ),
        body: places == null
            ? (_error != null
                ? ErrorView(message: _error!, onRetry: _load)
                : const Center(child: CircularProgressIndicator()))
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView(
                  physics: const AlwaysScrollableScrollPhysics(),
                  padding: const EdgeInsets.fromLTRB(16, 16, 16, 96),
                  children: [
                    InfoBanner(
                      places.isEmpty
                          ? 'Milk goes to your delivery address. If you need milk at more than one place '
                              '(for example two shops), add each place here. Then, when ordering, you choose '
                              'how much of each product goes to each place.'
                          : 'When ordering, you choose how much of each product goes to each place. '
                              'The dairy plans the delivery boy for each place.',
                      icon: Icons.location_on_outlined,
                    ),
                    const SizedBox(height: 16),
                    if (places.isEmpty)
                      const Padding(
                        padding: EdgeInsets.symmetric(vertical: 32),
                        child: Text('No delivery places yet', textAlign: TextAlign.center, style: TextStyle(color: AppTheme.textMuted)),
                      ),
                    ...places.map((p) => Card(
                          margin: const EdgeInsets.only(bottom: 10),
                          child: ListTile(
                            contentPadding: const EdgeInsets.fromLTRB(16, 8, 4, 8),
                            leading: const CircleAvatar(
                              backgroundColor: AppTheme.primaryBlue,
                              child: Icon(Icons.storefront_outlined, color: Colors.white),
                            ),
                            title: Text(p.name, style: const TextStyle(fontWeight: FontWeight.w700)),
                            subtitle: Text(
                              [p.address, [p.contactPerson, p.phone].where((x) => x.isNotEmpty).join(' • ')]
                                  .where((x) => x.isNotEmpty)
                                  .join('\n'),
                            ),
                            isThreeLine: p.contactPerson.isNotEmpty || p.phone.isNotEmpty,
                            trailing: PopupMenuButton<String>(
                              onSelected: (v) => v == 'edit' ? _edit(p) : _remove(p),
                              itemBuilder: (_) => const [
                                PopupMenuItem(value: 'edit', child: Text('Edit')),
                                PopupMenuItem(value: 'remove', child: Text('Remove')),
                              ],
                            ),
                            onTap: () => _edit(p),
                          ),
                        )),
                  ],
                ),
              ),
      ),
    );
  }
}

class _PlaceDialog extends StatefulWidget {
  final DeliveryPlace? place;

  const _PlaceDialog({this.place});

  @override
  State<_PlaceDialog> createState() => _PlaceDialogState();
}

class _PlaceDialogState extends State<_PlaceDialog> {
  late final _name = TextEditingController(text: widget.place?.name ?? '');
  late final _address = TextEditingController(text: widget.place?.address ?? '');
  late final _contact = TextEditingController(text: widget.place?.contactPerson ?? '');
  late final _phone = TextEditingController(text: widget.place?.phone ?? '');
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _name.dispose();
    _address.dispose();
    _contact.dispose();
    _phone.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final name = _name.text.trim();
    final address = _address.text.trim();
    String? problem;
    if (name.length < 2) {
      problem = 'Enter the place name';
    } else if (address.length < 5) {
      problem = 'Enter the full address';
    } else if (_phone.text.trim().isNotEmpty && _phone.text.trim().length < 10) {
      problem = 'Enter a 10 digit phone number';
    }
    if (problem != null) {
      setState(() => _error = problem);
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      final saved = await ApiService.saveDeliveryPlace(
        id: widget.place?.id,
        name: name,
        address: address,
        contactPerson: _contact.text.trim(),
        phone: _phone.text.trim(),
      );
      if (mounted) Navigator.pop(context, saved);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(widget.place == null ? 'Add Delivery Place' : 'Edit ${widget.place!.name}'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: _name,
              maxLength: 100,
              textCapitalization: TextCapitalization.words,
              decoration: const InputDecoration(
                labelText: 'Place name *',
                hintText: 'e.g. Kandivali shop',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 8),
            TextField(
              controller: _address,
              maxLines: 3,
              maxLength: 500,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(labelText: 'Full address *', border: OutlineInputBorder()),
            ),
            const SizedBox(height: 8),
            TextField(
              controller: _contact,
              maxLength: 100,
              textCapitalization: TextCapitalization.words,
              decoration: const InputDecoration(labelText: 'Contact person (optional)', border: OutlineInputBorder()),
            ),
            const SizedBox(height: 8),
            TextField(
              controller: _phone,
              keyboardType: TextInputType.phone,
              maxLength: 13,
              inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[0-9+]'))],
              decoration: const InputDecoration(labelText: 'Phone at this place (optional)', border: OutlineInputBorder()),
            ),
            if (_error != null)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(_error!, style: const TextStyle(color: AppTheme.alertRose)),
              ),
          ],
        ),
      ),
      actions: [
        TextButton(onPressed: _saving ? null : () => Navigator.pop(context), child: const Text('Cancel')),
        ElevatedButton(
          onPressed: _saving ? null : _save,
          child: _saving
              ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
              : const Text('Save'),
        ),
      ],
    );
  }
}
