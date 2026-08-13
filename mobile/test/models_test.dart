# Stock Screener Flutter smoke test placeholder.
# Run after `flutter create .` and `flutter pub get`.

import 'package:flutter_test/flutter_test.dart';
import 'package:stock_screener/data/models.dart';

void main() {
  test('StockListItem parses json', () {
    final item = StockListItem.fromJson({
      'symbol': 'FPT',
      'name': 'FPT Corp',
      'overall_score': 82.5,
      'grade': 'A',
      'recommendation': 'buy',
    });
    expect(item.symbol, 'FPT');
    expect(item.overallScore, 82.5);
    expect(recoLabel('buy'), 'Mua');
  });
}
