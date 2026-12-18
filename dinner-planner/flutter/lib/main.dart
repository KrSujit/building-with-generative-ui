import 'package:a2ui_flutter/a2ui_flutter.dart';
import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';

import 'client.dart';

/// Where the server is. Built for the web and served by the server itself,
/// the app asks the page's own address. Elsewhere, pass
/// --dart-define=SERVER=http://... (the Android emulator reaches your
/// computer at http://10.0.2.2:8080).
Uri serverUrl() {
  const fromBuild = String.fromEnvironment('SERVER');
  if (fromBuild.isNotEmpty) return Uri.parse(fromBuild);
  if (kIsWeb) return Uri.base;
  return Uri.parse(defaultTargetPlatform == TargetPlatform.android
      ? 'http://10.0.2.2:8080'
      : 'http://127.0.0.1:8080');
}

void main() => runApp(const DinnerPlannerApp());

class DinnerPlannerApp extends StatelessWidget {
  const DinnerPlannerApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Dinner Planner',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          colorSchemeSeed: const Color(0xFF2F6B4F),
          scaffoldBackgroundColor: const Color(0xFFF7F4EC),
        ),
        home: PlannerScreen(client: PlannerClient(server: serverUrl())),
      );
}

class PlannerScreen extends StatefulWidget {
  const PlannerScreen({super.key, required this.client});

  final PlannerClient client;

  @override
  State<PlannerScreen> createState() => _PlannerScreenState();
}

class _PlannerScreenState extends State<PlannerScreen> {
  final _input = TextEditingController();
  final _scroll = ScrollController();
  late final Future<void> _started = widget.client.start();

  PlannerClient get client => widget.client;

  void _send() {
    final text = _input.text.trim();
    if (text.isEmpty || client.busy.value) return;
    _input.clear();
    client.say(text);
  }

  void _scrollToEnd() => WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_scroll.hasClients) {
          _scroll.animateTo(_scroll.position.maxScrollExtent,
              duration: const Duration(milliseconds: 250), curve: Curves.easeOut);
        }
      });

  void _openPlan() => showModalBottomSheet<void>(
        context: context,
        isScrollControlled: true,
        showDragHandle: true,
        builder: (context) => DraggableScrollableSheet(
          expand: false,
          initialChildSize: 0.75,
          maxChildSize: 0.95,
          builder: (context, scroll) => ValueListenableBuilder(
            valueListenable: client.plan,
            builder: (context, plan, _) => ListView(
              controller: scroll,
              padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
              children: [
                if (plan == null)
                  const Text('Choose a recipe and your plan and shopping list appear here.')
                else
                  A2uiSurface(surface: plan),
              ],
            ),
          ),
        ),
      );

  @override
  void dispose() {
    _input.dispose();
    _scroll.dispose();
    client.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Dinner Planner'),
        actions: [
          ValueListenableBuilder(
            valueListenable: client.plan,
            builder: (context, plan, _) => Padding(
              padding: const EdgeInsets.only(right: 8),
              child: Badge(
                isLabelVisible: plan != null,
                smallSize: 8,
                child: TextButton.icon(
                  onPressed: _openPlan,
                  icon: const Icon(Icons.restaurant_menu),
                  label: const Text('Plan'),
                ),
              ),
            ),
          ),
        ],
      ),
      body: FutureBuilder(
        future: _started,
        builder: (context, snapshot) {
          if (snapshot.hasError) {
            return Center(child: Text('Could not reach the server: ${snapshot.error}'));
          }
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          return Column(children: [
            Expanded(
              child: ValueListenableBuilder(
                valueListenable: client.entries,
                builder: (context, entries, _) {
                  _scrollToEnd();
                  if (entries.isEmpty) {
                    return const Center(
                      child: Padding(
                        padding: EdgeInsets.all(32),
                        child: Text('Describe your week, for example:\n'
                            '"A weekend of vegan dinners for two"',
                            textAlign: TextAlign.center),
                      ),
                    );
                  }
                  return ListView(
                    controller: _scroll,
                    padding: const EdgeInsets.all(16),
                    children: [
                      for (final entry in entries)
                        if (entry.surfaceId case final String id)
                          if (client.surface(id) case final surface?)
                            Padding(
                              key: ObjectKey(surface),
                              padding: const EdgeInsets.symmetric(vertical: 6),
                              child: A2uiSurface(surface: surface),
                            )
                          else
                            const SizedBox.shrink()
                        else
                          Align(
                            alignment:
                                entry.fromUser ? Alignment.centerRight : Alignment.centerLeft,
                            child: Container(
                              margin: const EdgeInsets.symmetric(vertical: 4),
                              padding: const EdgeInsets.all(12),
                              constraints: const BoxConstraints(maxWidth: 300),
                              decoration: BoxDecoration(
                                color: entry.fromUser ? colors.primary : colors.surface,
                                borderRadius: BorderRadius.circular(14),
                              ),
                              child: Text(entry.text ?? '',
                                  style: TextStyle(
                                      color: entry.fromUser ? colors.onPrimary : null)),
                            ),
                          ),
                    ],
                  );
                },
              ),
            ),
            SafeArea(
              top: false,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 8, 12),
                child: Row(children: [
                  Expanded(
                    child: TextField(
                      controller: _input,
                      decoration: const InputDecoration(hintText: 'Describe your week'),
                      onSubmitted: (_) => _send(),
                    ),
                  ),
                  ValueListenableBuilder(
                    valueListenable: client.busy,
                    builder: (context, busy, _) => IconButton(
                      tooltip: 'Send',
                      icon: busy
                          ? const SizedBox.square(
                              dimension: 20, child: CircularProgressIndicator(strokeWidth: 2))
                          : const Icon(Icons.send),
                      onPressed: busy ? null : _send,
                    ),
                  ),
                ]),
              ),
            ),
          ]);
        },
      ),
    );
  }
}
