// The connection between the Flutter app and the Dinner Planner server.
//
// The web client reads the reply as a stream of events; this client asks for
// the whole reply at once ("Accept: application/json"), which is simpler and
// works the same on the web, Android and iOS.
import 'dart:convert';

import 'package:a2ui_core/a2ui_core.dart';
import 'package:a2ui_flutter/a2ui_flutter.dart';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:uuid/uuid.dart';

import 'catalog.dart';

/// One entry in the conversation: a line of text, or a surface by id.
typedef Entry = ({bool fromUser, String? text, String? surfaceId});

/// The workspace surface: shown in the plan sheet, not in the conversation.
const workspace = 'plan';

class PlannerClient {
  PlannerClient({required this.server, http.Client? httpClient})
      : _http = httpClient ?? http.Client();

  final Uri server;
  final http.Client _http;
  final String _session = const Uuid().v4();
  late final MessageProcessor<ComponentImplementation> processor;

  final entries = ValueNotifier<List<Entry>>(const []);
  final plan = ValueNotifier<SurfaceModel<ComponentImplementation>?>(null);
  final busy = ValueNotifier<bool>(false);

  /// Fetches the catalog document and builds the processor from it.
  Future<void> start() async {
    final response = await _http.get(server.resolve('/api/catalog'));
    final document = jsonDecode(response.body) as Map<String, Object?>;
    processor = MessageProcessor<ComponentImplementation>(
      catalogs: [dinnerCatalog(document)],
      // Actions and errors alike go to the agent, one message at a time.
      outboundListener: (message) => _post({'message': message.toJson()}),
      unifiedOutbound: true,
    );
    processor.model.onSurfaceCreated.subscribe((surface) {
      if (surface.id == workspace) {
        plan.value = surface;
      } else {
        _add((fromUser: false, text: null, surfaceId: surface.id));
      }
    });
    processor.model.onSurfaceDeleted.subscribe((id) {
      if (id == workspace) plan.value = null;
      entries.value = [
        for (final e in entries.value)
          if (e.surfaceId != id) e,
      ];
    });
  }

  SurfaceModel<ComponentImplementation>? surface(String id) =>
      processor.model.getSurface(id);

  /// Sends what the user typed.
  Future<void> say(String text) async {
    _add((fromUser: true, text: text, surfaceId: null));
    await _post({'text': text});
  }

  void _add(Entry entry) => entries.value = [...entries.value, entry];

  Future<void> _post(Map<String, Object?> body) async {
    busy.value = true;
    try {
      final metadata = {
        'a2uiRendererCapabilities': processor
            .getRendererCapabilities(
                CapabilitiesOptions(versions: [A2uiProtocolVersion.v1_0]))
            .toJson(),
        'a2uiRendererDataModel': ?processor.getRendererDataModel(),
      };
      final response = await _http.post(
        server.resolve('/api/chat'),
        headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
        body: jsonEncode({'session': _session, ...body, 'metadata': metadata}),
      );
      final reply = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, Object?>;
      final text = reply['text'] as String? ?? '';
      if (text.isNotEmpty) _add((fromUser: false, text: text, surfaceId: null));
      try {
        processor.processMessages(reply['messages']);
      } on A2uiError catch (error) {
        debugPrint('A2UI error ${error.code}: ${error.message}');
      }
    } catch (error) {
      _add((fromUser: false, text: 'The server did not answer ($error).', surfaceId: null));
    } finally {
      busy.value = false;
    }
  }

  void dispose() {
    processor.dispose();
    _http.close();
  }
}
