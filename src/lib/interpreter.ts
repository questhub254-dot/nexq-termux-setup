import { compilePaint, isPaintCommand, type PaintCommand, type PaintDiagnostic } from './paint'
import type { XenqToken } from './xenqSyntax'
import { tokenizeLine } from './xenqSyntax'
import type { XenqWebDocument, XenqWebKind, XenqWebNode } from './paintRenderer'

export type XenqDiagnostic = PaintDiagnostic & { kind: 'code' | 'paint' | 'web' }
export type XenqResult = { output: string[]; diagnostics: XenqDiagnostic[]; document: XenqWebDocument }
export type RunResult = XenqResult & { error?: string }

const MAX_SOURCE_CHARS = 250_000
const MAX_LINES = 5_000
const MAX_OUTPUT_LINES = 1_000
const MAX_WEB_NODES = 300
const identifier = /^[A-Za-z][A-Za-z0-9_-]{0,47}$/
const variableIdentifier = /^[A-Za-z_]\w*$/
const types = new Set(['Text', 'Int', 'Float', 'Bool'])
const webKinds = new Set<XenqWebKind>(['container', 'heading', 'paragraph', 'button'])

function diagnostic(kind: XenqDiagnostic['kind'], line: number, token: XenqToken | undefined, message: string, severity: 'error' | 'warning' = 'error'): XenqDiagnostic {
  return { kind, line, column: token?.column ?? 1, message, severity }
}

function parseDeclaration(tokens: XenqToken[], line: number, variables: Record<string, string | number | boolean>, diagnostics: XenqDiagnostic[]): boolean {
  if (!['qen', 'thar'].includes(tokens[0]?.value.toLowerCase() ?? '')) return false
  const [, nameToken, colon, typeToken, vexToken, valueToken, ...extra] = tokens
  if (!nameToken || !colon || !typeToken || !vexToken || !valueToken || extra.length || colon.value !== ':' || vexToken.value.toUpperCase() !== '@VEX' || !types.has(typeToken.value) || !variableIdentifier.test(nameToken.value) || nameToken.quoted) {
    diagnostics.push(diagnostic('code', line, tokens[0], 'Declaration syntax: qen name : Text @VEX "value" (types: Text, Int, Float, Bool).'))
    return true
  }
  let value: string | number | boolean
  if (typeToken.value === 'Text') {
    if (!valueToken.quoted) { diagnostics.push(diagnostic('code', line, valueToken, 'Text declarations need a quoted string.')); return true }
    value = valueToken.value
  } else if (typeToken.value === 'Int' || typeToken.value === 'Float') {
    if (valueToken.quoted || !/^-?\d+(?:\.\d+)?$/.test(valueToken.value)) { diagnostics.push(diagnostic('code', line, valueToken, `${nameToken.value} must be a valid ${typeToken.value}.`)); return true }
    const numeric = Number(valueToken.value)
    if (!Number.isFinite(numeric) || (typeToken.value === 'Int' && !Number.isInteger(numeric))) { diagnostics.push(diagnostic('code', line, valueToken, `${nameToken.value} must be a valid ${typeToken.value}.`)); return true }
    value = numeric
  } else {
    if (valueToken.quoted || !['true', 'false'].includes(valueToken.value)) { diagnostics.push(diagnostic('code', line, valueToken, `${nameToken.value} must be true or false.`)); return true }
    value = valueToken.value === 'true'
  }
  variables[nameToken.value] = value
  return true
}

function parseWeb(tokens: XenqToken[], line: number, nodes: XenqWebNode[], page: { title: string }, diagnostics: XenqDiagnostic[]): boolean {
  if (tokens[0]?.value.toLowerCase() !== 'web') return false
  const subtype = tokens[1]?.value.toLowerCase()
  if (subtype === 'page') {
    const title = tokens[2]?.quoted ? tokens[2].value : undefined
    if (tokens.length !== 3 || title === undefined) diagnostics.push(diagnostic('web', line, tokens[0], 'Use `web page "Page title"` to name the preview page.'))
    else page.title = title.slice(0, 120)
    return true
  }
  if (!subtype || !webKinds.has(subtype as XenqWebKind)) {
    diagnostics.push(diagnostic('web', line, tokens[1] ?? tokens[0], 'Supported WEB elements are container, heading, paragraph, and button.'))
    return true
  }
  const kind = subtype as XenqWebKind
  const idToken = tokens[2]
  const hasParent = tokens.length === (kind === 'container' ? 5 : 6)
  const validLength = kind === 'container' ? tokens.length === 3 || tokens.length === 5 : tokens.length === 4 || tokens.length === 6
  const textToken = kind === 'container' ? undefined : tokens[3]
  const parentOffset = kind === 'container' ? 3 : 4
  const beforeParent = hasParent ? tokens[parentOffset] : undefined
  const parentToken = hasParent ? tokens[parentOffset + 1] : undefined
  const text = textToken?.quoted ? textToken.value : undefined
  const valid = validLength && Boolean(idToken) && !idToken?.quoted && identifier.test(idToken?.value ?? '') &&
    (kind === 'container' || text !== undefined) && (!hasParent || (beforeParent?.value === 'in' && Boolean(parentToken) && !parentToken?.quoted && identifier.test(parentToken?.value ?? '')))
  if (!valid) {
    const example = kind === 'container' ? '`web container id` or `web container id in parent`' : `\`web ${kind} id "text"\` or \`web ${kind} id "text" in parent\``
    diagnostics.push(diagnostic('web', line, tokens[0], `Use ${example}.`))
    return true
  }
  if (idToken!.value === 'page') {
    diagnostics.push(diagnostic('web', line, idToken, 'The element ID "page" is reserved for global PAINT styles.'))
    return true
  }
  if (nodes.length >= MAX_WEB_NODES) { diagnostics.push(diagnostic('web', line, tokens[0], `A page can contain at most ${MAX_WEB_NODES} elements.`)); return true }
  if (nodes.some(node => node.id === idToken!.value)) { diagnostics.push(diagnostic('web', line, idToken, `Element id "${idToken!.value}" is already in use.`)); return true }
  nodes.push({ id: idToken!.value, kind, text: text ?? '', ...(parentToken ? { parentId: parentToken.value } : {}) })
  return true
}

function validateWebTree(nodes: XenqWebNode[], diagnostics: XenqDiagnostic[], lineById: Map<string, number>): void {
  const byId = new Map(nodes.map(node => [node.id, node]))
  for (const node of nodes) {
    if (node.parentId && !byId.has(node.parentId)) diagnostics.push(diagnostic('web', lineById.get(node.id) ?? 1, undefined, `Parent "${node.parentId}" for "${node.id}" does not exist.`))
    else if (node.parentId && byId.get(node.parentId)?.kind !== 'container') diagnostics.push(diagnostic('web', lineById.get(node.id) ?? 1, undefined, `Parent "${node.parentId}" must be a container.`))
    let depth = 0
    let parent = node.parentId
    const seen = new Set([node.id])
    while (parent && byId.has(parent)) {
      if (seen.has(parent)) { diagnostics.push(diagnostic('web', lineById.get(node.id) ?? 1, undefined, `Element nesting contains a cycle involving "${parent}".`)); break }
      seen.add(parent); depth++
      if (depth > 12) { diagnostics.push(diagnostic('web', lineById.get(node.id) ?? 1, undefined, 'Element nesting is limited to 12 levels.')); break }
      parent = byId.get(parent)?.parentId
    }
  }
}

/** Parse existing XENQ declarations/output plus safe WEB nodes and PAINT instructions. */
export function interpretXenq(source: string): XenqResult {
  const variables = Object.create(null) as Record<string, string | number | boolean>
  const output: string[] = []
  const diagnostics: XenqDiagnostic[] = []
  const nodes: XenqWebNode[] = []
  const nodeLines = new Map<string, number>()
  const paintCommands: PaintCommand[] = []
  const page = { title: 'XENQ PAINT Preview' }
  const emptyStyles = Object.create(null) as XenqWebDocument['styles']
  if (source.length > MAX_SOURCE_CHARS) return { output, diagnostics: [diagnostic('code', 1, undefined, `Source exceeds the ${MAX_SOURCE_CHARS.toLocaleString()} character limit.`)], document: { title: page.title, nodes, styles: emptyStyles } }
  const lines = source.split(/\r?\n/)
  if (lines.length > MAX_LINES) return { output, diagnostics: [diagnostic('code', MAX_LINES + 1, undefined, `Programs are limited to ${MAX_LINES.toLocaleString()} lines.`)], document: { title: page.title, nodes, styles: emptyStyles } }

  for (let index = 0; index < lines.length; index++) {
    const lineNumber = index + 1
    const { tokens, error } = tokenizeLine(lines[index])
    if (error) { diagnostics.push(diagnostic('code', lineNumber, undefined, error)); continue }
    if (!tokens.length) continue
    const first = tokens[0].value.toLowerCase()
    if (parseDeclaration(tokens, lineNumber, variables, diagnostics)) continue
    if (first === 'zha') {
      const valueTokens = tokens.slice(2, -1)
      if (tokens.length < 4 || tokens[1]?.value.toUpperCase() !== '@ITH' || tokens[tokens.length - 1]?.value.replace(/;$/, '').toUpperCase() !== '@ORU' || !valueTokens.length) {
        diagnostics.push(diagnostic('code', lineNumber, tokens[0], 'Output syntax: zha @ITH value @ORU.'))
      } else if (output.length >= MAX_OUTPUT_LINES) {
        diagnostics.push(diagnostic('code', lineNumber, tokens[0], `Output is limited to ${MAX_OUTPUT_LINES.toLocaleString()} lines.`))
      } else if (valueTokens.length === 1 && valueTokens[0].quoted) output.push(valueTokens[0].value)
      else if (valueTokens.length === 1 && Object.prototype.hasOwnProperty.call(variables, valueTokens[0].value)) output.push(String(variables[valueTokens[0].value]))
      else output.push(valueTokens.map(token => token.quoted ? `"${token.value}"` : token.value).join(' '))
      continue
    }
    const nodeCountBeforeWebStatement = nodes.length
    if (parseWeb(tokens, lineNumber, nodes, page, diagnostics)) {
      const idToken = tokens[2]
      if (idToken && nodes.length > nodeCountBeforeWebStatement) nodeLines.set(idToken.value, lineNumber)
      continue
    }
    if (isPaintCommand(first)) { paintCommands.push({ tokens, line: lineNumber }); continue }
    diagnostics.push(diagnostic('code', lineNumber, tokens[0], `Unknown XENQ statement "${tokens[0].value}".`))
  }

  validateWebTree(nodes, diagnostics, nodeLines)
  const { styles, diagnostics: paintDiagnostics } = compilePaint(paintCommands, new Set(['page', ...nodes.map(node => node.id)]))
  diagnostics.push(...paintDiagnostics.map(item => ({ ...item, kind: 'paint' as const })))
  return { output, diagnostics, document: { title: page.title, nodes, styles } }
}

/** Backward-compatible runtime API; existing callers still receive a concise error string. */
export function runXenq(source: string): RunResult {
  const result = interpretXenq(source)
  const firstError = result.diagnostics.find(item => item.severity === 'error')
  return { ...result, ...(firstError ? { error: `${firstError.kind.toUpperCase()} line ${firstError.line}: ${firstError.message}` } : {}) }
}
