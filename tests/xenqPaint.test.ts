import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'
import { interpretXenq, runXenq } from '../src/lib/interpreter.ts'
import { paintLandingPageExample } from '../src/lib/paintExample.ts'
import { renderPaintDocument } from '../src/lib/paintRenderer.ts'
import { highlightLine } from '../src/lib/xenqSyntax.ts'

const errors = (source: string) => interpretXenq(source).diagnostics.filter(item => item.severity === 'error')

test('parses the complete landing page and renders real styled elements', async () => {
  const source = await readFile(new URL('../examples/paint-landing-page.xq', import.meta.url), 'utf8')
  const result = interpretXenq(source)
  assert.deepEqual(result.diagnostics.filter(item => item.severity === 'error'), [])
  assert.equal(result.document.nodes.length, 6)
  assert.equal(result.document.styles.page?.backgroundColor, '#10101c')
  assert.equal(result.document.styles.title?.color, '#ff3399')
  assert.equal(result.document.styles.panel?.borderRadius, '18px')
  assert.equal(result.document.styles.title?.textShadow, '0 0 24px #ff3399')
  const html = renderPaintDocument(result.document)
  assert.match(html, /<h1[^>]*data-xenq-id="title"/)
  assert.match(html, /<button type="button"[^>]*data-xenq-id="launch"/)
  assert.match(html, /background-color:#10101c/)
  assert.match(html, /script-src 'none'/)
})

test('keeps existing XENQ declaration and output statements working', () => {
  const result = runXenq('qen name : Text @VEX "XENQ"\nzha @ITH name @ORU;\nzha @ITH plain @ORU')
  assert.deepEqual(result.output, ['XENQ', 'plain'])
  assert.equal(result.error, undefined)
})

test('accepts all documented PAINT property commands and validates their normalized output', () => {
  const result = interpretXenq(`web container box
rang box "#abcd"
back "#10101c"
size box 20
font box "Arial"
align box left
space box padding 15
glow box "#ff3399"
bord box "#393950" 2
width box 80%
height box auto
round box 8
opacity box 0.75
shadow box "#000000" 20
display box grid
position box relative`)
  assert.deepEqual(result.diagnostics.filter(item => item.severity === 'error'), [])
  assert.equal(result.document.styles.page?.backgroundColor, '#10101c')
  assert.deepEqual({ ...result.document.styles.box }, {
    color: '#abcd', fontSize: '20px', fontFamily: 'Arial, sans-serif', textAlign: 'left', padding: '15px',
    textShadow: '0 0 18px #ff3399', border: '2px solid #393950', width: '80%', height: 'auto', borderRadius: '8px',
    opacity: '0.75', boxShadow: '0 0 20px #000000', display: 'grid', position: 'relative',
  })
})

test('accepts declarations with or without whitespace around the colon', () => {
  const result = runXenq('qen _name:Text @VEX "XENQ"\nzha @ITH _name @ORU')
  assert.deepEqual(result.output, ['XENQ'])
  assert.equal(result.error, undefined)
})

test('applies styles only to the named target and supports multiple elements', () => {
  const result = interpretXenq('web heading first "One"\nweb paragraph second "Two"\nrang first "#ff3399"\nsize second 18')
  assert.deepEqual(errors('web heading first "One"\nweb paragraph second "Two"\nrang first "#ff3399"\nsize second 18'), [])
  assert.equal(result.document.styles.first?.color, '#ff3399')
  assert.equal(result.document.styles.first?.fontSize, undefined)
  assert.equal(result.document.styles.second?.fontSize, '18px')
  assert.equal(result.document.styles.second?.color, undefined)
})

test('rejects unknown targets, unsafe values, and unsupported CSS without rendering them', () => {
  const result = interpretXenq('web heading title "Safe text"\nsize absent 20\nrang title "red; background:url(javascript:alert(1))"\ndisplay title flexbox')
  const paintErrors = result.diagnostics.filter(item => item.kind === 'paint' && item.severity === 'error')
  assert.equal(paintErrors.length, 3)
  assert.match(paintErrors[0].message, /Unknown target/)
  assert.equal(result.document.styles.title?.color, undefined)
  assert.equal(result.document.styles.title?.display, undefined)
})

test('reports conflicting values and keeps the last valid style', () => {
  const result = interpretXenq('web heading title "Title"\nrang title "#ffffff"\nrang title "#ff3399"')
  assert.equal(result.document.styles.title?.color, '#ff3399')
  assert.equal(result.diagnostics.filter(item => item.severity === 'warning').length, 1)
})

test('rejects malformed WEB nesting and duplicate IDs', () => {
  const result = interpretXenq('web paragraph text "Not a container"\nweb heading title "Title" in text\nweb heading title "Duplicate"')
  assert.ok(result.diagnostics.some(item => item.kind === 'web' && /must be a container/.test(item.message)))
  assert.ok(result.diagnostics.some(item => item.kind === 'web' && /already in use/.test(item.message)))
})

test('escapes user-authored text and never emits executable source markup', () => {
  const result = interpretXenq('web paragraph note "<img src=x onerror=alert(1)>"')
  const html = renderPaintDocument(result.document)
  assert.match(html, /&lt;img src=x onerror=alert\(1\)&gt;/)
  assert.doesNotMatch(html, /<img src=x/)
  assert.doesNotMatch(html, /<script/i)
})

test('highlights PAINT statements and the shipped example remains the Studio starter', () => {
  assert.ok(highlightLine('rang title "#ff3399"').some(part => part.kind === 'paint'))
  assert.ok(highlightLine('// paint comment').some(part => part.kind === 'comment'))
  assert.match(paintLandingPageExample, /web button launch/)
})

test('the web app manual multi-section sample is valid for the current renderer', async () => {
  const manual = await readFile(new URL('../XENQ_WEB_APP_MANUAL.md', import.meta.url), 'utf8')
  const example = manual.match(/```xenq\r?\n([\s\S]*?)\r?\n```/)?.[1]
  assert.ok(example, 'manual should contain a fenced XENQ sample')
  assert.deepEqual(errors(example), [])
  assert.equal(interpretXenq(example).document.nodes.length, 15)
})

test('Termux multi-page example declares all requested routes and navigation links', async () => {
  const source = await readFile(new URL('../examples/five-page-workspace/main.xq', import.meta.url), 'utf8')
  for (const page of ['login', 'dashboard', 'profile', 'notepad', 'trash']) {
    assert.match(source, new RegExp(`^web page ${page} `, 'm'), `missing route ${page}`)
  }
  for (const destination of ['login', 'dashboard', 'profile', 'notepad', 'trash']) {
    assert.match(source, new RegExp(`web link \\w+ ".*" to ${destination} in`), `missing internal link to ${destination}`)
  }
})
