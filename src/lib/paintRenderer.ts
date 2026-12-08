import type { PaintStyles } from './paint'

export type XenqWebKind = 'container' | 'heading' | 'paragraph' | 'button'
export type XenqWebNode = { id: string; kind: XenqWebKind; text: string; parentId?: string }
export type XenqWebDocument = { title: string; nodes: XenqWebNode[]; styles: PaintStyles }

const elementTags: Record<XenqWebKind, string> = {
  container: 'section',
  heading: 'h1',
  paragraph: 'p',
  button: 'button',
}

const baseStyles = `
*{box-sizing:border-box}
html,body{margin:0;min-height:100%;font-family:"Space Grotesk",system-ui,sans-serif;color:#e8e7f2;background:#10101c}
body{min-height:100vh}
.xenq-paint-page{min-height:100vh;padding:clamp(20px,5vw,64px);overflow:hidden}
.xenq-paint-node{box-sizing:border-box;max-width:100%;}
[data-xenq-kind="container"]{display:flex;flex-direction:column;gap:12px;margin-inline:auto}
[data-xenq-kind="heading"]{font-size:clamp(30px,6vw,52px);line-height:1.08;margin:0 0 12px;font-weight:700;letter-spacing:.02em}
[data-xenq-kind="paragraph"]{font-size:16px;line-height:1.65;margin:0 0 12px;color:#c7c7d8}
[data-xenq-kind="button"]{display:inline-block;border:0;border-radius:8px;padding:12px 20px;background:#ff3399;color:#fff;font:600 14px "Space Grotesk",system-ui,sans-serif;cursor:default}
`

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, character => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character] ?? character)
}

function renderStyles(styles: PaintStyles): string {
  const blocks = Object.entries(styles).flatMap(([target, declarations]) => {
    const css = Object.entries(declarations).map(([property, value]) => `${toCssProperty(property)}:${value}`).join(';')
    if (!css) return []
    if (target === 'page') return [`.xenq-paint-page{${css}}`]
    return [`[data-xenq-id="${target}"]{${css}}`]
  })
  return blocks.join('\n')
}

function toCssProperty(property: string): string {
  return property.replace(/[A-Z]/g, character => `-${character.toLowerCase()}`)
}

function renderNode(node: XenqWebNode, children: Map<string, XenqWebNode[]>, depth: number): string {
  if (depth > 12) return ''
  const tag = elementTags[node.kind]
  const text = node.kind === 'container' ? '' : escapeHtml(node.text)
  const childMarkup = (children.get(node.id) ?? []).map(child => renderNode(child, children, depth + 1)).join('')
  const attributes = `class="xenq-paint-node" data-xenq-id="${escapeHtml(node.id)}" data-xenq-kind="${node.kind}"`
  if (node.kind === 'button') return `<button type="button" ${attributes}>${text}${childMarkup}</button>`
  return `<${tag} ${attributes}>${text}${childMarkup}</${tag}>`
}

/** Produces a script-free, escaped srcdoc document. All dynamic CSS is compiler-generated. */
export function renderPaintDocument(document: XenqWebDocument): string {
  const children = new Map<string, XenqWebNode[]>()
  const roots: XenqWebNode[] = []
  for (const node of document.nodes) {
    if (node.parentId) {
      const items = children.get(node.parentId) ?? []
      items.push(node)
      children.set(node.parentId, items)
    } else roots.push(node)
  }
  const markup = roots.map(node => renderNode(node, children, 0)).join('')
  const title = escapeHtml(document.title)
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'none'; connect-src 'none'; img-src data:; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com"><title>${title}</title><style>@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');\n${baseStyles}\n${renderStyles(document.styles)}</style></head><body><main class="xenq-paint-page">${markup}</main></body></html>`
}
