import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import 'package:stock_screener/core/theme.dart';
import 'package:stock_screener/data/api_client.dart';
import 'package:stock_screener/data/models.dart';

final stockDetailProvider = FutureProvider.family<StockDetail, String>((ref, symbol) {
  return ref.watch(apiClientProvider).stockDetail(symbol);
});

final financialsProvider = FutureProvider.family<List<FinancialSeries>, String>((ref, symbol) {
  return ref.watch(apiClientProvider).financials(symbol);
});

final pricesProvider = FutureProvider.family<List<PricePoint>, String>((ref, symbol) {
  return ref.watch(apiClientProvider).prices(symbol);
});

class StockDetailScreen extends ConsumerWidget {
  const StockDetailScreen({super.key, required this.symbol});

  final String symbol;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final detailAsync = ref.watch(stockDetailProvider(symbol));
    final nf = NumberFormat.decimalPattern('vi_VN');
    final pct = NumberFormat.percentPattern('vi_VN');

    return Scaffold(
      appBar: AppBar(title: Text(symbol.toUpperCase())),
      body: detailAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text(e.toString())),
        data: (detail) {
          final overall = detail.overall;
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Text(
                detail.name ?? detail.symbol,
                style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold),
              ),
              Text('${detail.exchange ?? ''} · ${detail.industry ?? ''}'),
              const SizedBox(height: 12),
              if (overall != null) ...[
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                              decoration: BoxDecoration(
                                color: GradeColors.of(overall.grade).withOpacity(0.15),
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: Text(
                                '${overall.grade} · ${overall.totalScore.toStringAsFixed(0)}',
                                style: TextStyle(
                                  color: GradeColors.of(overall.grade),
                                  fontWeight: FontWeight.bold,
                                  fontSize: 18,
                                ),
                              ),
                            ),
                            const Spacer(),
                            Chip(label: Text(recoLabel(overall.recommendation))),
                          ],
                        ),
                        const SizedBox(height: 12),
                        _kv('Giá hiện tại', overall.currentPrice != null ? nf.format(overall.currentPrice) : '-'),
                        _kv(
                          'Giá khuyến nghị',
                          overall.fairValue != null
                              ? '${nf.format(overall.fairValueLow)} – ${nf.format(overall.fairValue)} – ${nf.format(overall.fairValueHigh)}'
                              : '-',
                        ),
                        _kv(
                          'Biên an toàn',
                          overall.marginOfSafety != null ? pct.format(overall.marginOfSafety) : '-',
                        ),
                        if (detail.recommendationSummary != null) ...[
                          const SizedBox(height: 8),
                          Text(detail.recommendationSummary!, style: Theme.of(context).textTheme.bodySmall),
                        ],
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                Text('Điểm theo chiến lược', style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 8),
                SizedBox(
                  height: 220,
                  child: _RadarChart(scores: detail.scores),
                ),
              ],
              const SizedBox(height: 12),
              Text('Chỉ số chính', style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final key in ['pe', 'pb', 'roe', 'roa', 'dividend_yield', 'debt_to_equity', 'gross_margin', 'net_margin'])
                    _MetricChip(label: key, value: detail.metrics[key] ?? detail.latestRatios[key]),
                ],
              ),
              const SizedBox(height: 16),
              Text('Doanh thu & lợi nhuận', style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 8),
              Consumer(
                builder: (context, ref, _) {
                  final fin = ref.watch(financialsProvider(symbol));
                  return fin.when(
                    loading: () => const LinearProgressIndicator(),
                    error: (e, _) => Text(e.toString()),
                    data: (series) => _FinancialBarChart(series: series),
                  );
                },
              ),
              const SizedBox(height: 16),
              Text('Giá lịch sử', style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 8),
              Consumer(
                builder: (context, ref, _) {
                  final prices = ref.watch(pricesProvider(symbol));
                  return prices.when(
                    loading: () => const LinearProgressIndicator(),
                    error: (e, _) => Text(e.toString()),
                    data: (pts) => SizedBox(height: 200, child: _PriceLineChart(points: pts)),
                  );
                },
              ),
              const SizedBox(height: 24),
              Text(
                'Disclaimer: Thông tin chỉ mang tính tham khảo, không phải lời khuyên đầu tư.',
                style: Theme.of(context).textTheme.bodySmall,
                textAlign: TextAlign.center,
              ),
            ],
          );
        },
      ),
    );
  }

  Widget _kv(String k, String v) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 2),
      child: Row(
        children: [
          Expanded(child: Text(k)),
          Flexible(child: Text(v, textAlign: TextAlign.right, style: const TextStyle(fontWeight: FontWeight.w600))),
        ],
      ),
    );
  }
}

class _MetricChip extends StatelessWidget {
  const _MetricChip({required this.label, required this.value});

  final String label;
  final double? value;

  @override
  Widget build(BuildContext context) {
    String display;
    if (value == null) {
      display = '-';
    } else if (label.contains('margin') || label.contains('roe') || label.contains('roa') || label.contains('yield') || label.contains('debt')) {
      display = '${(value! * (value!.abs() <= 1.5 ? 100 : 1)).toStringAsFixed(1)}${value!.abs() <= 1.5 ? '%' : ''}';
    } else {
      display = value!.toStringAsFixed(2);
    }
    return Chip(
      label: Text('${label.toUpperCase()}: $display'),
    );
  }
}

class _RadarChart extends StatelessWidget {
  const _RadarChart({required this.scores});

  final List<ScoreSummary> scores;

  @override
  Widget build(BuildContext context) {
    final keys = ['value', 'growth', 'dividend', 'quality'];
    final map = {for (final s in scores) s.strategy: s.totalScore};
    final values = keys.map((k) => map[k] ?? 0.0).toList();
    return RadarChart(
      RadarChartData(
        dataSets: [
          RadarDataSet(
            dataEntries: values.map((v) => RadarEntry(value: v)).toList(),
            fillColor: Theme.of(context).colorScheme.primary.withOpacity(0.25),
            borderColor: Theme.of(context).colorScheme.primary,
            entryRadius: 3,
          ),
        ],
        radarBackgroundColor: Colors.transparent,
        borderData: FlBorderData(show: false),
        radarBorderData: const BorderSide(color: Colors.transparent),
        titleTextStyle: Theme.of(context).textTheme.labelMedium,
        getTitle: (index, _) {
          final labels = ['Giá trị', 'Tăng trưởng', 'Cổ tức', 'Chất lượng'];
          return RadarChartTitle(text: labels[index % labels.length]);
        },
        tickCount: 4,
        ticksTextStyle: const TextStyle(fontSize: 0),
        tickBorderData: const BorderSide(color: Colors.black12),
        gridBorderData: BorderSide(color: Colors.grey.withOpacity(0.3)),
      ),
    );
  }
}

class _FinancialBarChart extends StatelessWidget {
  const _FinancialBarChart({required this.series});

  final List<FinancialSeries> series;

  @override
  Widget build(BuildContext context) {
    FinancialSeries? revenue;
    FinancialSeries? profit;
    for (final s in series) {
      if (s.itemKey == 'revenue') revenue = s;
      if (s.itemKey == 'net_profit') profit = s;
    }
    if (revenue == null || revenue.points.isEmpty) {
      return const Text('Chưa có dữ liệu BCTC');
    }
    final periods = revenue.points.map((p) => p.period).toList();
    final profitMap = {for (final p in profit?.points ?? []) p.period: p.value};

    return SizedBox(
      height: 220,
      child: BarChart(
        BarChartData(
          barGroups: [
            for (var i = 0; i < periods.length; i++)
              BarChartGroupData(
                x: i,
                barRods: [
                  BarChartRodData(
                    toY: ((revenue.points[i].value ?? 0) / 1e9).abs(),
                    color: Theme.of(context).colorScheme.primary,
                    width: 8,
                  ),
                  BarChartRodData(
                    toY: ((profitMap[periods[i]] ?? 0) / 1e9).abs(),
                    color: Theme.of(context).colorScheme.tertiary,
                    width: 8,
                  ),
                ],
              ),
          ],
          titlesData: FlTitlesData(
            bottomTitles: AxisTitles(
              sideTitles: SideTitles(
                showTitles: true,
                getTitlesWidget: (v, _) {
                  final i = v.toInt();
                  if (i < 0 || i >= periods.length) return const SizedBox.shrink();
                  return Text(periods[i], style: const TextStyle(fontSize: 10));
                },
              ),
            ),
            leftTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
            topTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
            rightTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
          ),
          borderData: FlBorderData(show: false),
          gridData: const FlGridData(show: false),
        ),
      ),
    );
  }
}

class _PriceLineChart extends StatelessWidget {
  const _PriceLineChart({required this.points});

  final List<PricePoint> points;

  @override
  Widget build(BuildContext context) {
    final valid = points.where((p) => p.close != null).toList();
    if (valid.isEmpty) return const Text('Chưa có dữ liệu giá');
    return LineChart(
      LineChartData(
        lineBarsData: [
          LineChartBarData(
            spots: [
              for (var i = 0; i < valid.length; i++) FlSpot(i.toDouble(), valid[i].close!),
            ],
            isCurved: true,
            color: Theme.of(context).colorScheme.primary,
            barWidth: 2,
            dotData: const FlDotData(show: false),
          ),
        ],
        titlesData: const FlTitlesData(show: false),
        borderData: FlBorderData(show: false),
        gridData: const FlGridData(show: false),
      ),
    );
  }
}
