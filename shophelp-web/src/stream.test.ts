// @vitest-environment node
import {expect, test, vi} from 'vitest';
import {streamChat} from './stream';

test('splits a stream into text and A2UI messages, however it is chunked', async () => {
  const wire =
    'event: text\ndata: {"text": "Here "}\n\n' +
    'event: text\ndata: {"text": "it is."}\n\n' +
    'event: a2ui\ndata: {"messages": [{"version": "1.0", "deleteSurface": {"surfaceId": "s"}}]}\n\n' +
    'event: done\ndata: {}\n\n';
  // Deliver the bytes in awkward 7-byte pieces, as a network might.
  const chunks = wire.match(/[\s\S]{1,7}/g)!.map(c => new TextEncoder().encode(c));
  const body = new ReadableStream({start(c) { chunks.forEach(x => c.enqueue(x)); c.close(); }});
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(body)));

  const texts: string[] = [];
  const batches: unknown[][] = [];
  await streamChat('/chat/stream', {text: 'hi'}, {
    onText: t => texts.push(t), onMessages: m => batches.push(m)});

  expect(texts.join('')).toBe('Here it is.');
  expect(batches).toHaveLength(1);
  vi.unstubAllGlobals();
});
