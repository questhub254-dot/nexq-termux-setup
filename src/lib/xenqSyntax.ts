export type XenqToken = {
  value: string
  quoted: boolean
  column: number
}

export type TokenizeResult = { tokens: XenqToken[]; error?: string }

/** Tokenizes one XENQ statement; quoted strings may contain whitespace and escaped quotes. */
export function tokenizeLine(line: string): TokenizeResult {
  const tokens: XenqToken[] = []
  let index = 0

  while (index < line.length) {
    while (/\s/.test(line[index] ?? '') && index < line.length) index++
    if (index >= line.length || line.startsWith('//', index)) break

    const column = index + 1
    const first = line[index]
    if (first === ':') {
      tokens.push({ value: ':', quoted: false, column })
      index++
      continue
    }
    if (first === '"' || first === "'") {
      const quote = first
      index++
      let value = ''
      let closed = false
      while (index < line.length) {
        const character = line[index]
        if (character === '\\') {
          const next = line[index + 1]
          if (next === undefined) { index++; break }
          if (next === 'n') value += '\n'
          else if (next === 'r') value += '\r'
          else if (next === 't') value += '\t'
          else value += next
          index += 2
        } else if (character === quote) {
          index++
          closed = true
          break
        } else {
          value += character
          index++
        }
      }
      if (!closed) return { tokens, error: `Unclosed string beginning at column ${column}.` }
      tokens.push({ value, quoted: true, column })
      if (index < line.length && !/\s/.test(line[index]) && !line.startsWith('//', index)) {
        return { tokens, error: `Expected whitespace after the string at column ${index + 1}.` }
      }
      continue
    }

    const start = index
    while (index < line.length && !/\s|:/.test(line[index]) && !line.startsWith('//', index)) index++
    tokens.push({ value: line.slice(start, index), quoted: false, column })
    if (line.startsWith('//', index)) break
  }

  return { tokens }
}

const PAINT_WORDS = new Set([
  'rang', 'back', 'size', 'font', 'align', 'space', 'glow', 'bord', 'width', 'height',
  'round', 'opacity', 'shadow', 'display', 'position',
])
const WEB_WORDS = new Set(['page', 'container', 'heading', 'paragraph', 'button'])

export type HighlightKind = 'command' | 'paint' | 'web' | 'string' | 'number' | 'comment' | 'keyword' | 'plain'

/** Small lexer-backed highlighter shared with the language parser. */
export function highlightLine(line: string): Array<{ text: string; kind: HighlightKind }> {
  const commentIndex = findComment(line)
  const code = commentIndex < 0 ? line : line.slice(0, commentIndex)
  const comment = commentIndex < 0 ? '' : line.slice(commentIndex)
  const result = tokenizeLine(code)
  if (result.error) return [{ text: line, kind: 'plain' }]
  const tokens = result.tokens
  if (!tokens.length) return comment ? [{ text: comment, kind: 'comment' }] : [{ text: line, kind: 'plain' }]
  const statement = tokens[0].value.toLowerCase()
  let cursor = 0
  const parts: Array<{ text: string; kind: HighlightKind }> = []
  for (let index = 0; index < tokens.length; index++) {
    const token = tokens[index]
    const before = code.slice(cursor, token.column - 1)
    if (before) parts.push({ text: before, kind: 'plain' })
    let kind: HighlightKind = 'plain'
    if (token.quoted) kind = 'string'
    else if (index === 0) kind = statement === 'web' ? 'web' : PAINT_WORDS.has(statement) ? 'paint' : ['qen', 'thar', 'zha'].includes(statement) ? 'command' : 'plain'
    else if (/^\d+(?:\.\d+)?%?$/.test(token.value)) kind = 'number'
    else if (['@VEX', '@ITH', '@ORU'].includes(token.value.toUpperCase()) || ['Text', 'Int', 'Float', 'Bool', 'in'].includes(token.value)) kind = 'keyword'
    else if (statement === 'web' && WEB_WORDS.has(token.value.toLowerCase())) kind = 'keyword'
    else if (statement === 'web' && WEB_WORDS.has(tokens[1]?.value.toLowerCase() ?? '') && index === 1) kind = 'keyword'
    parts.push({ text: code.slice(token.column - 1, token.column - 1 + (token.quoted ? quotedLengthAt(code, token.column - 1) : token.value.length)), kind })
    cursor = token.column - 1 + (token.quoted ? quotedLengthAt(code, token.column - 1) : token.value.length)
  }
  if (cursor < code.length) parts.push({ text: code.slice(cursor), kind: 'plain' })
  if (comment) parts.push({ text: comment, kind: 'comment' })
  return parts
}

function quotedLengthAt(source: string, start: number): number {
  const quote = source[start]
  let index = start + 1
  while (index < source.length) {
    if (source[index] === '\\') index += 2
    else if (source[index++] === quote) break
  }
  return index - start
}

function findComment(source: string): number {
  let quote = ''
  for (let i = 0; i < source.length; i++) {
    const char = source[i]
    if (quote) {
      if (char === '\\') i++
      else if (char === quote) quote = ''
    } else if (char === '"' || char === "'") quote = char
    else if (char === '/' && source[i + 1] === '/') return i
  }
  return -1
}
