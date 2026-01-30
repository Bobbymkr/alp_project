/**
 * ALP Markdown Renderer
 * Simple markdown to HTML converter for chat messages
 * Supports: bold, italic, code, code blocks, lists
 */

export interface MarkdownOptions {
  escapeHtml?: boolean;
}

/**
 * Convert markdown text to HTML
 * @param markdown - The markdown text to convert
 * @param options - Optional rendering options
 * @returns HTML string
 */
export function renderMarkdown(markdown: string, options: MarkdownOptions = {}): string {
  if (!markdown) return '';

  const { escapeHtml = true } = options;
  let html = markdown;

  // Escape HTML first if enabled
  if (escapeHtml) {
    html = escapeHtmlEntities(html);
  }

  // Code blocks (```code```) - process before inline code
  html = html.replace(
    /```(\w+)?\n?([\s\S]*?)```/g,
    (_match, lang, code) => {
      const language = lang || 'text';
      return `<pre class="code-block"><code class="language-${language}">${code.trim()}</code></pre>`;
    }
  );

  // Inline code (`code`)
  html = html.replace(
    /`([^`]+)`/g,
    '<code class="inline-code">$1</code>'
  );

  // Bold (**text** or __text__)
  html = html.replace(
    /\*\*([^*]+)\*\*|__([^_]+)__/g,
    '<strong>$1$2</strong>'
  );

  // Italic (*text* or _text_)
  html = html.replace(
    /\*([^*]+)\*|_([^_]+)_/g,
    '<em>$1$2</em>'
  );

  // Lists (- item or * item)
  html = processLists(html);

  // Line breaks
  html = html.replace(/\n/g, '<br>');

  return html;
}

/**
 * Process unordered lists in markdown
 * @param text - The markdown text
 * @returns HTML with processed lists
 */
function processLists(text: string): string {
  const lines = text.split('\n');
  const result: string[] = [];
  let inList = false;
  let listLevel = 0;

  for (const line of lines) {
    const listMatch = line.match(/^(\s*)[-*]\s+(.+)$/);

    if (listMatch) {
      const indent = listMatch[1]?.length ?? 0;
      const content = listMatch[2] ?? '';
      const level = Math.floor(indent / 2) + 1;

      if (!inList) {
        result.push('<ul>');
        inList = true;
        listLevel = level;
      } else if (level > listLevel) {
        result.push('<ul>');
        listLevel = level;
      } else if (level < listLevel) {
        result.push('</ul>');
        listLevel = level;
      }

      result.push(`<li>${content}</li>`);
    } else {
      if (inList) {
        // Close all open lists
        while (listLevel > 0) {
          result.push('</ul>');
          listLevel--;
        }
        inList = false;
      }
      result.push(line);
    }
  }

  // Close any remaining open lists
  if (inList) {
    while (listLevel > 0) {
      result.push('</ul>');
      listLevel--;
    }
  }

  return result.join('\n');
}

/**
 * Escape HTML entities to prevent XSS
 * @param text - The text to escape
 * @returns Escaped text
 */
function escapeHtmlEntities(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#x27;');
}

/**
 * Strip markdown formatting and return plain text
 * @param markdown - The markdown text
 * @returns Plain text without markdown
 */
export function stripMarkdown(markdown: string): string {
  if (!markdown) return '';

  return markdown
    .replace(/```[\s\S]*?```/g, '') // Remove code blocks
    .replace(/`([^`]+)`/g, '$1')     // Remove inline code
    .replace(/\*\*([^*]+)\*\*/g, '$1') // Remove bold
    .replace(/__([^_]+)__/g, '$1')
    .replace(/\*([^*]+)\*/g, '$1')   // Remove italic
    .replace(/_([^_]+)_/g, '$1')
    .replace(/^[\s]*[-*]\s+/gm, '')  // Remove list markers
    .trim();
}
