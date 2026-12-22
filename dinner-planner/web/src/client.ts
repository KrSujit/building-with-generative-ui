// The connection between the page and the Dinner Planner server.
//
// Everything the server sends arrives as server-sent events on the response
// to one POST: pieces of text, A2UI messages and, at the end of a turn, the
// Express the model wrote. The client keeps three lists the page draws from:
// the conversation, the Wire log and (through the processor) the surfaces.
import {MessageProcessor} from '@a2ui/web_core';
import type {ReactCatalogComponent} from '@a2ui/react';
import {createDinnerCatalog} from './catalog';

export type Entry =
  | {kind: 'user' | 'agent'; text: string}
  | {kind: 'surface'; id: string};

export interface WireTurn {
  prompt: string;
  express: string;
  messages: unknown[];
}

/** The workspace surface: drawn in the side panel, not in the conversation. */
export const WORKSPACE = 'plan';

export class PlannerClient {
  readonly processor: MessageProcessor<ReactCatalogComponent>;
  readonly session = crypto.randomUUID();
  entries: Entry[] = [];
  wire: WireTurn[] = [];
  busy = false;
  private listeners = new Set<() => void>();

  constructor(private readonly base = '') {
    this.processor = new MessageProcessor<ReactCatalogComponent>([createDinnerCatalog()], action => {
      // The user pressed something: send it to the agent as an action message.
      void this.post('/api/chat', {message: {version: '1.0', action}}, describe(action), false);
    });
    this.processor.onSurfaceCreated(surface => {
      if (surface.id !== WORKSPACE) this.entries = [...this.entries, {kind: 'surface', id: surface.id}];
      this.changed();
    });
    this.processor.onSurfaceDeleted(id => {
      this.entries = this.entries.filter(e => !(e.kind === 'surface' && e.id === id));
      this.changed();
    });
  }

  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private changed() {
    for (const listener of this.listeners) listener();
  }

  /** Plays the sample week, so the page has something to show before you type. */
  sample(): Promise<void> {
    return this.post('/api/sample', {}, null);
  }

  say(text: string): Promise<void> {
    return this.post('/api/chat', {text}, text);
  }

  private async post(path: string, body: object, prompt: string | null, show = true): Promise<void> {
    if (prompt !== null && show) this.addUser(prompt);
    this.busy = true;
    this.changed();
    let turn: WireTurn = {prompt: prompt ?? '', express: '', messages: []};
    let agentText: {kind: 'agent'; text: string} | null = null;
    try {
      const response = await fetch(this.base + path, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          session: this.session,
          ...body,
          metadata: {
            a2uiRendererCapabilities: this.processor.getRendererCapabilities({versions: ['1.0']}),
            a2uiRendererDataModel: this.processor.getRendererDataModel(),
          },
        }),
      });
      for await (const [name, data] of events(response)) {
        if (name === 'user' || name === 'action') {
          // A new turn of the sample week.
          if (turn.messages.length || turn.express) this.wire = [...this.wire, turn];
          const said = name === 'user' ? data.user : describe(data.action);
          turn = {prompt: said, express: '', messages: []};
          agentText = null;
          if (name === 'user') this.addUser(said);
        } else if (name === 'text') {
          if (!agentText) {
            agentText = {kind: 'agent', text: ''};
            this.entries = [...this.entries, agentText];
          }
          agentText.text += data.text;
          this.entries = [...this.entries];
        } else if (name === 'a2ui') {
          turn.messages.push(...data.messages);
          for (const error of this.processor.processMessagesWithErrors(data.messages)) {
            console.warn('A2UI error', error);
          }
        } else if (name === 'express') {
          turn.express = data.express;
        }
        this.changed();
      }
    } catch (error) {
      this.entries = [...this.entries, {kind: 'agent', text: `The server did not answer (${error}).`}];
    } finally {
      if (turn.messages.length || turn.express) this.wire = [...this.wire, turn];
      this.busy = false;
      this.changed();
    }
  }

  private addUser(text: string) {
    this.entries = [...this.entries, {kind: 'user', text}];
  }
}

/** A short description of an action, for the Wire tab. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
function describe(action: any): string {
  return `[pressed ${action.name} ${JSON.stringify(action.context ?? {})}]`;
}

/** Reads server-sent events from a fetch response, one at a time. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export async function* events(response: Response): AsyncGenerator<[string, any]> {
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = '';
  for (;;) {
    const {value, done} = await reader.read();
    if (done) return;
    buffer += value;
    const parts = buffer.split('\n\n');
    buffer = parts.pop()!;
    for (const raw of parts) {
      const name = raw.match(/^event: (.*)$/m)?.[1] ?? 'message';
      const data = JSON.parse(raw.match(/^data: (.*)$/m)?.[1] ?? '{}');
      if (name === 'done') return;
      yield [name, data];
    }
  }
}
