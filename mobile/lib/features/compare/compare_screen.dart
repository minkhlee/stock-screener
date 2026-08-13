import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:stock_screener/data/api_client.dart';
import 'package:stock_screener/data/models.dart';

class CompareScreen extends ConsumerStatefulWidget {
  const CompareScreen({super.key});

  @override
  ConsumerState<CompareScreen> createState() => _CompareScreenState();
}

class _CompareScreenState extends ConsumerState<CompareScreen> {
  final _ctrl = TextEditingController(text: 'FPT,VNM,VCB');
  List<CompareItem>? _items;
  String? _error;
  bool _loading = false;

  Future<void> _run() async {
    final symbols = _ctrl.text
        .split(RegExp(r'[,\s]+'))
        .map((e) => e.trim().toUpperCase())
        .where((e) => e.isNotEmpty)
        .toList();
    if (symbols.length < 2) {
      setState(() => _error = 'Nhập ít nhất 2 mã cổ phiếu');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final items = await ref.read(apiClientProvider).compare(symbols);
      setState(() => _items = items);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      setState(() => _loading = false);
    }
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('So sánh cổ phiếu')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            TextField(
              controller: _ctrl,
              decoration: const InputDecoration(
                labelText: 'Danh sách mã (cách nhau bởi dấu phẩy)',
                border: OutlineInputBorder(),
                hintText: 'FPT, VNM, VCB',
              ),
            ),
            const SizedBox(height: 12),
            SizedBox(
              width: double.infinity,
              child: FilledButton(
                onPressed: _loading ? null : _run,
                child: _loading
                    ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Text('So sánh'),
              ),
            ),
            if (_error != null) ...[
              const SizedBox(height: 8),
              Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
            ],
            const SizedBox(height: 16),
            Expanded(
              child: _items == null
                  ? const Center(child: Text('Nhập mã và nhấn So sánh'))
                  : SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: SingleChildScrollView(
                        child: DataTable(
                          columns: [
                            const DataColumn(label: Text('Chỉ tiêu')),
                            for (final item in _items!) DataColumn(label: Text(item.symbol)),
                          ],
                          rows: [
                            _row('Tên', _items!.map((e) => e.name ?? '-').toList()),
                            _row(
                              'Điểm tổng',
                              _items!
                                  .map((e) => (e.scores['overall'] ?? 0).toStringAsFixed(0))
                                  .toList(),
                            ),
                            for (final key in ['pe', 'pb', 'roe', 'dividend_yield', 'net_margin', 'debt_to_equity'])
                              _row(
                                key.toUpperCase(),
                                _items!.map((e) {
                                  final v = e.metrics[key];
                                  if (v == null) return '-';
                                  if (v is num) return (v as num).toStringAsFixed(2);
                                  return v.toString();
                                }).toList(),
                              ),
                          ],
                        ),
                      ),
                    ),
            ),
          ],
        ),
      ),
    );
  }

  DataRow _row(String label, List<String> values) {
    return DataRow(
      cells: [
        DataCell(Text(label, style: const TextStyle(fontWeight: FontWeight.w600))),
        for (final v in values) DataCell(Text(v)),
      ],
    );
  }
}
