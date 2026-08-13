import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:stock_screener/core/config.dart';
import 'package:stock_screener/data/models.dart';

final dioProvider = Provider<Dio>((ref) {
  return Dio(
    BaseOptions(
      baseUrl: ApiConfig.baseUrl,
      connectTimeout: const Duration(seconds: 15),
      receiveTimeout: const Duration(seconds: 30),
      headers: {'Accept': 'application/json'},
    ),
  );
});

final apiClientProvider = Provider<ApiClient>((ref) {
  return ApiClient(ref.watch(dioProvider));
});

class ApiClient {
  ApiClient(this._dio);

  final Dio _dio;

  Future<ScreenerResult> screener(
    String strategy, {
    String? exchange,
    String? industry,
    double? minScore,
    double? minRoe,
    double? maxPe,
    double? minDividendYield,
    int limit = 50,
  }) async {
    final resp = await _dio.get(
      '/screener/$strategy',
      queryParameters: {
        if (exchange != null && exchange.isNotEmpty) 'exchange': exchange,
        if (industry != null && industry.isNotEmpty) 'industry': industry,
        if (minScore != null) 'min_score': minScore,
        if (minRoe != null) 'min_roe': minRoe,
        if (maxPe != null) 'max_pe': maxPe,
        if (minDividendYield != null) 'min_dividend_yield': minDividendYield,
        'limit': limit,
      },
    );
    return ScreenerResult.fromJson(resp.data as Map<String, dynamic>);
  }

  Future<List<StockListItem>> listStocks({
    String? q,
    String? exchange,
    double? minScore,
    double? minRoe,
    double? maxPe,
    double? minDividendYield,
  }) async {
    final resp = await _dio.get(
      '/stocks',
      queryParameters: {
        if (q != null && q.isNotEmpty) 'q': q,
        if (exchange != null && exchange.isNotEmpty) 'exchange': exchange,
        if (minScore != null) 'min_score': minScore,
        if (minRoe != null) 'min_roe': minRoe,
        if (maxPe != null) 'max_pe': maxPe,
        if (minDividendYield != null) 'min_dividend_yield': minDividendYield,
        'limit': 100,
      },
    );
    return (resp.data as List<dynamic>)
        .map((e) => StockListItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<StockDetail> stockDetail(String symbol) async {
    final resp = await _dio.get('/stocks/$symbol');
    return StockDetail.fromJson(resp.data as Map<String, dynamic>);
  }

  Future<List<FinancialSeries>> financials(String symbol, {String periodType = 'year'}) async {
    final resp = await _dio.get(
      '/stocks/$symbol/financials',
      queryParameters: {'period_type': periodType},
    );
    final series = (resp.data['series'] as List<dynamic>);
    return series.map((e) => FinancialSeries.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<List<PricePoint>> prices(String symbol) async {
    final resp = await _dio.get('/stocks/$symbol/prices');
    return (resp.data['prices'] as List<dynamic>)
        .map((e) => PricePoint.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<List<CompareItem>> compare(List<String> symbols) async {
    final resp = await _dio.post('/compare', data: {'symbols': symbols});
    return (resp.data['items'] as List<dynamic>)
        .map((e) => CompareItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }
}
