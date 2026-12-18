import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shophelp_flutter/main.dart';
import 'package:shophelp_flutter/shophelp_client.dart';

const card = {
  'version': '1.0',
  'createSurface': {
    'surfaceId': 'order_A1042',
    'catalogId':
        'https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json',
    'components': [
      {'id': 'root', 'component': 'Card', 'child': 'body'},
      {'id': 'body', 'component': 'Column', 'children': ['status', 'track']},
      {'id': 'status', 'component': 'Text', 'text': {'@path': '/order/status'}},
      {
        'id': 'track', 'component': 'Button', 'variant': 'primary',
        'child': 'track_label',
        'action': {
          'event': {'name': 'track_order', 'context': {'orderId': 'A1042'}},
        },
      },
      {'id': 'track_label', 'component': 'Text', 'text': 'Track parcel'},
    ],
    'dataModel': {'order': {'status': 'Shipped'}},
  },
};

void main() {
  testWidgets('draws the agent card and sends the action back', (tester) async {
    final sent = <Map<String, dynamic>>[];
    final fake = MockClient((request) async {
      sent.add(jsonDecode(request.body) as Map<String, dynamic>);
      final reply = sent.length == 1
          ? {'text': 'Here it is.', 'messages': [card]}
          : {'text': 'Tracking.', 'messages': []};
      return http.Response(jsonEncode(reply), 200);
    });
    final client = ShopHelpClient(
        url: Uri.parse('http://test/chat'), httpClient: fake);

    await tester.pumpWidget(ShopHelpApp(client: client));
    await tester.enterText(find.byType(TextField), 'Where is A1042?');
    await tester.tap(find.byTooltip('Send'));
    await tester.pumpAndSettle();

    expect(find.text('Shipped'), findsOneWidget);
    await tester.tap(find.text('Track parcel'));
    await tester.pumpAndSettle();

    final action = sent[1]['message']['action'] as Map<String, dynamic>;
    expect(action['name'], 'track_order');
    expect(action['context'], {'orderId': 'A1042'});
  });
}
