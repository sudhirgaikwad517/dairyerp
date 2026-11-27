import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:intl/intl.dart';

import '../models/dairy_models.dart';
import '../services/api_service.dart';
import '../theme/app_theme.dart';
import '../utils/format.dart';
import '../widgets/ui.dart';

/// Send a screenshot of a UPI / bank payment for a bill. The dairy checks it and records the payment.
/// Returns the message to show (or null if nothing was sent).
class SendPaymentProofScreen extends StatefulWidget {
  final BillItem bill;
  const SendPaymentProofScreen({super.key, required this.bill});

  @override
  State<SendPaymentProofScreen> createState() => _SendPaymentProofScreenState();
}

class _SendPaymentProofScreenState extends State<SendPaymentProofScreen> {
  final _picker = ImagePicker();
  late final TextEditingController _amount;
  final _reference = TextEditingController();
  final _note = TextEditingController();
  DateTime _paidOn = DateTime.now();
  XFile? _photo;
  Uint8List? _preview;
  bool _sending = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    final due = widget.bill.balanceDue;
    _amount = TextEditingController(text: due == due.roundToDouble() ? due.toStringAsFixed(0) : due.toStringAsFixed(2));
  }

  @override
  void dispose() {
    _amount.dispose();
    _reference.dispose();
    _note.dispose();
    super.dispose();
  }

  Future<void> _pick(ImageSource source) async {
    try {
      final photo = await _picker.pickImage(source: source, maxWidth: 1600, imageQuality: 85);
      if (photo == null) return;
      final bytes = await photo.readAsBytes();
      setState(() {
        _photo = photo;
        _preview = bytes;
        _error = null;
      });
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Could not open the camera / gallery. Check app permissions.')),
        );
      }
    }
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final picked = await showDatePicker(
      context: context,
      initialDate: _paidOn,
      firstDate: DateTime(now.year - 1),
      lastDate: now,
    );
    if (picked != null) setState(() => _paidOn = picked);
  }

  Future<void> _send() async {
    final amount = double.tryParse(_amount.text.trim()) ?? 0;
    String? problem;
    if (_photo == null) {
      problem = 'Add the payment screenshot';
    } else if (amount <= 0) {
      problem = 'Enter the amount you paid';
    }
    if (problem != null) {
      setState(() => _error = problem);
      return;
    }
    setState(() {
      _sending = true;
      _error = null;
    });
    try {
      final message = await ApiService.sendPaymentProof(
        amount: amount,
        paidOn: _paidOn,
        photo: _photo!,
        billId: widget.bill.id,
        referenceNumber: _reference.text.trim(),
        note: _note.text.trim(),
      );
      if (mounted) Navigator.pop(context, message);
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final b = widget.bill;
    return Scaffold(
      appBar: AppBar(title: const Text('Send Payment Screenshot')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          InfoBanner('Paid by UPI or bank? Send the screenshot here. The dairy will check it and add the payment '
              'to your bill. Your balance changes after that.', icon: Icons.info_outline_rounded),
          const SizedBox(height: 14),
          Card(
            child: ListTile(
              title: Text(b.periodLabel, style: const TextStyle(fontWeight: FontWeight.w800)),
              subtitle: Text(b.invoiceNumber, style: const TextStyle(fontFamily: 'monospace', fontSize: 12)),
              trailing: Text('Balance ${rupees(b.balanceDue)}',
                  style: const TextStyle(fontWeight: FontWeight.w700, color: AppTheme.alertRose)),
            ),
          ),
          const SizedBox(height: 16),
          const Text('Screenshot', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          if (_preview != null)
            Stack(
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(10),
                  child: Image.memory(_preview!, height: 260, width: double.infinity, fit: BoxFit.contain),
                ),
                Positioned(
                  right: 4,
                  top: 4,
                  child: InkWell(
                    onTap: () => setState(() {
                      _photo = null;
                      _preview = null;
                    }),
                    child: Container(
                      decoration: BoxDecoration(color: Colors.black54, borderRadius: BorderRadius.circular(6)),
                      padding: const EdgeInsets.all(2),
                      child: const Icon(Icons.close, color: Colors.white, size: 20),
                    ),
                  ),
                ),
              ],
            )
          else
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: () => _pick(ImageSource.gallery),
                    icon: const Icon(Icons.photo_library),
                    label: const Text('Gallery'),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: () => _pick(ImageSource.camera),
                    icon: const Icon(Icons.photo_camera),
                    label: const Text('Camera'),
                  ),
                ),
              ],
            ),
          const SizedBox(height: 16),
          TextField(
            controller: _amount,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[0-9.]'))],
            decoration: const InputDecoration(labelText: 'Amount paid (₹)', border: OutlineInputBorder()),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: _pickDate,
            icon: const Icon(Icons.event),
            label: Text('Paid on ${DateFormat('dd MMM yyyy').format(_paidOn)}'),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _reference,
            maxLength: 100,
            decoration: const InputDecoration(
              labelText: 'UPI ref / UTR number (optional)',
              border: OutlineInputBorder(),
            ),
          ),
          TextField(
            controller: _note,
            maxLength: 300,
            maxLines: 2,
            decoration: const InputDecoration(labelText: 'Note for the dairy (optional)', border: OutlineInputBorder()),
          ),
          if (_error != null) ...[
            const SizedBox(height: 8),
            Text(_error!, style: const TextStyle(color: AppTheme.alertRose)),
          ],
          const SizedBox(height: 16),
          ElevatedButton.icon(
            onPressed: _sending ? null : _send,
            icon: _sending
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                : const Icon(Icons.send),
            label: const Text('Send to Dairy'),
          ),
        ],
      ),
    );
  }
}

/// One sent screenshot with what the dairy did with it.
class PaymentProofTile extends StatelessWidget {
  final PaymentProofItem proof;
  const PaymentProofTile(this.proof, {super.key});

  @override
  Widget build(BuildContext context) {
    final p = proof;
    final (status, color) = p.isRecorded
        ? ('Payment recorded', AppTheme.freshGreen)
        : p.isRejected
            ? ('Not accepted', AppTheme.alertRose)
            : ('Waiting for dairy', AppTheme.warmAmber);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (p.photoIds.isNotEmpty)
              ClipRRect(
                borderRadius: BorderRadius.circular(8),
                child: Image.network(ApiService.fileUrl(p.photoIds.first).toString(),
                    width: 56, height: 76, fit: BoxFit.cover,
                    errorBuilder: (_, _, _) => const SizedBox(width: 56, height: 76, child: Icon(Icons.image_outlined))),
              ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(rupees(p.amount), style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                      ),
                      StatusChip(status, color: color),
                    ],
                  ),
                  const SizedBox(height: 2),
                  Text('Paid on ${DateFormat('dd MMM yyyy').format(p.paidOn)}'
                      '${p.billPeriod != null ? ' • ${p.billPeriod} bill' : ''}',
                      style: const TextStyle(fontSize: 12.5, color: AppTheme.textMuted)),
                  if (p.referenceNumber != null)
                    Text('Ref: ${p.referenceNumber}', style: const TextStyle(fontSize: 12.5, color: AppTheme.textMuted)),
                  if (p.isRejected && p.adminNote != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 4),
                      child: Text('Dairy: ${p.adminNote}', style: const TextStyle(fontSize: 12.5, color: AppTheme.alertRose)),
                    ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
