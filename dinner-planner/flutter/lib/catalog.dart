// The Dinner Planner catalog for Flutter.
//
// The catalog document arrives from the server's /api/catalog: the same JSON
// the agent is taught from and checked against. Every basic component and
// function in it is the SDK's own; the five components and one function below
// are ours. Anything the document offers that nothing here can draw is an
// error at startup, not a hole in a surface later.
import 'dart:async';

import 'package:a2ui_core/a2ui_core.dart';
import 'package:a2ui_flutter/a2ui_flutter.dart';
import 'package:a2ui_flutter/basic_catalog.dart';
import 'package:material_ui/material_ui.dart';

/// Scales a recipe amount from one number of people to another, rounded the
/// way a cook would: 400 g for 4 is 600 g for 6. Same rules as the React client.
num scaleAmount(Object? amount, Object? from, Object? to) {
  final a = _num(amount), f = _num(from), t = _num(to);
  if (a == null) return 0;
  if (f == null || t == null || f == 0 || t == 0) return a;
  final scaled = a * t / f;
  if (scaled >= 100) return (scaled / 10).round() * 10;
  if (scaled >= 10) return scaled.round();
  return (scaled * 2).round() / 2;
}

num? _num(Object? value) {
  final v = value is ReadonlySignal ? value.value : value;
  return switch (v) {
    final num n => n,
    final String s => num.tryParse(s),
    _ => null,
  };
}

String _amount(num value) =>
    value == value.roundToDouble() ? value.toInt().toString() : value.toString();

String _money(num value) => '\$${value.toStringAsFixed(2)}';

/// `scaleAmount`, with the signature the catalog declares.
class ScaleAmount extends FunctionImplementation {
  ScaleAmount(FunctionApi api)
      : super(
          name: api.name,
          argumentSchema: api.argumentSchema,
          returnType: api.returnType,
          description: api.description,
          allowedCallers: api.declaredAllowedCallers,
          requiresUserActivation: api.declaredRequiresUserActivation,
          definition: api.definition,
        );

  @override
  Object? execute(Map<String, dynamic> args, DataContext context,
          [CancellationSignal? signal]) =>
      scaleAmount(args['amount'], args['from'], args['to']);
}

const _accent = Color(0xFFC2662D);

Widget _recipeCard(BuildContext context, ComponentProps props) {
  final colors = Theme.of(context).colorScheme;
  final action = props.action('action');
  final diet = props.string('diet') ?? '';
  return Card(
    margin: const EdgeInsets.symmetric(vertical: 4),
    clipBehavior: Clip.antiAlias,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(12),
      side: BorderSide(color: colors.outlineVariant),
    ),
    child: Container(
      decoration: const BoxDecoration(
        border: Border(left: BorderSide(color: _accent, width: 5)),
      ),
      padding: const EdgeInsets.fromLTRB(14, 12, 12, 12),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(props.string('title') ?? '',
                    style: const TextStyle(
                        fontSize: 16, fontWeight: FontWeight.w600, fontFamily: 'serif')),
                if (props.string('summary') case final String s when s.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Text(s, style: TextStyle(color: colors.onSurfaceVariant)),
                  ),
                const SizedBox(height: 6),
                Wrap(spacing: 10, crossAxisAlignment: WrapCrossAlignment.center, children: [
                  Text('${_amount(props.number('minutes') ?? 0)} min'),
                  Text('${_money(props.number('cost') ?? 0)} a serving'),
                  if (diet.isNotEmpty)
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                      decoration: BoxDecoration(
                          color: colors.secondaryContainer,
                          borderRadius: BorderRadius.circular(99)),
                      child: Text(diet, style: const TextStyle(fontSize: 12)),
                    ),
                ]),
              ],
            ),
          ),
          FilledButton(
            onPressed: action == null ? null : () => unawaited(action.call()),
            child: const Text('Choose'),
          ),
        ],
      ),
    ),
  );
}

Widget _servingsStepper(BuildContext context, ComponentProps props) {
  final value = (props.number('value') ?? 0).toInt();
  final min = (props.number('min') ?? 1).toInt();
  final max = (props.number('max') ?? 12).toInt();
  final binding = props.writable('value');
  final label = props.string('label') ?? '';
  return Semantics(
    label: label,
    child: Row(children: [
      SizedBox(width: 80, child: Text(label, style: const TextStyle(fontWeight: FontWeight.w600))),
      IconButton.outlined(
        tooltip: 'Fewer $label',
        icon: const Icon(Icons.remove),
        onPressed: binding == null || value <= min ? null : () => binding.set(value - 1),
      ),
      SizedBox(
          width: 36,
          child: Text('$value',
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600))),
      IconButton.outlined(
        tooltip: 'More $label',
        icon: const Icon(Icons.add),
        onPressed: binding == null || value >= max ? null : () => binding.set(value + 1),
      ),
    ]),
  );
}

Widget _mealSlot(BuildContext context, ComponentProps props) {
  final day = props.string('day') ?? '';
  final minutes = props.number('minutes');
  final action = props.action('action');
  return Container(
    padding: const EdgeInsets.symmetric(vertical: 8),
    decoration: BoxDecoration(
        border: Border(bottom: BorderSide(color: Theme.of(context).colorScheme.outlineVariant))),
    child: Row(children: [
      SizedBox(
        width: 44,
        child: Text(day.length > 3 ? day.substring(0, 3).toUpperCase() : day.toUpperCase(),
            style: const TextStyle(color: _accent, fontWeight: FontWeight.w700, fontSize: 13)),
      ),
      Expanded(child: Text(props.string('title') ?? '')),
      if (minutes != null) Text('${_amount(minutes)} min'),
      if (action != null)
        TextButton(onPressed: () => unawaited(action.call()), child: const Text('Swap')),
    ]),
  );
}

Widget _ingredientRow(BuildContext context, ComponentProps props) {
  final amount = props.number('amount') ?? 0;
  return Padding(
    padding: const EdgeInsets.symmetric(vertical: 3),
    child: Row(children: [
      SizedBox(
        width: 90,
        child: Text('${_amount(amount)} ${props.string('unit') ?? ''}',
            textAlign: TextAlign.right,
            style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant)),
      ),
      const SizedBox(width: 10),
      Expanded(child: Text(props.string('name') ?? '')),
    ]),
  );
}

Widget _costSummary(BuildContext context, ComponentProps props) {
  final colors = Theme.of(context).colorScheme;
  // Derived here, from the numbers the agent bound: nothing to round or go stale.
  final perServing = props.number('perServing') ?? 0;
  final people = props.number('people') ?? 1;
  final meals = props.number('meals') ?? 1;
  final total = perServing * people;
  final each = perServing / (meals == 0 ? 1 : meals);
  return Container(
    margin: const EdgeInsets.only(top: 10),
    padding: const EdgeInsets.all(14),
    decoration: BoxDecoration(color: colors.primary, borderRadius: BorderRadius.circular(12)),
    child: DefaultTextStyle.merge(
      style: TextStyle(color: colors.onPrimary),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(child: Text(props.string('label') ?? 'Total')),
          Text(_money(total), style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
        ]),
        Text('${_money(each)} per person per dinner', style: const TextStyle(fontSize: 12)),
      ]),
    ),
  );
}

typedef _View = Widget Function(BuildContext context, ComponentProps props);

const Map<String, _View> _views = {
  'RecipeCard': _recipeCard,
  'ServingsStepper': _servingsStepper,
  'MealSlot': _mealSlot,
  'IngredientRow': _ingredientRow,
  'CostSummary': _costSummary,
};

final Map<String, FunctionImplementation Function(FunctionApi)> _functions = {
  'scaleAmount': ScaleAmount.new,
};

/// The renderer catalog for the Dinner Planner catalog document.
CatalogImplementation dinnerCatalog(Map<String, Object?> document) {
  final CatalogApi api = Catalog.fromJson(document);
  final CatalogImplementation basic = basicCatalog();
  final missing = <String>[];

  final components = <ComponentImplementation>[];
  for (final ComponentApi component in api.components.values) {
    final sdk = basic.components[component.name];
    final view = _views[component.name];
    if (sdk != null) {
      components.add(sdk);
    } else if (view != null) {
      components.add(ComponentImplementation(
        name: component.name,
        schema: component.schema,
        allowedParents: component.allowedParents,
        allowedChildren: component.allowedChildren,
        builder: (context, node, props, buildChild) => view(context, props),
      ));
    } else {
      missing.add('component ${component.name}');
    }
  }

  final functions = <FunctionImplementation>[];
  for (final FunctionApi function in api.functions.values) {
    final sdk = basic.functions[function.name];
    final build = _functions[function.name];
    if (sdk != null) {
      functions.add(sdk);
    } else if (build != null) {
      functions.add(build(function));
    } else {
      missing.add('function ${function.name}');
    }
  }

  if (missing.isNotEmpty) {
    throw A2uiCatalogError(
        "Catalog '${api.id}' offers ${missing.join(', ')}, which this client cannot draw.");
  }
  return CatalogImplementation(
    id: api.id,
    components: components,
    functions: functions,
    schemaId: api.schemaId,
    title: api.title,
    description: api.description,
    protocolVersion: api.protocolVersion,
    instructions: api.instructions,
    definitions: api.definitions,
  );
}
