class StockListItem {
  StockListItem({
    required this.symbol,
    this.name,
    this.exchange,
    this.industry,
    this.currentPrice,
    this.pe,
    this.pb,
    this.roe,
    this.dividendYield,
    this.overallScore,
    this.grade,
    this.recommendation,
    this.fairValue,
    this.marginOfSafety,
  });

  final String symbol;
  final String? name;
  final String? exchange;
  final String? industry;
  final double? currentPrice;
  final double? pe;
  final double? pb;
  final double? roe;
  final double? dividendYield;
  final double? overallScore;
  final String? grade;
  final String? recommendation;
  final double? fairValue;
  final double? marginOfSafety;

  factory StockListItem.fromJson(Map<String, dynamic> json) {
    return StockListItem(
      symbol: json['symbol'] as String,
      name: json['name'] as String?,
      exchange: json['exchange'] as String?,
      industry: json['industry'] as String?,
      currentPrice: (json['current_price'] as num?)?.toDouble(),
      pe: (json['pe'] as num?)?.toDouble(),
      pb: (json['pb'] as num?)?.toDouble(),
      roe: (json['roe'] as num?)?.toDouble(),
      dividendYield: (json['dividend_yield'] as num?)?.toDouble(),
      overallScore: (json['overall_score'] as num?)?.toDouble(),
      grade: json['grade'] as String?,
      recommendation: json['recommendation'] as String?,
      fairValue: (json['fair_value'] as num?)?.toDouble(),
      marginOfSafety: (json['margin_of_safety'] as num?)?.toDouble(),
    );
  }
}

class ScoreSummary {
  ScoreSummary({
    required this.strategy,
    required this.totalScore,
    required this.grade,
    this.recommendation,
    this.fairValue,
    this.fairValueLow,
    this.fairValueHigh,
    this.currentPrice,
    this.marginOfSafety,
    this.componentScores,
  });

  final String strategy;
  final double totalScore;
  final String grade;
  final String? recommendation;
  final double? fairValue;
  final double? fairValueLow;
  final double? fairValueHigh;
  final double? currentPrice;
  final double? marginOfSafety;
  final Map<String, double>? componentScores;

  factory ScoreSummary.fromJson(Map<String, dynamic> json) {
    final comps = json['component_scores'];
    Map<String, double>? parsed;
    if (comps is Map) {
      parsed = comps.map((k, v) => MapEntry(k.toString(), (v as num).toDouble()));
    }
    return ScoreSummary(
      strategy: json['strategy'] as String,
      totalScore: (json['total_score'] as num).toDouble(),
      grade: json['grade'] as String,
      recommendation: json['recommendation'] as String?,
      fairValue: (json['fair_value'] as num?)?.toDouble(),
      fairValueLow: (json['fair_value_low'] as num?)?.toDouble(),
      fairValueHigh: (json['fair_value_high'] as num?)?.toDouble(),
      currentPrice: (json['current_price'] as num?)?.toDouble(),
      marginOfSafety: (json['margin_of_safety'] as num?)?.toDouble(),
      componentScores: parsed,
    );
  }
}

class StockDetail {
  StockDetail({
    required this.symbol,
    this.name,
    this.exchange,
    this.industry,
    required this.scores,
    required this.metrics,
    required this.latestRatios,
    this.recommendationSummary,
  });

  final String symbol;
  final String? name;
  final String? exchange;
  final String? industry;
  final List<ScoreSummary> scores;
  final Map<String, double?> metrics;
  final Map<String, double?> latestRatios;
  final String? recommendationSummary;

  factory StockDetail.fromJson(Map<String, dynamic> json) {
    final company = json['company'] as Map<String, dynamic>;
    final scores = (json['scores'] as List<dynamic>)
        .map((e) => ScoreSummary.fromJson(e as Map<String, dynamic>))
        .toList();
    Map<String, double?> parseMap(dynamic raw) {
      if (raw is! Map) return {};
      return raw.map((k, v) => MapEntry(k.toString(), (v as num?)?.toDouble()));
    }

    return StockDetail(
      symbol: company['symbol'] as String,
      name: company['name'] as String?,
      exchange: company['exchange'] as String?,
      industry: company['industry'] as String?,
      scores: scores,
      metrics: parseMap(json['metrics']),
      latestRatios: parseMap(json['latest_ratios']),
      recommendationSummary: json['recommendation_summary'] as String?,
    );
  }

  ScoreSummary? get overall {
    for (final s in scores) {
      if (s.strategy == 'overall') return s;
    }
    return null;
  }
}

class FinancialSeries {
  FinancialSeries({required this.itemKey, this.itemLabel, required this.points});

  final String itemKey;
  final String? itemLabel;
  final List<({String period, double? value})> points;

  factory FinancialSeries.fromJson(Map<String, dynamic> json) {
    final points = (json['points'] as List<dynamic>)
        .map((e) {
          final m = e as Map<String, dynamic>;
          return (period: m['period'] as String, value: (m['value'] as num?)?.toDouble());
        })
        .toList();
    return FinancialSeries(
      itemKey: json['item_key'] as String,
      itemLabel: json['item_label'] as String?,
      points: points,
    );
  }
}

class PricePoint {
  PricePoint({required this.tradeDate, this.close});

  final DateTime tradeDate;
  final double? close;

  factory PricePoint.fromJson(Map<String, dynamic> json) {
    return PricePoint(
      tradeDate: DateTime.parse(json['trade_date'] as String),
      close: (json['close'] as num?)?.toDouble(),
    );
  }
}

class CompareItem {
  CompareItem({
    required this.symbol,
    this.name,
    required this.metrics,
    required this.scores,
  });

  final String symbol;
  final String? name;
  final Map<String, dynamic> metrics;
  final Map<String, double> scores;

  factory CompareItem.fromJson(Map<String, dynamic> json) {
    final scoresRaw = json['scores'] as Map<String, dynamic>? ?? {};
    return CompareItem(
      symbol: json['symbol'] as String,
      name: json['name'] as String?,
      metrics: Map<String, dynamic>.from(json['metrics'] as Map? ?? {}),
      scores: scoresRaw.map((k, v) => MapEntry(k, (v as num).toDouble())),
    );
  }
}

class ScreenerResult {
  ScreenerResult({required this.strategy, required this.items, required this.total});

  final String strategy;
  final List<StockListItem> items;
  final int total;

  factory ScreenerResult.fromJson(Map<String, dynamic> json) {
    return ScreenerResult(
      strategy: json['strategy'] as String,
      total: json['total'] as int? ?? 0,
      items: (json['items'] as List<dynamic>)
          .map((e) => StockListItem.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

const strategyLabels = {
  'overall': 'Tổng hợp',
  'value': 'Giá trị',
  'growth': 'Tăng trưởng',
  'dividend': 'Cổ tức',
  'quality': 'Chất lượng',
};

String recoLabel(String? reco) {
  switch (reco) {
    case 'buy':
      return 'Mua';
    case 'avoid':
      return 'Tránh';
    case 'hold':
      return 'Theo dõi';
    default:
      return reco ?? '-';
  }
}
