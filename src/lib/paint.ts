import type { XenqToken } from './xenqSyntax'

export type PaintProperty =
  | 'color' | 'backgroundColor' | 'fontSize' | 'fontFamily' | 'textAlign' | 'marginBottom'
  | 'padding' | 'gap' | 'textShadow' | 'border' | 'borderRadius' | 'width' | 'height'
  | 'opacity' | 'boxShadow' | 'display' | 'position'
export type PaintStyles = Record<string, Partial<Record<PaintProperty, string>>>
export type PaintDiagnostic = { line: number; column: number; message: string; severity: 'error' | 'warning' }
export type PaintCommand = { tokens: XenqToken[]; line: number }

const colorNames = new Set(['black', 'white', 'red', 'green', 'blue', 'yellow', 'orange', 'purple', 'pink', 'gray', 'grey', 'transparent'])
const fontStacks: Record<string, string> = {
  'Orbitron': 'Orbitron, "Space Grotesk", sans-serif',
  'Space Grotesk': '"Space Grotesk", sans-serif',
  'DM Mono': '"DM Mono", monospace',
  'Arial': 'Arial, sans-serif',
  'Georgia': 'Georgia, serif',
  'system-ui': 'system-ui, sans-serif',
  'sans-serif': 'sans-serif',
  'serif': 'serif',
  'monospace': 'monospace',
}
const cssProperties = new Set<PaintProperty>([
  'color', 'backgroundColor', 'fontSize', 'fontFamily', 'textAlign', 'marginBottom', 'padding', 'gap',
  'textShadow', 'border', 'borderRadius', 'width', 'height', 'opacity', 'boxShadow', 'display', 'position',
])

export function paintCommandNames(): string[] {
  return ['rang', 'back', 'size', 'font', 'align', 'space', 'glow', 'bord', 'width', 'height', 'round', 'opacity', 'shadow', 'display', 'position']
}

export function isPaintCommand(name: string): boolean {
  return paintCommandNames().includes(name.toLowerCase())
}

function isSafeColor(value: string): boolean {
  return /^(#[\da-f]{3}|#[\da-f]{4}|#[\da-f]{6}|#[\da-f]{8})$/i.test(value) || colorNames.has(value.toLowerCase())
}

function numberValue(token: XenqToken | undefined, min: number, max: number): number | undefined {
  if (!token || token.quoted || !/^-?\d+(?:\.\d+)?$/.test(token.value)) return undefined
  const value = Number(token.value)
  return Number.isFinite(value) && value >= min && value <= max ? value : undefined
}

function dimensionValue(token: XenqToken | undefined): string | undefined {
  if (!token || token.quoted) return undefined
  if (token.value === 'auto') return 'auto'
  if (/^\d+(?:\.\d+)?%$/.test(token.value)) {
    const value = Number(token.value.slice(0, -1))
    return value <= 100 ? `${value}%` : undefined
  }
  const value = numberValue(token, 0, 2000)
  return value === undefined ? undefined : `${value}px`
}

function colorValue(token: XenqToken | undefined): string | undefined {
  if (!token || !token.quoted || !isSafeColor(token.value)) return undefined
  return token.value.toLowerCase()
}

function cssPx(value: number): string {
  return `${Number.isInteger(value) ? value : value.toFixed(2)}px`
}

function error(command: PaintCommand, message: string): PaintDiagnostic {
  return { line: command.line, column: command.tokens[0]?.column ?? 1, message, severity: 'error' }
}

export function compilePaint(commands: PaintCommand[], targets: Set<string>): { styles: PaintStyles; diagnostics: PaintDiagnostic[] } {
  const styles: PaintStyles = Object.create(null) as PaintStyles
  const diagnostics: PaintDiagnostic[] = []
  const assignedAt = new Map<string, number>()

  const assign = (target: string, property: PaintProperty, value: string, command: PaintCommand) => {
    if (!cssProperties.has(property)) return
    const key = `${target}.${property}`
    const previousLine = assignedAt.get(key)
    if (previousLine !== undefined) {
      diagnostics.push({ line: command.line, column: command.tokens[0]?.column ?? 1, severity: 'warning', message: `${property} replaces the value set on line ${previousLine}; the last valid value wins.` })
    }
    assignedAt.set(key, command.line)
    styles[target] ??= Object.create(null) as Partial<Record<PaintProperty, string>>
    styles[target][property] = value
  }

  for (const command of commands) {
    const [verbToken, ...args] = command.tokens
    const verb = verbToken.value.toLowerCase()
    let target: string
    let valueToken: XenqToken | undefined
    let property: PaintProperty
    let value: string | undefined
    let expected = ''

    if (verb === 'back' && args.length === 1) {
      target = 'page'; valueToken = args[0]; property = 'backgroundColor'
    } else {
      target = args[0]?.value ?? ''
      valueToken = args[1]
      property = 'color'
    }

    if (verb === 'back' || verb === 'rang') {
      if ((verb === 'back' && args.length !== 1 && args.length !== 2) || (verb === 'rang' && args.length !== 2)) {
        diagnostics.push(error(command, verb === 'back' ? 'Use `back "#color"` for the page or `back target "#color"`.' : 'Use `rang target "#color"`.'))
        continue
      }
      if (verb === 'back' && args.length === 2) { target = args[0].value; valueToken = args[1]; property = 'backgroundColor' }
      if (verb === 'rang') { target = args[0].value; valueToken = args[1]; property = 'color' }
      value = colorValue(valueToken)
      expected = 'a quoted safe color such as "#ff3399"'
    } else if (verb === 'size') {
      property = 'fontSize'
      const size = numberValue(args[1], 1, 160)
      value = size === undefined ? undefined : cssPx(size)
      expected = 'a font size from 1 to 160 (pixels)'
    } else if (verb === 'font') {
      property = 'fontFamily'
      value = args[1]?.quoted ? fontStacks[args[1].value] : undefined
      expected = `a supported quoted font: ${Object.keys(fontStacks).join(', ')}`
    } else if (verb === 'align') {
      property = 'textAlign'
      value = ['left', 'center', 'right', 'justify'].includes(args[1]?.value ?? '') ? args[1].value : undefined
      expected = 'left, center, right, or justify'
    } else if (verb === 'space') {
      const kind = args.length === 3 ? args[1].value : 'margin'
      const amountToken = args.length === 3 ? args[2] : args[1]
      const amount = numberValue(amountToken, 0, 500)
      property = kind === 'padding' ? 'padding' : kind === 'gap' ? 'gap' : 'marginBottom'
      value = amount === undefined || !['margin', 'padding', 'gap'].includes(kind) ? undefined : cssPx(amount)
      expected = 'an optional margin, padding, or gap followed by a number from 0 to 500'
      if (args.length !== 2 && args.length !== 3) value = undefined
    } else if (verb === 'glow' || verb === 'shadow') {
      const color = colorValue(args[1])
      const blur = args.length === 3 ? numberValue(args[2], 0, 100) : 18
      property = verb === 'glow' ? 'textShadow' : 'boxShadow'
      value = color && blur !== undefined ? `0 0 ${cssPx(blur)} ${color}` : undefined
      expected = `a quoted safe color and optional blur from 0 to 100`
      if (args.length < 2 || args.length > 3) value = undefined
    } else if (verb === 'bord') {
      const color = colorValue(args[1])
      const borderWidth = args.length === 3 ? numberValue(args[2], 0, 20) : 1
      property = 'border'
      value = color && borderWidth !== undefined ? `${cssPx(borderWidth)} solid ${color}` : undefined
      expected = 'a quoted safe color and optional border width from 0 to 20'
      if (args.length < 2 || args.length > 3) value = undefined
    } else if (verb === 'width' || verb === 'height') {
      property = verb
      value = dimensionValue(args[1])
      expected = 'a number from 0 to 2000 pixels, a percentage from 0% to 100%, or auto'
    } else if (verb === 'round') {
      property = 'borderRadius'
      const radius = numberValue(args[1], 0, 100)
      value = radius === undefined ? undefined : cssPx(radius)
      expected = 'a corner radius from 0 to 100 pixels'
    } else if (verb === 'opacity') {
      property = 'opacity'
      const opacity = numberValue(args[1], 0, 1)
      value = opacity === undefined ? undefined : String(opacity)
      expected = 'a number from 0 to 1'
    } else if (verb === 'display') {
      property = 'display'
      value = ['block', 'inline', 'inline-block', 'flex', 'grid', 'none'].includes(args[1]?.value ?? '') ? args[1].value : undefined
      expected = 'block, inline, inline-block, flex, grid, or none'
    } else if (verb === 'position') {
      property = 'position'
      value = ['static', 'relative', 'absolute', 'sticky'].includes(args[1]?.value ?? '') ? args[1].value : undefined
      expected = 'static, relative, absolute, or sticky'
    } else {
      diagnostics.push(error(command, `Unknown PAINT command "${verbToken.value}".`))
      continue
    }

    const isGlobalBack = verb === 'back' && args.length === 1
    const targetToken = isGlobalBack ? undefined : args[0]
    if (!isGlobalBack && (!targetToken || targetToken.quoted || !/^[A-Za-z][A-Za-z0-9_-]{0,47}$/.test(target))) {
      diagnostics.push(error(command, 'Target names must start with a letter and contain only letters, numbers, underscores, or hyphens.'))
      continue
    }
    if (!isGlobalBack && !targets.has(target)) {
      diagnostics.push(error(command, `Unknown target "${target}". Declare it with a supported WEB element before styling it.`))
      continue
    }
    const stringArgumentIndex = ['rang', 'glow', 'shadow', 'bord'].includes(verb) || (verb === 'back' && args.length === 2) || verb === 'font'
      ? 1
      : verb === 'back' ? 0 : -1
    if (args.some((token, index) => token.quoted && index !== stringArgumentIndex)) {
      diagnostics.push(error(command, 'Only string arguments such as colors and font names may be quoted.'))
      continue
    }
    const validCount = verb === 'back' ? args.length === 1 || args.length === 2
      : verb === 'space' ? args.length === 2 || args.length === 3
        : ['glow', 'shadow', 'bord'].includes(verb) ? args.length >= 2 && args.length <= 3
          : args.length === 2
    if (!validCount) {
      diagnostics.push(error(command, `Invalid arguments. Expected ${expected}.`))
      continue
    }
    if (value === undefined) {
      diagnostics.push(error(command, `Invalid value. Expected ${expected}.`))
      continue
    }
    assign(target, property, value, command)
  }

  return { styles, diagnostics }
}
