import 'package:dinner_planner/catalog.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('scaleAmount follows the number of people, rounded like a cook', () {
    expect(scaleAmount(400, 4, 6), 600);
    expect(scaleAmount(250, 4, 6), 380);     // 375, to the nearest 10
    expect(scaleAmount(2, 4, 6), 3);
    expect(scaleAmount(1, 4, 6), 1.5);
    expect(scaleAmount(18, 4, 6), 27);
    expect(scaleAmount(400, 4, null), 400);  // nothing to scale by
  });
}
