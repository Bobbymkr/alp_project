import { describe, it, expect } from 'vitest';
import { renderMarkdown, stripMarkdown } from '@core/utils/markdown';

describe('markdown utils', () => {
  describe('renderMarkdown', () => {
    it('should render bold text', () => {
      expect(renderMarkdown('**bold**')).toContain('<strong>bold</strong>');
      expect(renderMarkdown('__bold__')).toContain('<strong>bold</strong>');
    });

    it('should render italic text', () => {
      expect(renderMarkdown('*italic*')).toContain('<em>italic</em>');
      expect(renderMarkdown('_italic_')).toContain('<em>italic</em>');
    });

    it('should render inline code', () => {
      expect(renderMarkdown('`code`')).toContain('<code class="inline-code">code</code>');
    });

    it('should render code blocks', () => {
      const result = renderMarkdown('```javascript\nconsole.log("test");\n```');
      expect(result).toContain('<pre class="code-block">');
      expect(result).toContain('<code class="language-javascript">');
      expect(result).toContain('console.log(&quot;test&quot;);');
    });

    it('should render lists', () => {
      const markdown = `- Item 1
- Item 2
- Item 3`;
      const result = renderMarkdown(markdown);
      expect(result).toContain('<ul>');
      expect(result).toContain('<li>Item 1</li>');
      expect(result).toContain('<li>Item 2</li>');
      expect(result).toContain('<li>Item 3</li>');
      expect(result).toContain('</ul>');
    });

    it('should render line breaks', () => {
      expect(renderMarkdown('Line 1\nLine 2')).toContain('Line 1<br>Line 2');
    });

    it('should escape HTML by default', () => {
      expect(renderMarkdown('<script>alert("xss")</script>')).toContain('&lt;script&gt;');
    });

    it('should not escape HTML when disabled', () => {
      expect(renderMarkdown('<script>alert("xss")</script>', { escapeHtml: false })).toContain('<script>');
    });
  });

  describe('stripMarkdown', () => {
    it('should strip all markdown formatting', () => {
      const markdown = `
**Bold** text with *italic* and \`code\`.

- List item 1
- List item 2

\`\`\`javascript
console.log("test");
\`\`\`
`;
      const result = stripMarkdown(markdown);
      expect(result).toEqual('Bold text with italic and code.\nList item 1\nList item 2');
    });

    it('should handle empty input', () => {
      expect(stripMarkdown('')).toEqual('');
      expect(stripMarkdown(null as unknown as string)).toEqual('');
    });
  });
});
