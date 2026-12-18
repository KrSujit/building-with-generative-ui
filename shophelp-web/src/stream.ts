// Reading ShopHelp's server-sent events with fetch (Chapter 21).

export interface StreamHandlers {
  onText: (text: string) => void;          // a piece of the agent's words
  onMessages: (messages: unknown[]) => void; // A2UI messages, ready to apply
}

export async function streamChat(url: string, body: object, on: StreamHandlers) {
  const response = await fetch(url, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body),
  });
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = '';
  for (;;) {
    const {value, done} = await reader.read();
    if (done) return;
    buffer += value;
    // Events end with a blank line; keep any unfinished event for later.
    const events = buffer.split('\n\n');
    buffer = events.pop()!;
    for (const raw of events) {
      const name = raw.match(/^event: (.*)$/m)?.[1];
      const data = JSON.parse(raw.match(/^data: (.*)$/m)?.[1] ?? '{}');
      if (name === 'text') on.onText(data.text);
      else if (name === 'a2ui') on.onMessages(data.messages);
      else if (name === 'done') return;
    }
  }
}
