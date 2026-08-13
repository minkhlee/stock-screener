import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:stock_screener/core/theme.dart';
import 'package:stock_screener/data/api_client.dart';
import 'package:stock_screener/data/models.dart';
import 'package:stock_screener/features/home/home_shell.dart';

final screenerProvider = FutureProvider.family<ScreenerResult, String>((ref, strategy) async {
  return ref.watch(apiClientProvider).screener(strategy);
});

class ScreenerScreen extends ConsumerWidget {
  const ScreenerScreen({super.key, required this.strategy});

  final String strategy;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final async = ref.watch(screenerProvider(strategy));
    final title = strategyLabels[strategy] ?? strategy;
    final isRoot = strategy == 'overall';

    return Scaffold(
      appBar: AppBar(
        title: Text(isRoot ? 'Cổ phiếu tốt' : 'Chiến lược: $title'),
        actions: [
          IconButton(
            tooltip: 'Đổi theme',
            onPressed: () {
              final mode = ref.read(themeModeProvider);
              ref.read(themeModeProvider.notifier).state =
                  mode == ThemeMode.dark ? ThemeMode.light : ThemeMode.dark;
            },
            icon: const Icon(Icons.brightness_6_outlined),
          ),
          IconButton(
            onPressed: () => ref.invalidate(screenerProvider(strategy)),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: async.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => _ErrorView(
          message: e.toString(),
          onRetry: () => ref.invalidate(screenerProvider(strategy)),
        ),
        data: (result) {
          if (result.items.isEmpty) {
            return const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Text(
                  'Chưa có dữ liệu chấm điểm.\nHãy chạy seed demo hoặc ingestion trên backend.',
                  textAlign: TextAlign.center,
                ),
              ),
            );
          }
          return RefreshIndicator(
            onRefresh: () async => ref.invalidate(screenerProvider(strategy)),
            child: ListView.builder(
              itemCount: result.items.length + 1,
              itemBuilder: (context, index) {
                if (index == 0) {
                  return Padding(
                    padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
                    child: Text(
                      '${result.total} mã · xếp theo điểm $title',
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                  );
                }
                return StockCard(item: result.items[index - 1]);
              },
            ),
          );
        },
      ),
    );
  }
}

class FilterState {
  FilterState({
    this.exchange,
    this.minScore,
    this.minRoe,
    this.maxPe,
    this.minDividendYield,
    this.query,
  });

  final String? exchange;
  final double? minScore;
  final double? minRoe;
  final double? maxPe;
  final double? minDividendYield;
  final String? query;

  FilterState copyWith({
    String? exchange,
    double? minScore,
    double? minRoe,
    double? maxPe,
    double? minDividendYield,
    String? query,
  }) {
    return FilterState(
      exchange: exchange ?? this.exchange,
      minScore: minScore ?? this.minScore,
      minRoe: minRoe ?? this.minRoe,
      maxPe: maxPe ?? this.maxPe,
      minDividendYield: minDividendYield ?? this.minDividendYield,
      query: query ?? this.query,
    );
  }
}

final filterStateProvider = StateProvider<FilterState>((ref) => FilterState());

final filteredStocksProvider = FutureProvider<List<StockListItem>>((ref) async {
  final f = ref.watch(filterStateProvider);
  return ref.watch(apiClientProvider).listStocks(
        q: f.query,
        exchange: f.exchange,
        minScore: f.minScore,
        minRoe: f.minRoe,
        maxPe: f.maxPe,
        minDividendYield: f.minDividendYield,
      );
});

class FilterScreen extends ConsumerStatefulWidget {
  const FilterScreen({super.key});

  @override
  ConsumerState<FilterScreen> createState() => _FilterScreenState();
}

class _FilterScreenState extends ConsumerState<FilterScreen> {
  final _roeCtrl = TextEditingController();
  final _peCtrl = TextEditingController();
  final _scoreCtrl = TextEditingController();
  final _divCtrl = TextEditingController();
  final _qCtrl = TextEditingController();
  String? _exchange;

  @override
  void dispose() {
    _roeCtrl.dispose();
    _peCtrl.dispose();
    _scoreCtrl.dispose();
    _divCtrl.dispose();
    _qCtrl.dispose();
    super.dispose();
  }

  void _apply() {
    ref.read(filterStateProvider.notifier).state = FilterState(
      exchange: _exchange,
      query: _qCtrl.text.trim().isEmpty ? null : _qCtrl.text.trim(),
      minRoe: double.tryParse(_roeCtrl.text),
      maxPe: double.tryParse(_peCtrl.text),
      minScore: double.tryParse(_scoreCtrl.text),
      minDividendYield: double.tryParse(_divCtrl.text),
    );
    ref.invalidate(filteredStocksProvider);
  }

  @override
  Widget build(BuildContext context) {
    final async = ref.watch(filteredStocksProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Bộ lọc tùy chỉnh')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              children: [
                TextField(
                  controller: _qCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Tìm mã / tên',
                    border: OutlineInputBorder(),
                    prefixIcon: Icon(Icons.search),
                  ),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String?>(
                        value: _exchange,
                        decoration: const InputDecoration(
                          labelText: 'Sàn',
                          border: OutlineInputBorder(),
                        ),
                        items: const [
                          DropdownMenuItem(value: null, child: Text('Tất cả')),
                          DropdownMenuItem(value: 'HOSE', child: Text('HOSE')),
                          DropdownMenuItem(value: 'HNX', child: Text('HNX')),
                          DropdownMenuItem(value: 'UPCOM', child: Text('UPCOM')),
                        ],
                        onChanged: (v) => setState(() => _exchange = v),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _scoreCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Điểm tối thiểu',
                          border: OutlineInputBorder(),
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: TextField(
                        controller: _roeCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'ROE tối thiểu',
                          border: OutlineInputBorder(),
                          hintText: 'vd 0.15',
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _peCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'P/E tối đa',
                          border: OutlineInputBorder(),
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: TextField(
                        controller: _divCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Cổ tức tối thiểu',
                          border: OutlineInputBorder(),
                          hintText: 'vd 0.05',
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton.icon(
                    onPressed: _apply,
                    icon: const Icon(Icons.filter_alt),
                    label: const Text('Áp dụng bộ lọc'),
                  ),
                ),
              ],
            ),
          ),
          const Divider(height: 1),
          Expanded(
            child: async.when(
              loading: () => const Center(child: CircularProgressIndicator()),
              error: (e, _) => _ErrorView(message: e.toString(), onRetry: _apply),
              data: (items) {
                if (items.isEmpty) {
                  return const Center(child: Text('Không có kết quả phù hợp'));
                }
                return ListView.builder(
                  itemCount: items.length,
                  itemBuilder: (_, i) => StockCard(item: items[i]),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _ErrorView extends StatelessWidget {
  const _ErrorView({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.cloud_off, size: 48),
            const SizedBox(height: 12),
            Text(message, textAlign: TextAlign.center),
            const SizedBox(height: 12),
            FilledButton(onPressed: onRetry, child: const Text('Thử lại')),
            const SizedBox(height: 8),
            Text(
              'Kiểm tra API_BASE_URL (mặc định 10.0.2.2:8000 cho Android emulator).',
              style: Theme.of(context).textTheme.bodySmall,
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }
}
