import 'package:a2ui_core/a2ui_core.dart';
import 'package:a2ui_flutter/a2ui_flutter.dart';
import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';

import 'shophelp_client.dart';

// On the Android emulator, the computer running the agent is 10.0.2.2.
final Uri agentUrl = Uri.parse(
  defaultTargetPlatform == TargetPlatform.android && !kIsWeb
      ? 'http://10.0.2.2:8000/chat'
      : 'http://localhost:8000/chat',
);

void main() => runApp(ShopHelpApp(client: ShopHelpClient(url: agentUrl)));

class ShopHelpApp extends StatelessWidget {
  const ShopHelpApp({super.key, required this.client});

  final ShopHelpClient client;

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'ShopHelp',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(colorSchemeSeed: const Color(0xFF3D4DB7)),
        home: ChatScreen(client: client),
      );
}

class ChatScreen extends StatefulWidget {
  const ChatScreen({super.key, required this.client});

  final ShopHelpClient client;

  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final _input = TextEditingController();

  void _send() {
    final text = _input.text.trim();
    if (text.isEmpty) return;
    _input.clear();
    widget.client.say(text);
  }

  @override
  void dispose() {
    _input.dispose();
    widget.client.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: const Text('ShopHelp')),
      body: Column(
        children: [
          Expanded(
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                ValueListenableBuilder(
                  valueListenable: widget.client.lines,
                  builder: (context, lines, _) => Column(
                    children: [
                      for (final line in lines)
                        Align(
                          alignment: line.fromUser
                              ? Alignment.centerRight
                              : Alignment.centerLeft,
                          child: Container(
                            margin: const EdgeInsets.symmetric(vertical: 4),
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: line.fromUser
                                  ? colors.primaryContainer
                                  : colors.surfaceContainerHighest,
                              borderRadius: BorderRadius.circular(12),
                            ),
                            child: Text(line.text),
                          ),
                        ),
                    ],
                  ),
                ),
                ValueListenableBuilder(
                  valueListenable: widget.client.surfaces,
                  builder: (context, surfaces, _) => Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      for (final SurfaceModel<ComponentImplementation> surface
                          in surfaces)
                        Padding(
                          key: ObjectKey(surface),
                          padding: const EdgeInsets.symmetric(vertical: 8),
                          child: A2uiSurface(surface: surface),
                        ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _input,
                    decoration:
                        const InputDecoration(hintText: 'Ask about an order'),
                    onSubmitted: (_) => _send(),
                  ),
                ),
                IconButton(
                  tooltip: 'Send',
                  icon: const Icon(Icons.send),
                  onPressed: _send,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
