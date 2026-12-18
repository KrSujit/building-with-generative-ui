// ShopHelp's own components for Flutter (Chapter 20).
import 'dart:async';

import 'package:a2ui_core/a2ui_core.dart';
import 'package:a2ui_flutter/a2ui_flutter.dart';
import 'package:json_schema_builder/json_schema_builder.dart';
import 'package:material_ui/material_ui.dart';

const shopHelpCatalogId = 'https://shophelp.example/catalogs/v1/catalog.json';

final deliveryProgress = ComponentImplementation(
  name: 'DeliveryProgress',
  schema: Schema.object(
    properties: {
      'stages': Schema.list(items: Schema.string()),
      'current': CommonSchemasV1.dynamicNumber,
    },
    required: ['stages', 'current'],
  ),
  builder: (context, node, props, buildChild) {
    final stages = [for (final s in props.value('stages') as List? ?? []) '$s'];
    final current = (props.number('current') ?? 0).toInt();
    final colors = Theme.of(context).colorScheme;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (var i = 0; i < stages.length; i++)
          Expanded(
            child: Container(
              margin: const EdgeInsets.symmetric(horizontal: 2, vertical: 8),
              padding: const EdgeInsets.only(top: 6),
              decoration: BoxDecoration(
                border: Border(top: BorderSide(width: 4,
                    color: i <= current ? colors.primary : colors.outlineVariant)),
              ),
              child: Text(stages[i], textAlign: TextAlign.center,
                  style: TextStyle(fontWeight: i == current ? FontWeight.w600 : null)),
            ),
          ),
      ],
    );
  },
);

final starRating = ComponentImplementation(
  name: 'StarRating',
  schema: Schema.object(
    properties: {
      'label': CommonSchemasV1.dynamicString,
      'value': CommonSchemasV1.dynamicNumber,
      'onRate': Schema.fromMap({r'$ref': r'common_types.json#/$defs/Action'}),
    },
    required: ['label', 'value'],
  ),
  builder: (context, node, props, buildChild) {
    final value = (props.number('value') ?? 0).toInt();
    final binding = props.writable('value');
    return Semantics(
      label: props.string('label'),
      child: Row(
        children: [
          for (var stars = 1; stars <= 5; stars++)
            IconButton(
              tooltip: '$stars star${stars > 1 ? 's' : ''}',
              icon: Icon(stars <= value ? Icons.star : Icons.star_border,
                  color: stars <= value ? Colors.amber.shade700 : null),
              onPressed: binding == null
                  ? null
                  : () {
                      binding.set(stars);            // write to the data model
                      unawaited(props.action('onRate')?.call());   // then the action
                    },
            ),
        ],
      ),
    );
  },
);

final shopHelpCatalog = CatalogImplementation(
  id: shopHelpCatalogId,
  protocolVersion: A2uiProtocolVersion.v1_0,
  components: [deliveryProgress, starRating],
);
