// The connection between the Flutter app and the ShopHelp agent (Chapter 19).
import 'dart:convert';

import 'package:a2ui_core/a2ui_core.dart';
import 'package:a2ui_flutter/a2ui_flutter.dart';
import 'package:a2ui_flutter/basic_catalog.dart';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'shophelp_catalog.dart';
import 'package:uuid/uuid.dart';

/// One line of the chat.
typedef ChatLine = ({bool fromUser, String text});

class ShopHelpClient {
  ShopHelpClient({required this.url, http.Client? httpClient})
      : _http = httpClient ?? http.Client() {
    processor = MessageProcessor<ComponentImplementation>(
      catalogs: [basicCatalog(), shopHelpCatalog],
      // Actions and errors alike go to the agent, one message at a time.
      outboundListener: (message) => _post({'message': message.toJson()}),
      unifiedOutbound: true,
    );
    processor.model.onSurfaceCreated.subscribe((surface) {
      surfaces.value = [...surfaces.value, surface];
    });
    processor.model.onSurfaceDeleted.subscribe((id) {
      surfaces.value = [
        for (final surface in surfaces.value)
          if (surface.id != id) surface,
      ];
    });
  }

  final Uri url;
  final http.Client _http;
  final String _session = const Uuid().v4();
  late final MessageProcessor<ComponentImplementation> processor;

  final lines = ValueNotifier<List<ChatLine>>(const []);
  final surfaces =
      ValueNotifier<List<SurfaceModel<ComponentImplementation>>>(const []);

  /// Sends what the user typed.
  Future<void> say(String text) async {
    lines.value = [...lines.value, (fromUser: true, text: text)];
    await _post({'text': text});
  }

  Future<void> _post(Map<String, Object?> body) async {
    final metadata = {
      'a2uiRendererCapabilities': processor
          .getRendererCapabilities(
              CapabilitiesOptions(versions: [A2uiProtocolVersion.v1_0]))
          .toJson(),
      'a2uiRendererDataModel': ?processor.getRendererDataModel(),
    };
    final response = await _http.post(
      url,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'session': _session, ...body, 'metadata': metadata}),
    );
    final reply = jsonDecode(response.body) as Map<String, Object?>;
    final text = reply['text'] as String? ?? '';
    if (text.isNotEmpty) {
      lines.value = [...lines.value, (fromUser: false, text: text)];
    }
    try {
      processor.processMessages(reply['messages']);
    } on A2uiError catch (error) {
      debugPrint('A2UI error ${error.code}: ${error.message}');
    }
  }

  void dispose() {
    processor.dispose();
    _http.close();
  }
}
