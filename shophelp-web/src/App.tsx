import {FormEvent, useEffect, useState} from 'react';
import {A2uiSurface, MarkdownContext} from '@a2ui/react';
import {renderMarkdown} from '@a2ui/markdown-it';
import {ChatLine, ShopHelpClient} from './shophelp';

export function App({url}: {url?: string}) {
  const [lines, setLines] = useState<ChatLine[]>([]);
  const [client] = useState(
    () => new ShopHelpClient(line => setLines(old => [...old, line]), url),
  );
  const [surfaces, setSurfaces] = useState(() => [
    ...client.processor.model.surfacesMap.values(),
  ]);
  const [draft, setDraft] = useState('');

  // Keep the list of surfaces in step with the processor.
  useEffect(() => {
    const sync = () => setSurfaces([...client.processor.model.surfacesMap.values()]);
    const created = client.processor.onSurfaceCreated(sync);
    const deleted = client.processor.onSurfaceDeleted(sync);
    return () => {
      created.unsubscribe();
      deleted.unsubscribe();
    };
  }, [client]);

  const send = (event: FormEvent) => {
    event.preventDefault();
    if (draft.trim()) void client.say(draft.trim());
    setDraft('');
  };

  return (
    <MarkdownContext.Provider value={renderMarkdown}>
      <main className="shophelp">
        <section className="chat" aria-live="polite">
          {lines.map((line, i) => (
            <p key={i} className={line.from}>{line.text}</p>
          ))}
        </section>
        <section className="surfaces">
          {surfaces.map(surface => (
            <A2uiSurface key={surface.id} surface={surface} />
          ))}
        </section>
        <form onSubmit={send}>
          <input value={draft} onChange={e => setDraft(e.target.value)}
                 placeholder="Ask about an order" aria-label="Message" />
          <button type="submit">Send</button>
        </form>
      </main>
    </MarkdownContext.Provider>
  );
}
