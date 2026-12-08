import { useEffect, useMemo, useRef, useState } from 'react'
import type { ChangeEvent, FormEvent, KeyboardEvent, UIEvent } from 'react'
import { supabase, isSupabaseConfigured, supabaseConfigError } from './lib/supabase'
import type { AuthError, User } from '@supabase/supabase-js'
import { Activity, BookOpen, ChevronDown, Cloud, Code2, Database, FileCode2, Folder, Keyboard, LogOut, Menu, MonitorPlay, Play, Plus, RefreshCw, Save, Settings, Shield, Terminal, X } from 'lucide-react'
import { interpretXenq } from './lib/interpreter'
import { paintLandingPageExample } from './lib/paintExample'
import { renderPaintDocument } from './lib/paintRenderer'
import { highlightLine } from './lib/xenqSyntax'

type Workspace = { id: string; name: string; visibility: 'public' | 'private'; owner_id: string }
type Project = { id: string; name: string; workspace_id: string; owner_id: string }
type ProjectFile = { id: string; filename: string; content: string; project_id: string }

const initialCode = paintLandingPageExample
const glyphs = [
  ['NUL', '◇'], ['VEX', '⟐'], ['KOR', '⌬'], ['ZUL', '⋈'], ['ITH', '⟡'], ['ORU', '⧖'],
  ['SHA', '◈'], ['KETH', '⤺'], ['NEX', '⇢'], ['YUL', '∧'], ['VEK', '∨'], ['NOTH', '¬'],
  ['QEN', '⊙'], ['ZHA', '≋'], ['SHEL', '⫶'], ['THAR', '▱'], ['SOV', '⬡'], ['MIRA', '⌗']
] as const
const MAX_SOURCE_CHARS = 250_000
const MAX_LOCAL_FILE_BYTES = 1_000_000

function sanitizeName(value: string, maxLength = 80): string {
  return value.replace(/[\u0000-\u001f\u007f]/g, '').replace(/\s+/g, ' ').trim().slice(0, maxLength)
}

function sanitizeFilename(value: string): string {
  return value.replace(/[\\/:*?"<>|\u0000-\u001f\u007f]/g, '').trim().slice(0, 100)
}

function getAuthErrorMessage(error: AuthError, mode: 'login' | 'signup'): string {
  const detail = `${error.code ?? ''} ${error.message}`.toLowerCase()
  if (error.status === 429 || detail.includes('rate limit')) {
    return 'Too many authentication attempts. Wait a few minutes before trying again.'
  }
  if (mode === 'signup' && /signup.*disabled|signups.*disabled|email.*provider.*disabled/.test(detail)) {
    return 'Email sign-up is disabled for this Supabase project. Enable Email under Supabase Authentication → Providers.'
  }
  if (mode === 'signup' && /already registered|user_already_exists/.test(detail)) {
    return 'An account may already exist for these details. Try signing in instead.'
  }
  if (/weak_password|password.*(weak|short|minimum|length)/.test(detail)) {
    return 'Supabase rejected this password. Use a stronger password that meets the project’s password policy.'
  }
  if (/email.*(invalid|format)|email_address_invalid/.test(detail)) {
    return 'Supabase rejected the email format. Check the address and try again.'
  }
  if (error.status === 401 || error.status === 403) {
    return 'Supabase rejected the browser key. Verify the Vercel Supabase project URL and publishable key.'
  }
  if ((error.status ?? 0) >= 500) {
    return 'Supabase Auth is temporarily unavailable. Check the project’s Auth and email-delivery status, then retry.'
  }
  return mode === 'signup'
    ? `Supabase could not create the account (HTTP ${error.status || 'network error'}). Check Authentication → Providers → Email, the project’s password policy, and email-delivery settings.`
    : 'Email or password is incorrect. If this account requires email confirmation, check your inbox.'
}

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [authMode, setAuthMode] = useState<'login'|'signup'>('login')
  const [authBusy, setAuthBusy] = useState(false)
  const [authReady, setAuthReady] = useState(false)
  const [authMessage, setAuthMessage] = useState('')
  const [workspaces, setWorkspaces] = useState<Workspace[]>([])
  const [projects, setProjects] = useState<Project[]>([])
  const [files, setFiles] = useState<ProjectFile[]>([])
  const [activeWorkspace, setActiveWorkspace] = useState<Workspace | null>(null)
  const [activeProject, setActiveProject] = useState<Project | null>(null)
  const [activeFile, setActiveFile] = useState<ProjectFile | null>(null)
  const [code, setCode] = useState(initialCode)
  const [analysis, setAnalysis] = useState(() => interpretXenq(initialCode))
  const [filename, setFilename] = useState('main.xq')
  const [output, setOutput] = useState<string[]>(['XENQ runtime ready. Press Run to execute the current file.'])
  const [error, setError] = useState('')
  const [visibility, setVisibility] = useState<'private'|'public'>('private')
  const [busy, setBusy] = useState(false)
  const [cloudLoading, setCloudLoading] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [showKeyboard, setShowKeyboard] = useState(true)
  const [terminalOpen, setTerminalOpen] = useState(true)
  const [previewOpen, setPreviewOpen] = useState(true)
  const [previewDevice, setPreviewDevice] = useState<'desktop' | 'mobile'>('desktop')
  const [previewVersion, setPreviewVersion] = useState(0)
  const [notice, setNotice] = useState('Local editor ready')
  const editorRef = useRef<HTMLTextAreaElement | null>(null)
  const highlightRef = useRef<HTMLPreElement | null>(null)
  const [caps, setCaps] = useState(false)

  useEffect(() => {
    const timer = window.setTimeout(() => setAnalysis(interpretXenq(code)), 180)
    return () => window.clearTimeout(timer)
  }, [code])

  useEffect(() => {
    if (!supabase) { setAuthReady(true); return }
    let active = true
    const restoreTimeout = window.setTimeout(() => {
      if (active) {
        setAuthMessage('Session check timed out. You can still sign in again.')
        setAuthReady(true)
      }
    }, 12_000)
    const { data: listener } = supabase.auth.onAuthStateChange((_event, session) => {
      if (active) {
        window.clearTimeout(restoreTimeout)
        setUser(session?.user ?? null)
        setAuthReady(true)
      }
    })
    void supabase.auth.getSession().then(({ data, error }) => {
      if (!active) return
      window.clearTimeout(restoreTimeout)
      if (error) setAuthMessage('Could not restore your session. Please sign in again.')
      setUser(data.session?.user ?? null)
      setAuthReady(true)
    }).catch(() => {
      if (active) {
        window.clearTimeout(restoreTimeout)
        setAuthMessage('Could not restore your session. Please sign in again.')
        setAuthReady(true)
      }
    })
    return () => { active = false; window.clearTimeout(restoreTimeout); listener.subscription.unsubscribe() }
  }, [])

  useEffect(() => {
    let active = true
    if (!supabase || !user) {
      setWorkspaces([]); setProjects([]); setFiles([])
      setActiveWorkspace(null); setActiveProject(null); setActiveFile(null)
      setCloudLoading(false)
      return () => { active = false }
    }
    setCloudLoading(true)
    void (async () => {
      try {
        const { data, error } = await supabase.from('workspaces').select('id,name,visibility,owner_id').order('created_at', { ascending: false })
        if (!active) return
        if (error) {
          setNotice('Could not load workspaces. Check your connection and database permissions.')
          setWorkspaces([]); setActiveWorkspace(null)
        } else {
          const next = (data ?? []) as Workspace[]
          setWorkspaces(next)
          setActiveWorkspace(current => next.find(workspace => workspace.id === current?.id) ?? next[0] ?? null)
          if (!next.length) { setProjects([]); setActiveProject(null); setFiles([]); setActiveFile(null) }
        }
        setCloudLoading(false)
      } catch {
        if (active) {
        setNotice('Could not load workspaces. Check your connection and database permissions.')
        setCloudLoading(false)
        }
      }
    })()
    return () => { active = false }
  }, [user?.id])

  useEffect(() => {
    let active = true
    if (!supabase || !user || !activeWorkspace) {
      setProjects([]); setActiveProject(null); setFiles([]); setActiveFile(null)
      return () => { active = false }
    }
    setCloudLoading(true)
    setProjects([]); setActiveProject(null); setFiles([]); setActiveFile(null)
    void (async () => {
      try {
        const { data, error } = await supabase.from('projects').select('id,name,workspace_id,owner_id').eq('workspace_id', activeWorkspace.id).order('created_at', { ascending: false })
        if (!active) return
        if (error) {
          setNotice('Could not load projects. Check your connection and database permissions.')
          setProjects([])
        } else {
          const next = (data ?? []) as Project[]
          setProjects(next)
          setActiveProject(next[0] ?? null)
        }
        setCloudLoading(false)
      } catch {
        if (active) {
        setNotice('Could not load projects. Check your connection and database permissions.')
        setCloudLoading(false)
        }
      }
    })()
    return () => { active = false }
  }, [user?.id, activeWorkspace?.id])

  useEffect(() => {
    let active = true
    if (!supabase || !user || !activeProject) {
      setFiles([]); setActiveFile(null)
      return () => { active = false }
    }
    setCloudLoading(true)
    setFiles([]); setActiveFile(null); setFilename('main.xq'); setCode(initialCode)
    void (async () => {
      try {
        const { data, error } = await supabase.from('project_files').select('id,filename,content,project_id').eq('project_id', activeProject.id).order('filename')
        if (!active) return
        if (error) {
          setNotice('Could not load project files. Check your connection and database permissions.')
        } else {
          const next = (data ?? []) as ProjectFile[]
          setFiles(next)
          if (next[0]) {
            setActiveFile(next[0]); setFilename(sanitizeFilename(next[0].filename) || 'main.xq')
            setCode((next[0].content ?? '').slice(0, MAX_SOURCE_CHARS))
          }
        }
        setCloudLoading(false)
      } catch {
        if (active) {
        setNotice('Could not load project files. Check your connection and database permissions.')
        setCloudLoading(false)
        }
      }
    })()
    return () => { active = false }
  }, [user?.id, activeProject?.id])

  async function authenticate(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!supabase) return
    const normalizedEmail = email.trim().toLowerCase()
    if (normalizedEmail.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalizedEmail)) {
      setAuthMessage('Enter a valid email address.')
      return
    }
    if (password.length < 8 || password.length > 128) {
      setAuthMessage('Password must be between 8 and 128 characters.')
      return
    }
    setAuthBusy(true); setAuthMessage('')
    try {
      const result = authMode === 'signup'
        ? await supabase.auth.signUp({ email: normalizedEmail, password, options: { data: { display_name: normalizedEmail.split('@')[0].slice(0, 64) } } })
        : await supabase.auth.signInWithPassword({ email: normalizedEmail, password })
      if (result.error) setAuthMessage(getAuthErrorMessage(result.error, authMode))
      else if (authMode === 'signup' && !result.data.session) setAuthMessage('Account created. Check your email to confirm, then sign in.')
      else setAuthMessage('Authentication successful.')
    } catch {
      setAuthMessage('Authentication could not be completed. Check your connection and try again.')
    } finally {
      setAuthBusy(false)
    }
  }

  async function signOut() {
    if (!supabase) return
    try {
      const { error } = await supabase.auth.signOut()
      if (error) setNotice('Could not sign out. Please try again.')
    } catch {
      setNotice('Could not sign out. Please try again.')
    }
  }

  async function createWorkspace() {
    if (!supabase || !user) return
    const name = window.prompt('Workspace name', 'My XENQ Workspace')
    if (name === null) return
    const safeName = sanitizeName(name)
    if (!safeName) { setNotice('Workspace names must contain at least one visible character.'); return }
    try {
      const { data, error } = await supabase.from('workspaces').insert({ owner_id: user.id, name: safeName, visibility }).select('id,name,visibility,owner_id').single()
      if (error || !data) { setNotice('Workspace could not be created. Check your connection and database permissions.'); return }
      setWorkspaces(current => [data as Workspace, ...current]); setActiveWorkspace(data as Workspace); setActiveProject(null); setNotice('Workspace created')
    } catch {
      setNotice('Workspace could not be created. Check your connection and database permissions.')
    }
  }

  async function createProject() {
    if (!supabase || !user || !activeWorkspace) { setNotice('Create or select a workspace first'); return }
    if (activeWorkspace.owner_id !== user.id) { setNotice('Only the workspace owner can create projects here.'); return }
    const name = window.prompt('Project name', 'My First XENQ Project')
    if (name === null) return
    const safeName = sanitizeName(name)
    if (!safeName) { setNotice('Project names must contain at least one visible character.'); return }
    try {
      const { data, error } = await supabase.from('projects').insert({ workspace_id: activeWorkspace.id, owner_id: user.id, name: safeName }).select('id,name,workspace_id,owner_id').single()
      if (error || !data) { setNotice('Project could not be created. Check your connection and database permissions.'); return }
      setProjects(current => [data as Project, ...current]); setActiveProject(data as Project); setNotice('Project created')
    } catch {
      setNotice('Project could not be created. Check your connection and database permissions.')
    }
  }

  async function saveFile() {
    if (!supabase || !user || !activeProject) { setNotice('Sign in and select a cloud project to save online. Use Download for a local copy.'); return }
    if (activeProject.owner_id !== user.id) { setNotice('This public workspace is read-only. Download a local copy to make changes.'); return }
    const safeFilename = sanitizeFilename(filename)
    if (!safeFilename || safeFilename.length > 100) { setNotice('Use a valid filename of 1–100 characters.'); return }
    if (code.length > MAX_SOURCE_CHARS) { setNotice('The current file is too large to save.'); return }
    setBusy(true)
    try {
      const payload = { project_id: activeProject.id, filename: safeFilename, content: code }
      const { data, error } = await supabase.from('project_files').upsert(payload, { onConflict: 'project_id,filename' }).select('id,filename,content,project_id').single()
      if (error || !data) { setNotice('File could not be saved. Check your connection and database permissions.'); return }
      setActiveFile(data as ProjectFile); setFilename(safeFilename)
      setFiles(current => [data as ProjectFile, ...current.filter(file => file.id !== data.id)])
      setNotice('Saved to Supabase')
    } catch {
      setNotice('File could not be saved. Check your connection and database permissions.')
    } finally {
      setBusy(false)
    }
  }

  function runCode() {
    if (code.length > MAX_SOURCE_CHARS) {
      setError('Source exceeds the 250,000 character execution limit.')
      setOutput([]); setTerminalOpen(true)
      return
    }
    const result = interpretXenq(code)
    setAnalysis(result)
    setOutput(result.output.length ? result.output : ['Program finished with no output.'])
    const firstError = result.diagnostics.find(item => item.severity === 'error')
    setError(firstError ? `${firstError.kind.toUpperCase()} line ${firstError.line}: ${firstError.message}` : '')
    setTerminalOpen(true)
  }

  function syncHighlightScroll(e: UIEvent<HTMLTextAreaElement>) {
    if (highlightRef.current) {
      highlightRef.current.scrollTop = e.currentTarget.scrollTop
      highlightRef.current.scrollLeft = e.currentTarget.scrollLeft
    }
  }

  function downloadFile() {
    const blob = new Blob([code], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob); const a = document.createElement('a')
    const safeFilename = sanitizeFilename(filename) || 'main.xq'
    a.href = url; a.download = safeFilename.toLowerCase().endsWith('.xq') ? safeFilename : `${safeFilename}.xq`; a.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 0)
    setNotice('Downloaded local .xq file')
  }

  async function openLocalFile(e: ChangeEvent<HTMLInputElement>) {
    const input = e.currentTarget
    const file = input.files?.[0]
    if (!file) return
    try {
      const ext = file.name.split('.').pop()?.toLowerCase()
      if (!['xq', 'txt'].includes(ext ?? '') || file.size > MAX_LOCAL_FILE_BYTES) {
        setNotice('Choose a .xq or .txt file smaller than 1 MB.')
        return
      }
      const text = await file.text()
      if (text.length > MAX_SOURCE_CHARS) {
        setNotice('That file exceeds the 250,000 character editor limit.')
        return
      }
      setFilename(sanitizeFilename(file.name) || 'main.xq')
      setCode(text.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, ''))
      setActiveFile(null)
      setNotice(`Opened ${sanitizeFilename(file.name) || 'local file'}`)
    } catch {
      setNotice('The selected file could not be read.')
    } finally {
      input.value = ''
    }
  }

  function insertTextAtCursor(text: string) {
    const el = editorRef.current
    if (!el) { setCode(c => c + text); return }
    const start = el.selectionStart
    const end = el.selectionEnd
    const next = code.slice(0, start) + text + code.slice(end)
    if (next.length > MAX_SOURCE_CHARS) { setNotice('Editor limit reached (250,000 characters).'); return }
    setCode(next)
    requestAnimationFrame(() => {
      el.focus()
      const cursor = start + text.length
      el.setSelectionRange(cursor, cursor)
    })
  }

  function handleEditorKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Tab') {
      e.preventDefault()
      insertTextAtCursor('    ')
    }
  }

  function pressKeyboardKey(key: string) {
    if (key === 'SPACE') insertTextAtCursor(' ')
    else if (key === 'ENTER') insertTextAtCursor('\n')
    else if (key === 'TAB') insertTextAtCursor('    ')
    else if (key === 'BACKSPACE') {
      const el = editorRef.current
      if (!el) return
      const start = el.selectionStart, end = el.selectionEnd
      if (start !== end) insertTextAtCursor('')
      else if (start > 0) {
        const next = code.slice(0, start - 1) + code.slice(end)
        setCode(next)
        requestAnimationFrame(() => { el.focus(); el.setSelectionRange(start - 1, start - 1) })
      }
    } else if (key === 'CAPS') setCaps(v => !v)
    else if (key.startsWith('GLYPH:')) insertTextAtCursor(key.slice(6))
    else insertTextAtCursor(caps ? key.toUpperCase() : key.toLowerCase())
  }

  const lines = useMemo(() => code.split('\n').length, [code])
  const highlightedLines = useMemo(() => code.split('\n').map(highlightLine), [code])
  const previewSrcDoc = useMemo(() => renderPaintDocument(analysis.document), [analysis])

  if (!isSupabaseConfigured) return <div className="setup-screen"><div className="setup-card"><div className="brand-mark">XQ</div><p className="eyebrow">INITIAL CONFIGURATION</p><h1>Connect your cloud core</h1><p>{supabaseConfigError}</p><p>Create <code>.env.local</code> locally or set the same values in Vercel Project Settings → Environment Variables.</p><pre>VITE_SUPABASE_URL=https://YOUR-PROJECT.supabase.co{'\n'}VITE_SUPABASE_PUBLISHABLE_KEY=sb_publishable_...</pre><p className="muted">Never use the secret/service-role key in this browser app. Restart the dev server after saving local values.</p></div></div>

  if (!authReady) return <div className="setup-screen"><div className="setup-card"><div className="brand-mark">XQ</div><p className="eyebrow">RESTORING SECURE SESSION</p><h1>Connecting to XENQ…</h1><p className="muted">Checking your authenticated session.</p></div></div>

  if (!user) return <div className="login-screen"><div className="login-grid"></div><div className="login-card"><div className="brand-mark">XQ</div><div className="eyebrow">XENQ NETWORK ACCESS</div><h1>{authMode === 'login' ? 'Welcome back.' : 'Create your identity.'}</h1><p className="muted">Enter the XENQ workspace network.</p><form onSubmit={authenticate}><label htmlFor="auth-email">Email address</label><input id="auth-email" type="email" autoComplete="email" required maxLength={254} value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/><label htmlFor="auth-password">Password</label><input id="auth-password" type="password" autoComplete={authMode === 'login' ? 'current-password' : 'new-password'} required minLength={8} maxLength={128} value={password} onChange={e=>setPassword(e.target.value)} placeholder="8–128 characters"/><button className="primary full" disabled={authBusy}>{authBusy ? 'Connecting…' : authMode === 'login' ? 'ACCESS STUDIO' : 'CREATE ACCOUNT'}</button></form>{authMessage && <div className="auth-message" role="status">{authMessage}</div>}<button className="text-button" onClick={()=>{setAuthMode(authMode==='login'?'signup':'login');setAuthMessage('')}}>{authMode==='login'?'New to XENQ? Create an account':'Already registered? Sign in'}</button><div className="login-foot"><Shield size={14}/> ENCRYPTED AUTHENTICATION VIA SUPABASE</div></div></div>

  return <div className="app-shell">
    <header className="topbar">
      <button className="icon-button mobile-only" onClick={()=>setSidebarOpen(!sidebarOpen)}><Menu/></button>
      <div className="brand"><div className="brand-mark small">XQ</div><div><strong>XENQ <span>STUDIO</span></strong><small>DEVELOPMENT ENVIRONMENT</small></div></div>
      <div className="top-center"><span className="status-dot"></span> SYSTEM ONLINE <span className="top-divider">/</span> <span className="muted">{user.email}</span></div>
      <div className="top-actions"><button className="icon-button" title="Settings"><Settings size={17}/></button><button className="icon-button" title="Sign out" onClick={signOut}><LogOut size={17}/></button></div>
    </header>
    <div className="workspace">
      {sidebarOpen && <aside className="sidebar">
        <div className="side-heading">EXPLORER <button className="tiny-icon" onClick={createWorkspace} title="New workspace"><Plus size={15}/></button></div>
        <div className="side-section"><div className="section-label"><Cloud size={14}/> CLOUD WORKSPACES</div>
          <select value={activeWorkspace?.id ?? ''} onChange={e=>{const w=workspaces.find(x=>x.id===e.target.value);setActiveWorkspace(w ?? null);setActiveProject(null)}} disabled={cloudLoading}><option value="">Select workspace</option>{workspaces.map(w=><option key={w.id} value={w.id}>{w.name} · {w.visibility}</option>)}</select>
          <div className="inline-controls"><select value={visibility} onChange={e=>setVisibility(e.target.value as 'private'|'public')}><option value="private">Private</option><option value="public">Public</option></select><button className="tiny-button" onClick={createWorkspace}>Create</button></div>
        </div>
        <div className="side-section"><div className="section-label"><Folder size={14}/> PROJECTS {activeWorkspace?.owner_id === user.id && <button className="tiny-icon" onClick={createProject} title="New project"><Plus size={14}/></button>}</div>
          {cloudLoading && <p className="empty-hint">Loading cloud workspace…</p>}
          {projects.filter(p=>p.workspace_id===activeWorkspace?.id).map(p=><button key={p.id} className={`tree-item ${activeProject?.id===p.id?'selected':''}`} onClick={()=>setActiveProject(p)}><Folder size={14}/>{p.name}</button>)}
          {activeProject && files.map(f=><button key={f.id} className={`tree-item file ${activeFile?.id===f.id?'selected':''}`} onClick={()=>{setActiveFile(f);setFilename(f.filename);setCode(f.content)}}><FileCode2 size={14}/>{f.filename}</button>)}
          {!projects.length && <p className="empty-hint">Create a workspace, then a project.</p>}
        </div>
        <div className="sidebar-bottom"><div className="plan-tag"><Activity size={14}/> XENQ PREVIEW 0.2</div><div className="muted tiny">{notice}</div></div>
      </aside>}
      <main className="main-area">
        <div className="editor-toolbar"><div className="crumb"><Code2 size={15}/> {activeProject?.name ?? 'LOCAL SANDBOX'} <span>/</span> <strong>{filename}</strong></div><div className="toolbar-actions"><label className="toolbar-button"><input type="file" accept=".xq,.txt" hidden onChange={openLocalFile}/><Folder size={15}/> Open</label><button className="toolbar-button" onClick={downloadFile}><Save size={15}/> Download</button><button className="toolbar-button" onClick={saveFile} disabled={busy}><Cloud size={15}/> {busy?'Saving…':'Save cloud'}</button><button className="toolbar-button" onClick={()=>setShowKeyboard(v=>!v)}><Keyboard size={15}/> Keyboard</button><button className="toolbar-button" onClick={()=>setPreviewOpen(value=>!value)}><MonitorPlay size={15}/> {previewOpen?'Hide preview':'Preview'}</button><button className="run-button" onClick={runCode}><Play size={14} fill="currentColor"/> RUN</button></div></div>
        <div className={`studio-panels ${previewOpen?'with-preview':''}`}>
        <div className="editor-column">
        <div className="editor-wrap"><div className="line-numbers">{Array.from({length:Math.max(lines,1)},(_,i)=><div key={i}>{i+1}</div>)}</div><div className="editor-surface"><pre ref={highlightRef} className="syntax-highlight" aria-hidden="true">{highlightedLines.map((parts, lineIndex)=> <span className="syntax-line" key={lineIndex}>{parts.map((part, partIndex)=><span className={`syntax-${part.kind}`} key={partIndex}>{part.text}</span>)}{lineIndex < highlightedLines.length - 1 ? '\n' : ''}</span>)}</pre><textarea id="code-editor" ref={editorRef} spellCheck={false} value={code} onChange={e=>{if(e.target.value.length<=MAX_SOURCE_CHARS)setCode(e.target.value);else setNotice('Editor limit reached (250,000 characters).')}} onScroll={syncHighlightScroll} onKeyDown={handleEditorKeyDown} aria-label="XENQ code editor" /></div></div>
        {showKeyboard && <section className="keyboard-panel">
          <div className="panel-heading"><span><Keyboard size={15}/> XENQ KEYBOARD</span><button className="tiny-icon" onClick={()=>setShowKeyboard(false)} title="Hide keyboard"><X size={15}/></button></div>
          <div className="glyph-grid">{glyphs.map(([name, symbol])=><button key={name} className="glyph-key" onClick={()=>pressKeyboardKey(`GLYPH:@${name}`)} title={`Insert @${name}`}><span className="glyph-symbol">{symbol}</span><small>@{name}</small></button>)}</div>
          <div className="typing-keyboard" aria-label="Text keyboard">
            {['1234567890','qwertyuiop','asdfghjkl','zxcvbnm'].map((row, index)=><div className={`typing-row row-${index}`} key={row}>{row.split('').map(key=><button className="typing-key" key={key} onClick={()=>pressKeyboardKey(key)}>{caps ? key.toUpperCase() : key}</button>)}</div>)}
            <div className="typing-row function-row">
              <button className={`typing-key wide ${caps?'active':''}`} onClick={()=>pressKeyboardKey('CAPS')}>⇧ CAPS</button>
              <button className="typing-key wide" onClick={()=>pressKeyboardKey('TAB')}>TAB</button>
              <button className="typing-key space-key" onClick={()=>pressKeyboardKey('SPACE')}>SPACE</button>
              <button className="typing-key wide" onClick={()=>pressKeyboardKey('BACKSPACE')}>⌫</button>
              <button className="typing-key wide" onClick={()=>pressKeyboardKey('ENTER')}>↵</button>
            </div>
          </div>
          <div className="keyboard-note">Glyph keys insert portable XENQ tokens such as @NUL and @VEX, so they work across devices without installing a special font. CAPS, SPACE, TAB, ENTER and BACKSPACE edit at the current cursor.</div>
        </section>}
        <section className={`terminal-panel ${terminalOpen?'':'collapsed'}`}><div className="panel-heading"><span><Terminal size={15}/> XENQ TERMINAL</span><div className="terminal-controls"><span className="terminal-state">BROWSER RUNTIME</span><button className="tiny-icon" onClick={()=>setTerminalOpen(!terminalOpen)}><ChevronDown size={15}/></button></div></div>{terminalOpen && <div className="terminal-body"><div className="terminal-line"><span className="prompt">xenq&gt;</span> run {filename}</div>{output.map((line,i)=><div className="output-line" key={i}>{line}</div>)}{error && <div className="error-line">ERROR: {error}</div>}</div>}</section>
        </div>
        {previewOpen && <aside className="paint-preview" aria-label="XENQ PAINT live preview">
          <div className="preview-toolbar"><div className="panel-heading"><span><MonitorPlay size={15}/> XENQ PAINT PREVIEW</span><button className="tiny-icon" onClick={()=>setPreviewVersion(value=>value+1)} title="Refresh preview"><RefreshCw size={14}/></button></div><div className="preview-size-controls"><button className={previewDevice==='desktop'?'active':''} onClick={()=>setPreviewDevice('desktop')}>DESKTOP</button><button className={previewDevice==='mobile'?'active':''} onClick={()=>setPreviewDevice('mobile')}>MOBILE</button><span>{previewDevice==='mobile'?'390 px':'FLUID'}</span></div></div>
          <div className={`preview-viewport ${previewDevice}`}><iframe key={previewVersion} title="Rendered XENQ PAINT website preview" sandbox="" srcDoc={previewSrcDoc} /></div>
          <div className="paint-diagnostics" aria-live="polite">
            {analysis.diagnostics.length === 0 ? <div className="diagnostic-ok">PAINT + XENQ checks clear</div> : <>
              {(['code','web','paint'] as const).map(kind=>{
                const items=analysis.diagnostics.filter(item=>item.kind===kind)
                if (!items.length) return null
                return <div className={`diagnostic-group ${kind}`} key={kind}><strong>{kind==='code'?'XENQ CODE':kind==='web'?'XENQ WEB':'XENQ PAINT'} · {items.length}</strong>{items.map((item,index)=><div key={`${item.line}-${index}`} className={item.severity}><span>Ln {item.line}</span> {item.message}</div>)}</div>
              })}
            </>}
          </div>
          <details className="paint-help"><summary><BookOpen size={14}/> PAINT QUICK GUIDE</summary><p>Declare render targets with <code>web heading</code>, <code>web paragraph</code>, <code>web button</code>, or <code>web container</code>. Then style their IDs.</p><p><code>back "#10101c"</code> sets the page; <code>rang title "#ff3399"</code>, <code>size title 38</code>, <code>font title "Orbitron"</code>, <code>space panel padding 20</code>, and <code>glow title "#ff3399"</code> style targets.</p><p>All supported syntax and command limits are in XENQ_PAINT_GUIDE.md.</p></details>
        </aside>}
        </div>
      </main>
    </div>
    <footer className="statusbar"><span><span className="status-dot"></span> XENQ READY</span><span><Database size={13}/> {user.email}</span><span>UTF-8</span><span>Ln {lines}</span><span>LANGUAGE: XENQ</span></footer>
  </div>
}
