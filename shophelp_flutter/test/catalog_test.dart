import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shophelp_flutter/main.dart';
import 'package:shophelp_flutter/shophelp_client.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  testWidgets('draws ShopHelp components and sends the rating', (tester) async {
    final messages = jsonDecode(File('test/canned.json').readAsStringSync());
    final sent = <Map<String, dynamic>>[];
    final fake = MockClient((request) async {
      sent.add(jsonDecode(request.body) as Map<String, dynamic>);
      final reply = sent.length == 1
          ? {'text': 'Here it is.', 'messages': messages}
          : {'text': 'Thanks!', 'messages': []};
      return http.Response(jsonEncode(reply), 200);
    });
    final client = ShopHelpClient(url: Uri.parse('http://test/chat'), httpClient: fake);

    await tester.pumpWidget(ShopHelpApp(client: client));
    await tester.enterText(find.byType(TextField), 'Where is A1042?');
    await tester.tap(find.byTooltip('Send'));
    await tester.pumpAndSettle();

    expect(find.text('Out for delivery'), findsOneWidget);
    await tester.tap(find.byTooltip('4 stars'));
    await tester.pumpAndSettle();

    final action = sent[1]['message']['action'] as Map<String, dynamic>;
    expect(action['name'], 'rate_delivery');
    expect(action['context'], {'stars': 4});
  });
}
