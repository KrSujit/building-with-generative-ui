// @vitest-environment jsdom
import {expect, test} from 'vitest';
import {renderMarkdown} from '@a2ui/markdown-it';

const cases = [
  '[Track it](javascript:alert(1))',
  '<script>alert(1)</script> Hello',
  '<img src=x onerror=alert(1)>',
  '[Shop](https://shop.example/a)',
];

test('markdown from an agent is sanitized', async () => {
  for (const c of cases) console.log(JSON.stringify(c), '->', await renderMarkdown(c));
  const html = (await Promise.all(cases.map(c => renderMarkdown(c)))).join('');
  expect(html).not.toContain('href="javascript');
  expect(html).not.toContain('<script');
  expect(html).not.toContain('<img');
  expect(html).toContain('href="https://shop.example/a"');
});
