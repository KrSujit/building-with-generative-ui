// The Dinner Planner catalog for React.
//
// The catalog document (catalog/catalog.json) is the one the agent is taught
// from and checked against. Every basic component and function in it is the
// SDK's own; the five components and one function below are ours. If the
// document offers anything that nothing here can draw, building the catalog
// fails at startup, instead of leaving a hole in a surface later.
import {createComponentImplementation, type ReactCatalogComponent} from '@a2ui/react';
import {Catalog, createFunctionImplementation, type FunctionImplementation} from '@a2ui/web_core';
import {basicCatalog} from '@a2ui/web_core/catalogs/basic/v1';
import type {FC} from 'react';
import document from '../../catalog/catalog.json';

export const CATALOG_DOCUMENT = document as Record<string, any>; // eslint-disable-line
export const CATALOG_ID: string = CATALOG_DOCUMENT.catalogId;

/** Scales a recipe amount from one number of people to another (see the catalog). */
export function scaleAmount(args: {amount?: unknown; from?: unknown; to?: unknown}): number {
  const amount = Number(args.amount);
  const from = Number(args.from);
  const to = Number(args.to);
  if (!Number.isFinite(amount)) return 0;
  if (!from || !to) return amount;
  const scaled = (amount * to) / from;
  if (scaled >= 100) return Math.round(scaled / 10) * 10;
  if (scaled >= 10) return Math.round(scaled);
  return Math.round(scaled * 2) / 2;
}

const money = (n: unknown) => `$${Number(n ?? 0).toFixed(2)}`;

type Props = {props: any}; // eslint-disable-line @typescript-eslint/no-explicit-any

const RecipeCard: FC<Props> = ({props}) => (
  <article className="recipe-card">
    <div className="recipe-card__body">
      <h4>{props.title}</h4>
      {props.summary ? <p>{props.summary}</p> : null}
      <div className="recipe-card__facts">
        <span>{props.minutes} min</span>
        <span>{money(props.cost)} a serving</span>
        {props.diet ? <span className="tag">{props.diet}</span> : null}
      </div>
    </div>
    <button type="button" className="primary" onClick={() => props.action?.()}>
      Choose
    </button>
  </article>
);

const ServingsStepper: FC<Props> = ({props}) => {
  const value = Number(props.value ?? 0);
  const min = props.min ?? 1;
  const max = props.max ?? 12;
  const set = (n: number) => props.setValue?.(Math.min(max, Math.max(min, n)));
  return (
    <div className="stepper" role="group" aria-label={props.label}>
      <span className="stepper__label">{props.label}</span>
      <button type="button" aria-label={`Fewer ${props.label}`} disabled={value <= min}
              onClick={() => set(value - 1)}>−</button>
      <output aria-live="polite">{value}</output>
      <button type="button" aria-label={`More ${props.label}`} disabled={value >= max}
              onClick={() => set(value + 1)}>+</button>
    </div>
  );
};

const MealSlot: FC<Props> = ({props}) => (
  <div className="meal-slot">
    <span className="meal-slot__day">{String(props.day ?? '').slice(0, 3)}</span>
    <span className="meal-slot__title">{props.title}</span>
    {props.minutes ? <span className="meal-slot__time">{props.minutes} min</span> : null}
    {props.action ? (
      <button type="button" className="link" onClick={() => props.action()}>Swap</button>
    ) : null}
  </div>
);

const IngredientRow: FC<Props> = ({props}) => (
  <div className="ingredient-row">
    <span className="ingredient-row__amount">
      {props.amount} {props.unit ?? ''}
    </span>
    <span>{props.name}</span>
  </div>
);

const CostSummary: FC<Props> = ({props}) => {
  // Derived here, from the numbers the agent bound: nothing to round or go stale.
  const perServing = Number(props.perServing ?? 0);
  const people = Number(props.people ?? 1) || 1;
  const meals = Number(props.meals ?? 1) || 1;
  const total = perServing * people;
  return (
    <div className="cost-summary">
      <span>{props.label ?? 'Total'}</span>
      <strong>{money(total)}</strong>
      <small>{money(perServing / meals)} per person per dinner</small>
    </div>
  );
};

const VIEWS: Record<string, FC<Props>> = {
  RecipeCard, ServingsStepper, MealSlot, IngredientRow, CostSummary,
};
const FUNCTIONS: Record<string, (args: any) => unknown> = {scaleAmount}; // eslint-disable-line

/** Our own component names, for the Catalog tab. */
export const OWN_COMPONENTS = Object.keys(VIEWS);
export const OWN_FUNCTIONS = Object.keys(FUNCTIONS);

export function createDinnerCatalog(): Catalog<ReactCatalogComponent, FunctionImplementation> {
  const schemas = Catalog.fromJson(CATALOG_DOCUMENT);
  const components = [...schemas.components.entries()].map(([name, api]) => {
    const fromSdk = basicCatalog.components.get(name);
    if (fromSdk) return fromSdk as ReactCatalogComponent;
    const view = VIEWS[name];
    if (!view) throw new Error(`The catalog offers ${name}, and nothing here draws it.`);
    return createComponentImplementation(api, view as never);
  });
  const functions = [...schemas.functions.entries()].map(([name, api]) => {
    const fromSdk = basicCatalog.functions.get(name);
    if (fromSdk) return fromSdk;
    const execute = FUNCTIONS[name];
    if (!execute) throw new Error(`The catalog offers ${name}(), and nothing here evaluates it.`);
    return createFunctionImplementation(api as never, (args: unknown) => execute(args) as never);
  });
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  return (schemas as any).withEntries(components, functions);
}
