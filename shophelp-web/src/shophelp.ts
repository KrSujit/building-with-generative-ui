// The connection between the web page and the ShopHelp agent (Chapter 18).
import {MessageProcessor} from '@a2ui/web_core';
import type {ReactCatalogComponent} from '@a2ui/react';
import {basicCatalog} from '@a2ui/web_core/catalogs/basic/v1';
import {shopHelpCatalog} from './shophelp_catalog';

export interface ChatLine {
  from: 'user' | 'agent';
  text: string;
}

export class ShopHelpClient {
  readonly processor: MessageProcessor<ReactCatalogComponent>;
  private readonly session = crypto.randomUUID();

  constructor(
    private readonly onLine: (line: ChatLine) => void,
    private readonly url = '/chat',
  ) {
    this.processor = new MessageProcessor<ReactCatalogComponent>([basicCatalog, shopHelpCatalog], action => {
      // The user fired an event: send it to the agent in an envelope.
      void this.post({message: {version: '1.0', action}});
    });
  }

  /** Sends what the user typed. */
  async say(text: string): Promise<void> {
    this.onLine({from: 'user', text});
    await this.post({text});
  }

  private async post(body: object): Promise<void> {
    const metadata = {
      a2uiRendererCapabilities: this.processor.getRendererCapabilities({versions: ['1.0']}),
      a2uiRendererDataModel: this.processor.getRendererDataModel(),
    };
    const response = await fetch(this.url, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({session: this.session, ...body, metadata}),
    });
    const reply: {text: string; messages: unknown[]} = await response.json();
    if (reply.text) this.onLine({from: 'agent', text: reply.text});
    const errors = this.processor.processMessagesWithErrors(reply.messages);
    for (const error of errors) console.warn('A2UI error', error);
  }
}
