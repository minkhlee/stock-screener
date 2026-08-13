import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import 'package:stock_screener/core/theme.dart';
import 'package:stock_screener/data/models.dart';

class HomeShell extends ConsumerWidget {
  const HomeShell({super.key, required this.navigationShell});

  final StatefulNavigationShell navigationShell;

  void _onTap(int index) {
    navigationShell.goBranch(index, initialLocation: index == navigationShell.currentIndex);
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      body: navigationShell,
      bottomNavigationBar: NavigationBar(
        selectedIndex: navigationShell.currentIndex,
        onDestinationSelected: _onTap,
        destinations: const [
          NavigationDestination(icon: Icon(Icons.star_outline), selectedIcon: Icon(Icons.star), label: 'Top'),
          NavigationDestination(icon: Icon(Icons.insights_outlined), selectedIcon: Icon(Icons.insights), label: 'Chiến lược'),
          NavigationDestination(icon: Icon(Icons.filter_alt_outlined), selectedIcon: Icon(Icons.filter_alt), label: 'Bộ lọc'),
          NavigationDestination(icon: Icon(Icons.compare_arrows), selectedIcon: Icon(Icons.compare_arrows), label: 'So sánh'),
        ],
      ),
    );
  }
}

class StrategiesTab extends StatelessWidget {
  const StrategiesTab({super.key});

  @override
  Widget build(BuildContext context) {
    final items = [
      ('value', 'Giá trị', 'P/E, P/B thấp, ROE cao, nợ thấp', Icons.savings_outlined),
      ('growth', 'Tăng trưởng', 'CAGR doanh thu/LN, biên lợi nhuận', Icons.trending_up),
      ('dividend', 'Cổ tức', 'Tỷ suất cổ tức ổn định', Icons.payments_outlined),
      ('quality', 'Chất lượng', 'ROE, ROA, EPS, dòng tiền', Icons.verified_outlined),
    ];
    return Scaffold(
      appBar: AppBar(title: const Text('Chiến lược đầu tư')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          for (final item in items)
            Card(
              margin: const EdgeInsets.only(bottom: 12),
              child: ListTile(
                leading: CircleAvatar(child: Icon(item.$4)),
                title: Text(item.$2),
                subtitle: Text(item.$3),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => context.push('/screener/${item.$1}'),
              ),
            ),
          const SizedBox(height: 8),
          Text(
            'Thông tin chỉ mang tính tham khảo, không phải khuyến nghị đầu tư.',
            style: Theme.of(context).textTheme.bodySmall,
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }
}

class StockCard extends StatelessWidget {
  const StockCard({super.key, required this.item, this.onTap});

  final StockListItem item;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final nf = NumberFormat.decimalPattern('vi_VN');
    final score = item.overallScore;
    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTap ?? () => context.push('/stock/${item.symbol}'),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              Container(
                width: 48,
                height: 48,
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  color: GradeColors.of(item.grade).withOpacity(0.15),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  item.grade ?? '-',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    color: GradeColors.of(item.grade),
                    fontSize: 18,
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Text(item.symbol, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
                        const SizedBox(width: 8),
                        if (item.exchange != null)
                          Chip(
                            label: Text(item.exchange!, style: const TextStyle(fontSize: 11)),
                            visualDensity: VisualDensity.compact,
                            padding: EdgeInsets.zero,
                          ),
                      ],
                    ),
                    Text(
                      item.name ?? '',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      [
                        if (item.currentPrice != null) 'Giá: ${nf.format(item.currentPrice)}',
                        if (item.fairValue != null) 'KN: ${nf.format(item.fairValue)}',
                        if (item.recommendation != null) recoLabel(item.recommendation),
                      ].join(' · '),
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Text(
                    score != null ? score.toStringAsFixed(0) : '-',
                    style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 20),
                  ),
                  Text('điểm', style: Theme.of(context).textTheme.labelSmall),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
