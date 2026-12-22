import {expect, test} from 'vitest';
import {createDinnerCatalog, OWN_COMPONENTS, scaleAmount} from './catalog';

test('scaleAmount follows the number of people, rounded like a cook', () => {
  expect(scaleAmount({amount: 400, from: 4, to: 6})).toBe(600);
  expect(scaleAmount({amount: 250, from: 4, to: 6})).toBe(380);
  expect(scaleAmount({amount: 1, from: 4, to: 6})).toBe(1.5);
  expect(scaleAmount({amount: 400, from: 4, to: undefined})).toBe(400);
});

test('the catalog has an implementation for every entry', () => {
  const catalog = createDinnerCatalog();
  for (const name of OWN_COMPONENTS) expect(catalog.components.get(name)).toBeDefined();
  expect(catalog.functions.get('scaleAmount')).toBeDefined();
  expect(catalog.components.size).toBe(23);
});
