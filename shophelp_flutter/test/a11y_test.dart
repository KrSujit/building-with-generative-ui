import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shophelp_flutter/main.dart';
import 'package:shophelp_flutter/shophelp_client.dart';

Future<void> showSurface(WidgetTester tester, String file) async {
  final messages = jsonDecode(File(file).readAsStringSync());
  final fake = MockClient((request) async => http.Response(
      jsonEncode({'text': 'Here is the return form.', 'messages': messages}), 200));
  final client = ShopHelpClient(url: Uri.parse('http://test/chat'), httpClient: fake);
  await tester.pumpWidget(ShopHelpApp(client: client));
  await tester.enterText(find.byType(TextField), 'I want to return my shoes');
  await tester.tap(find.byTooltip('Send'));
  await tester.pumpAndSettle();
}

Future<void> report(WidgetTester tester, String name) async {
  final result = await labeledTapTargetGuideline.evaluate(tester);
  debugPrint('$name: passed=${result.passed} ${result.reason ?? ''}');
}

void main() {
  testWidgets('icon-only buttons, no labels', (tester) async {
    final semantics = tester.ensureSemantics();
    await showSurface(tester, 'test/a11y_before.json');
    await report(tester, 'before');
    expect((await labeledTapTargetGuideline.evaluate(tester)).passed, isFalse);
    semantics.dispose();
  });

  testWidgets('icon-only buttons with @accessibility labels', (tester) async {
    final semantics = tester.ensureSemantics();
    await showSurface(tester, 'test/a11y_after.json');
    expect(find.bySemanticsLabel('Edit return'), findsOneWidget);
    expect(find.bySemanticsLabel('Delete item from return'), findsOneWidget);
    expect(find.bySemanticsLabel('Blue trail running shoes'), findsOneWidget);
    await report(tester, 'after');
    semantics.dispose();
  });

  testWidgets('buttons with an icon and visible text', (tester) async {
    final semantics = tester.ensureSemantics();
    await showSurface(tester, 'test/a11y_text.json');
    await report(tester, 'text');
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    semantics.dispose();
  });
}
