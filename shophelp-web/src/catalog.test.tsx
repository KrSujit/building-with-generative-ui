import {act, cleanup, render, screen, fireEvent} from '@testing-library/react';
import {afterEach, expect, test, vi} from 'vitest';
import {App} from './App';
import messages from './canned_order.json';

afterEach(async () => {
  cleanup();                                    // unmount the page
  await new Promise(r => setTimeout(r, 0));     // let A2UI hosts finish
  vi.unstubAllGlobals();
});

test('draws ShopHelp components and sends the rating', async () => {
  const fetchMock = vi.fn()
    .mockResolvedValueOnce({json: async () => ({text: 'Here it is.', messages})})
    .mockResolvedValueOnce({json: async () => ({text: 'Thanks!', messages: []})});
  vi.stubGlobal('fetch', fetchMock);

  render(<App />);
  fireEvent.change(screen.getByLabelText('Message'), {target: {value: 'Where is A1042?'}});
  await act(async () => fireEvent.click(screen.getByText('Send')));

  const first = JSON.parse(fetchMock.mock.calls[0][1].body);
  expect(first.metadata.a2uiRendererCapabilities['1.0'].supportedCatalogIds).toContain(
    'https://shophelp.example/catalogs/v1/catalog.json');

  expect(await screen.findByText('Out for delivery')).toBeTruthy();
  await act(async () => fireEvent.click(screen.getByLabelText('4 stars')));

  const sent = JSON.parse(fetchMock.mock.calls[1][1].body);
  expect(sent.message.action.name).toBe('rate_delivery');
  expect(sent.message.action.context).toEqual({stars: 4});
});
