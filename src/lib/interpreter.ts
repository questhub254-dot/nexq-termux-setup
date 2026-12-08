export type RunResult = { output: string[]; error?: string }
const MAX_SOURCE_CHARS = 250_000
const MAX_OUTPUT_LINES = 1_000

function unquote(value: string): string {
  const v = value.trim()
  if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) {
    return v.slice(1, -1).replace(/\\n/g, '\n').replace(/\\"/g, '"').replace(/\\\\/g, '\\')
  }
  return v
}

/** Tiny browser-only prototype. It intentionally supports only declarations and zha output. */
export function runXenq(source: string): RunResult {
  if (source.length > MAX_SOURCE_CHARS) {
    return { output: [], error: `Source exceeds the ${MAX_SOURCE_CHARS.toLocaleString()} character execution limit.` }
  }
  const vars = Object.create(null) as Record<string, string | number | boolean>
  const output: string[] = []
  const lines = source.split(/\r?\n/)
  try {
    for (let i = 0; i < lines.length; i++) {
      const raw = lines[i].trim()
      if (!raw || raw.startsWith('//')) continue

      const decl = raw.match(/^(qen|thar)\s+([A-Za-z_][\w]*)\s*:\s*(Text|Int|Float|Bool)\s+@VEX\s+(.+)$/)
      if (decl) {
        const [, , name, type, expression] = decl
        const valueText = expression.trim()
        let value: string | number | boolean
        if (type === 'Text') value = unquote(valueText)
        else if (type === 'Int' || type === 'Float') {
          const n = Number(valueText)
          if (!Number.isFinite(n)) throw new Error(`Line ${i + 1}: ${name} must be a valid ${type}.`)
          if (type === 'Int' && !Number.isInteger(n)) throw new Error(`Line ${i + 1}: ${name} must be an integer.`)
          value = n
        } else {
          if (!['true', 'false'].includes(valueText)) throw new Error(`Line ${i + 1}: ${name} must be true or false.`)
          value = valueText === 'true'
        }
        vars[name] = value
        continue
      }

      const print = raw.match(/^zha\s+@ITH\s+(.+?)\s+@ORU\s*;?$/)
      if (print) {
        if (output.length >= MAX_OUTPUT_LINES) throw new Error(`Output exceeded the ${MAX_OUTPUT_LINES.toLocaleString()} line limit.`)
        const expr = print[1].trim()
        if (Object.prototype.hasOwnProperty.call(vars, expr)) output.push(String(vars[expr]))
        else if (/^["']/.test(expr)) output.push(unquote(expr))
        else output.push(expr)
        continue
      }

      throw new Error(`Line ${i + 1}: unsupported statement in this XENQ prototype: ${raw}`)
    }
    return { output }
  } catch (e) {
    return { output, error: e instanceof Error ? e.message : 'Unknown interpreter error' }
  }
}
