import {FormEvent, useEffect, useMemo, useReducer, useRef, useState} from 'react';
import {A2uiSurface, MarkdownContext, type ReactCatalogComponent} from '@a2ui/react';
import {MessageProcessor, type SurfaceModel} from '@a2ui/web_core';
import {renderMarkdown} from '@a2ui/markdown-it';
import {PlannerClient, WORKSPACE} from './client';
import {CATALOG_DOCUMENT, OWN_COMPONENTS, OWN_FUNCTIONS, createDinnerCatalog} from './catalog';

type Tab = 'chat' | 'catalog' | 'wire';

export function App({base = '', playSample = true}: {base?: string; playSample?: boolean}) {
  const [client] = useState(() => new PlannerClient(base));
  const [, redraw] = useReducer((n: number) => n + 1, 0);
  const [tab, setTab] = useState<Tab>('chat');
  const [model, setModel] = useState('');

  useEffect(() => client.subscribe(redraw), [client]);
  useEffect(() => {
    fetch(base + '/api/info').then(r => r.json()).then(info => setModel(info.model)).catch(() => {});
    if (playSample) void client.sample();
  }, [client, base, playSample]);

  return (
    <MarkdownContext.Provider value={renderMarkdown}>
      <div className="app">
        <header className="app-header">
          <h1><span aria-hidden="true">🍲</span> Dinner Planner</h1>
          <nav role="tablist" aria-label="Views">
            {(['chat', 'catalog', 'wire'] as Tab[]).map(t => (
              <button key={t} role="tab" aria-selected={tab === t}
                      className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>
                {t === 'chat' ? 'Planner' : t === 'catalog' ? 'Catalog' : 'Wire'}
              </button>
            ))}
          </nav>
          {model ? <span className="model-badge">{model === 'gemini' ? 'Gemini' : 'Demo model'}</span> : null}
        </header>
        {tab === 'chat' ? <ChatView client={client} /> : null}
        {tab === 'catalog' ? <CatalogView base={base} /> : null}
        {tab === 'wire' ? <WireView client={client} /> : null}
      </div>
    </MarkdownContext.Provider>
  );
}

function surfaceById(client: PlannerClient, id: string) {
  return client.processor.model.surfacesMap.get(id) as SurfaceModel<ReactCatalogComponent> | undefined;
}

function ChatView({client}: {client: PlannerClient}) {
  const [draft, setDraft] = useState('');
  const plan = surfaceById(client, WORKSPACE);
  const end = useRef<HTMLDivElement>(null);
  // Keep the newest part of the conversation in view.
  useEffect(() => {
    end.current?.scrollIntoView?.({block: 'end'});
  }, [client.entries.length, client.busy]);
  const send = (event: FormEvent) => {
    event.preventDefault();
    if (draft.trim() && !client.busy) void client.say(draft.trim());
    setDraft('');
  };
  return (
    <main className="planner">
      <section className="conversation" aria-label="Conversation">
        <div className="entries" aria-live="polite">
          {client.entries.map((entry, i) => {
            if (entry.kind === 'surface') {
              const surface = surfaceById(client, entry.id);
              return surface ? (
                <div key={entry.id} className="surface" data-surface={entry.id}>
                  <A2uiSurface surface={surface} />
                </div>
              ) : null;
            }
            return <p key={i} className={`bubble ${entry.kind}`}>{entry.text}</p>;
          })}
          {client.busy ? <p className="bubble agent typing">…</p> : null}
          <div ref={end} />
        </div>
        <form className="composer" onSubmit={send}>
          <input value={draft} onChange={e => setDraft(e.target.value)} aria-label="Message"
                 placeholder="Describe your week, e.g. vegan dinners for two, Friday to Sunday" />
          <button type="submit" className="primary" disabled={client.busy}>Send</button>
        </form>
      </section>
      <aside className="workspace" aria-label="Meal plan">
        <h2>Meal plan</h2>
        {plan ? (
          <div className="surface" data-surface={WORKSPACE}><A2uiSurface surface={plan} /></div>
        ) : (
          <p className="empty">Choose a recipe and your plan and shopping list appear here.</p>
        )}
      </aside>
    </main>
  );
}

/** Every component the agent may use; ours are drawn live from examples. */
function CatalogView({base}: {base: string}) {
  const processor = useMemo(() => new MessageProcessor<ReactCatalogComponent>([createDinnerCatalog()]), []);
  const [examples, setExamples] = useState<Record<string, unknown>>({});
  useEffect(() => {
    fetch(base + '/api/examples').then(r => r.json()).then(data => {
      processor.processMessages(Object.values(data));
      setExamples(data);
    }).catch(() => {});
  }, [base, processor]);
  const components = CATALOG_DOCUMENT.components as Record<string, {description?: string}>;
  const functions = CATALOG_DOCUMENT.functions as Record<string, {description?: string}>;
  const basic = Object.keys(components).filter(n => !OWN_COMPONENTS.includes(n));
  const basicFns = Object.keys(functions).filter(n => !OWN_FUNCTIONS.includes(n));
  return (
    <main className="catalog">
      <p className="catalog-intro">
        <code>{CATALOG_DOCUMENT.catalogId}</code>: {basic.length} basic components and{' '}
        {OWN_COMPONENTS.length} of our own; {basicFns.length} basic functions and{' '}
        {OWN_FUNCTIONS.length} of our own. The agent may use these and nothing else.
      </p>
      <div className="catalog-grid">
        {OWN_COMPONENTS.map(name => {
          const surface = examples[name]
            ? (processor.model.surfacesMap.get(`ex_${name}`) as SurfaceModel<ReactCatalogComponent> | undefined)
            : undefined;
          return (
            <section key={name} className="catalog-entry">
              <h3>{name}</h3>
              <p>{components[name]?.description}</p>
              <div className="catalog-example">{surface ? <A2uiSurface surface={surface} /> : null}</div>
            </section>
          );
        })}
        {OWN_FUNCTIONS.map(name => (
          <section key={name} className="catalog-entry">
            <h3>{name}()</h3>
            <p>{functions[name]?.description}</p>
            <p className="note">Runs in the client. Try the People stepper in the IngredientRow example.</p>
          </section>
        ))}
      </div>
      <h3>From the basic catalog</h3>
      <p className="chips">{basic.map(n => <code key={n}>{n}</code>)}</p>
      <p className="chips">{basicFns.map(n => <code key={n}>{n}()</code>)}</p>
    </main>
  );
}

/** For every turn: the Express the model wrote, beside the JSON the client received. */
function WireView({client}: {client: PlannerClient}) {
  const turns = [...client.wire].reverse();
  return (
    <main className="wire">
      {turns.length === 0 ? <p className="empty">Nothing has been sent yet.</p> : null}
      {turns.map((turn, i) => (
        <section key={turns.length - i} className="wire-turn">
          <h3>{turn.prompt || 'Turn'}</h3>
          <div className="wire-panes">
            <div>
              <h4>Express (what the model wrote)</h4>
              <pre>{expressOnly(turn.express)}</pre>
            </div>
            <div>
              <h4>A2UI JSON (what the client received)</h4>
              <pre>{JSON.stringify(compact(turn.messages), null, 2)}</pre>
            </div>
          </div>
        </section>
      ))}
    </main>
  );
}

function expressOnly(reply: string): string {
  const blocks = [...reply.matchAll(/<a2ui>\n?([\s\S]*?)<\/a2ui>/g)].map(m => m[1].trim());
  return blocks.join('\n\n') || '(no surface this turn)';
}

/**
 * The messages as the client applied them, with the streaming steps folded:
 * a component sent several times while the model wrote it is shown once,
 * as it ended up.
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
function compact(messages: any[]): unknown[] {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const out: any[] = [];
  for (const m of messages) {
    const last = out[out.length - 1];
    if (m.updateComponents && last && (last.updateComponents || last.createSurface)) {
      const target = last.updateComponents ?? last.createSurface;
      if (target.surfaceId === m.updateComponents.surfaceId) {
        for (const c of m.updateComponents.components) {
          // eslint-disable-next-line @typescript-eslint/no-explicit-any
          const i = target.components.findIndex((x: any) => x.id === c.id);
          if (i >= 0) target.components[i] = c; else target.components.push(c);
        }
        continue;
      }
    }
    out.push(structuredClone(m));
  }
  return out;
}
