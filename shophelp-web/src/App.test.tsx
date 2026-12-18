import {act, render, screen, fireEvent} from '@testing-library/react';
import {afterEach, expect, test, vi} from 'vitest';
import {App} from './App';

const card = {
  version: '1.0',
  createSurface: {
    surfaceId: 'order_A1042',
    catalogId: 'https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json',
    components: [
      {id: 'root', component: 'Card', child: 'body'},
      {id: 'body', component: 'Column', children: ['status', 'track']},
      {id: 'status', component: 'Text', text: {'@path': '/order/status'}},
      {id: 'track', component: 'Button', variant: 'primary', child: 'track_label',
       action: {event: {name: 'track_order', context: {orderId: 'A1042'}}}},
      {id: 'track_label', component: 'Text', text: 'Track parcel'},
    ],
    dataModel: {order: {status: 'Shipped'}},
  },
};

afterEach(() => vi.unstubAllGlobals());

test('draws the agent card and sends the action back', async () => {
  const fetchMock = vi.fn()
    .mockResolvedValueOnce({json: async () => ({text: 'Here it is.', messages: [card]})})
    .mockResolvedValueOnce({json: async () => ({text: 'Tracking.', messages: []})});
  vi.stubGlobal('fetch', fetchMock);

  render(<App />);
  fireEvent.change(screen.getByLabelText('Message'), {target: {value: 'Where is A1042?'}});
  await act(async () => fireEvent.click(screen.getByText('Send')));

  expect(await screen.findByText('Shipped')).toBeTruthy();
  await act(async () => fireEvent.click(screen.getByText('Track parcel')));

  const sent = JSON.parse(fetchMock.mock.calls[1][1].body);
  expect(sent.message.action.name).toBe('track_order');
  expect(sent.message.action.context).toEqual({orderId: 'A1042'});
});
