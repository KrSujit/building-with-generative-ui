// ShopHelp's own components (Chapter 20).
import {z} from 'zod';
import {createComponentImplementation} from '@a2ui/react';
import {Catalog} from '@a2ui/web_core';
import {CommonSchemas} from '@a2ui/web_core/v1_0';

export const SHOPHELP_CATALOG_ID = 'https://shophelp.example/catalogs/v1/catalog.json';

const DeliveryProgress = createComponentImplementation(
  {
    name: 'DeliveryProgress',
    allowedParents: ['Card', 'Column'],
    schema: z.object({
      stages: z.array(z.string()).min(2).max(6),
      current: CommonSchemas.DynamicNumber,
    }),
  },
  ({props}) => {
    const current = Number(props.current ?? 0);
    return (
      <ol className="delivery-progress">
        {props.stages.map((stage, i) => (
          <li key={stage} className={i < current ? 'done' : i === current ? 'current' : ''}
              aria-current={i === current ? 'step' : undefined}>
            {stage}
          </li>
        ))}
      </ol>
    );
  },
);

const StarRating = createComponentImplementation(
  {
    name: 'StarRating',
    schema: z.object({
      label: CommonSchemas.DynamicString,
      value: CommonSchemas.DynamicNumber,
      onRate: CommonSchemas.Action.optional(),
    }),
  },
  ({props}) => {
    const value = Number(props.value ?? 0);
    const rate = (stars: number) => {
      props.setValue(stars);   // writes to the bound data model path
      props.onRate?.();        // then sends the action, if there is one
    };
    return (
      <div className="star-rating" role="radiogroup" aria-label={props.label}>
        {[1, 2, 3, 4, 5].map(stars => (
          <button key={stars} type="button" role="radio" aria-checked={stars === value}
                  aria-label={`${stars} star${stars > 1 ? 's' : ''}`}
                  className={stars <= value ? 'on' : ''} onClick={() => rate(stars)}>
            ★
          </button>
        ))}
      </div>
    );
  },
);

export const shopHelpCatalog = new Catalog(SHOPHELP_CATALOG_ID, '1.0', [
  DeliveryProgress,
  StarRating,
]);
