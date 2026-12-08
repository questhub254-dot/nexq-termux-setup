import { useEffect, useMemo, useState } from 'react'
import { supabase, isSupabaseConfigured } from './lib/supabase'
import { runXenq } from './lib/interpreter'
import type { User } from '@supabase/supabase-js'
import { Activity, Box, ChevronDown, CircleHelp, Cloud, Code2, Command, Database, FileCode2, Folder, Globe2, Keyboard, LogOut, Menu, Play, Plus, Save, Settings, Shield, Terminal, UserRound, X } from 'lucide-react'

type Workspace = { id: string; name: string; visibility: 'public' | 'private'; owner_id: string }
type Project = { id: string; name: string; workspace_id: string; owner_id: string }
type ProjectFile = { id: string; filename: string; content: string; project_id: string }

const initialCode = `// Welcome to XENQ Studio
qen name : Text @VEX "XENQ Studio"
qen version : Text @VEX "0.2"

zha @ITH "Welcome to " @ORU
zha @ITH name @ORU
zha @ITH version @ORU
`
const glyphs = [
  ['NUL','\uE100'],['VEX','\uE101'],['KOR','\uE102'],['ZUL','\uE103'],['ITH','\uE104'],['ORU','\uE105'],
  ['SHA','\uE106'],['KETH','\uE107'],['NEX','\uE108'],['YUL','\uE109'],['VEK','\uE10A'],['NOTH','\uE10B'],
  ['QEN','\uE10C'],['ZHA','\uE10D'],['SHEL','\uE10E'],['THAR','\uE10F'],['SOV','\uE110'],['MIRA','\uE111'],
  ...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('').map((c,i)=>[c,String.fromCodePoint(0xE112+i)] as string[])
] as string[][]

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [authMode, setAuthMode] = useState<'login'|'signup'>('login')
  const [authBusy, setAuthBusy] = useState(false)
  const [authMessage, setAuthMessage] = useState('')
  const [workspaces, setWorkspaces] = useState<Workspace[]>([])
  const [projects, setProjects] = useState<Project[]>([])
  const [files, setFiles] = useState<ProjectFile[]>([])
  const [activeWorkspace, setActiveWorkspace] = useState<Workspace | null>(null)
  const [activeProject, setActiveProject] = useState<Project | null>(null)
  const [activeFile, setActiveFile] = useState<ProjectFile | null>(null)
  const [code, setCode] = useState(initialCode)
  const [filename, setFilename] = useState('main.xq')
  const [output, setOutput] = useState<string[]>(['XENQ runtime ready. Press Run to execute the current file.'])
  const [error, setError] = useState('')
  const [visibility, setVisibility] = useState<'private'|'public'>('private')
  const [busy, setBusy] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [showKeyboard, setShowKeyboard] = useState(true)
  const [terminalOpen, setTerminalOpen] = useState(true)
  const [notice, setNotice] = useState('Local editor ready')

  useEffect(() => {
    if (!supabase) return
    supabase.auth.getSession().then(({ data }) => setUser(data.session?.user ?? null))
    const { data: listener } = supabase.auth.onAuthStateChange((_event, session) => setUser(session?.user ?? null))
    return () => listener.subscription.unsubscribe()
  }, [])

  useEffect(() => { if (user) loadCloud(); else { setWorkspaces([]); setProjects([]); setFiles([]) } }, [user?.id])

  async function loadCloud() {
    if (!supabase || !user) return
    const { data: ws, error: wsError } = await supabase.from('workspaces').select('*').order('created_at', { ascending: false })
    if (wsError) { setNotice(`Cloud: ${wsError.message}`); return }
    setWorkspaces((ws ?? []) as Workspace[])
    if (ws?.length) {
      const chosen = activeWorkspace && ws.find(w => w.id === activeWorkspace.id) ? activeWorkspace : ws[0] as Workspace
      setActiveWorkspace(chosen)
      const { data: ps, error: pError } = await supabase.from('projects').select('*').eq('workspace_id', chosen.id).order('created_at', { ascending: false })
      if (pError) { setNotice(`Projects: ${pError.message}`); return }
      setProjects((ps ?? []) as Project[])
      if (ps?.length) {
        const p = (ps.find(x => x.id === activeProject?.id) ?? ps[0]) as Project
        setActiveProject(p)
        const { data: fs, error: fError } = await supabase.from('project_files').select('*').eq('project_id', p.id).order('filename')
        if (fError) { setNotice(`Files: ${fError.message}`); return }
        setFiles((fs ?? []) as ProjectFile[])
        if (fs?.length) {
          const f = (fs.find(x => x.id === activeFile?.id) ?? fs[0]) as ProjectFile
          setActiveFile(f); setFilename(f.filename); setCode(f.content)
        }
      }
    }
  }

  async function authenticate(e: React.FormEvent) {
    e.preventDefault()
    if (!supabase) return
    setAuthBusy(true); setAuthMessage('')
    const result = authMode === 'signup'
      ? await supabase.auth.signUp({ email, password, options: { data: { display_name: email.split('@')[0] } } })
      : await supabase.auth.signInWithPassword({ email, password })
    setAuthBusy(false)
    if (result.error) setAuthMessage(result.error.message)
    else if (authMode === 'signup' && !result.data.session) setAuthMessage('Account created. Check your email to confirm, then sign in.')
    else setAuthMessage('Authentication successful.')
  }

  async function signOut() { await supabase?.auth.signOut(); setActiveWorkspace(null); setActiveProject(null); setActiveFile(null) }

  async function createWorkspace() {
    if (!supabase || !user) return
    const name = window.prompt('Workspace name', 'My XENQ Workspace')
    if (!name?.trim()) return
    const { data, error } = await supabase.from('workspaces').insert({ owner_id: user.id, name: name.trim(), visibility }).select().single()
    if (error) { setNotice(error.message); return }
    setWorkspaces([data as Workspace, ...workspaces]); setActiveWorkspace(data as Workspace); setActiveProject(null); setNotice('Workspace created')
  }

  async function createProject() {
    if (!supabase || !user || !activeWorkspace) { setNotice('Create or select a workspace first'); return }
    const name = window.prompt('Project name', 'My First XENQ Project')
    if (!name?.trim()) return
    const { data, error } = await supabase.from('projects').insert({ workspace_id: activeWorkspace.id, owner_id: user.id, name: name.trim() }).select().single()
    if (error) { setNotice(error.message); return }
    setProjects([data as Project, ...projects]); setActiveProject(data as Project); setNotice('Project created')
  }

  async function saveFile() {
    if (!supabase || !user || !activeProject) { setNotice('Sign in and select a cloud project to save online. Use Download for a local copy.'); return }
    setBusy(true)
    const payload = { project_id: activeProject.id, filename, content: code }
    const { data, error } = await supabase.from('project_files').upsert(payload, { onConflict: 'project_id,filename' }).select().single()
    setBusy(false)
    if (error) { setNotice(error.message); return }
    setActiveFile(data as ProjectFile); setFiles([data as ProjectFile, ...files.filter(f => f.id !== data.id)]); setNotice('Saved to Supabase')
  }

  function runCode() {
    const result = runXenq(code)
    setOutput(result.output.length ? result.output : ['Program finished with no output.'])
    setError(result.error ?? '')
    setTerminalOpen(true)
  }

  function downloadFile() {
    const blob = new Blob([code], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob); const a = document.createElement('a')
    a.href = url; a.download = filename.endsWith('.xq') ? filename : `${filename}.xq`; a.click(); URL.revokeObjectURL(url)
    setNotice('Downloaded local .xq file')
  }

  function openLocalFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]; if (!file) return
    setFilename(file.name); file.text().then(setCode); setActiveFile(null); setNotice(`Opened ${file.name}`)
    e.target.value = ''
  }

  function insertGlyph(glyph: string) {
    const el = document.getElementById('code-editor') as HTMLTextAreaElement | null
    if (!el) { setCode(c => c + glyph); return }
    const start = el.selectionStart, end = el.selectionEnd
    const next = code.slice(0, start) + glyph + code.slice(end)
    setCode(next)
    requestAnimationFrame(() => { el.focus(); el.setSelectionRange(start + glyph.length, start + glyph.length) })
  }

  const lines = useMemo(() => code.split('\n').length, [code])

  if (!isSupabaseConfigured) return <div className="setup-screen"><div className="setup-card"><div className="brand-mark">XQ</div><p className="eyebrow">INITIAL CONFIGURATION</p><h1>Connect your cloud core</h1><p>Create <code>.env.local</code> in the project root and add your Supabase Project URL and publishable key.</p><pre>VITE_SUPABASE_URL=https://YOUR-PROJECT.supabase.co{'\n'}VITE_SUPABASE_PUBLISHABLE_KEY=sb_publishable_...</pre><p className="muted">Never use the secret/service-role key in this browser app. Restart the dev server after saving the file.</p></div></div>

  if (!user) return <div className="login-screen"><div className="login-grid"></div><div className="login-card"><div className="brand-mark">XQ</div><div className="eyebrow">XENQ NETWORK ACCESS</div><h1>{authMode === 'login' ? 'Welcome back.' : 'Create your identity.'}</h1><p className="muted">Enter the XENQ workspace network.</p><form onSubmit={authenticate}><label>Email address</label><input type="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/><label>Password</label><input type="password" required minLength={6} value={password} onChange={e=>setPassword(e.target.value)} placeholder="At least 6 characters"/><button className="primary full" disabled={authBusy}>{authBusy ? 'Connecting…' : authMode === 'login' ? 'ACCESS STUDIO' : 'CREATE ACCOUNT'}</button></form>{authMessage && <div className="auth-message">{authMessage}</div>}<button className="text-button" onClick={()=>{setAuthMode(authMode==='login'?'signup':'login');setAuthMessage('')}}>{authMode==='login'?'New to XENQ? Create an account':'Already registered? Sign in'}</button><div className="login-foot"><Shield size={14}/> ENCRYPTED AUTHENTICATION VIA SUPABASE</div></div></div>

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
          <select value={activeWorkspace?.id ?? ''} onChange={e=>{const w=workspaces.find(x=>x.id===e.target.value);if(w){setActiveWorkspace(w);setActiveProject(null)}}}><option value="">Select workspace</option>{workspaces.map(w=><option key={w.id} value={w.id}>{w.name} · {w.visibility}</option>)}</select>
          <div className="inline-controls"><select value={visibility} onChange={e=>setVisibility(e.target.value as 'private'|'public')}><option value="private">Private</option><option value="public">Public</option></select><button className="tiny-button" onClick={createWorkspace}>Create</button></div>
        </div>
        <div className="side-section"><div className="section-label"><Folder size={14}/> PROJECTS <button className="tiny-icon" onClick={createProject}><Plus size={14}/></button></div>
          {projects.filter(p=>p.workspace_id===activeWorkspace?.id).map(p=><button key={p.id} className={`tree-item ${activeProject?.id===p.id?'selected':''}`} onClick={async()=>{setActiveProject(p);if(supabase){const {data}=await supabase.from('project_files').select('*').eq('project_id',p.id).order('filename');setFiles((data??[]) as ProjectFile[]);if(data?.[0]){setActiveFile(data[0] as ProjectFile);setFilename(data[0].filename);setCode(data[0].content)}}}}><Folder size={14}/>{p.name}</button>)}
          {activeProject && files.map(f=><button key={f.id} className={`tree-item file ${activeFile?.id===f.id?'selected':''}`} onClick={()=>{setActiveFile(f);setFilename(f.filename);setCode(f.content)}}><FileCode2 size={14}/>{f.filename}</button>)}
          {!projects.length && <p className="empty-hint">Create a workspace, then a project.</p>}
        </div>
        <div className="sidebar-bottom"><div className="plan-tag"><Activity size={14}/> XENQ PREVIEW 0.2</div><div className="muted tiny">{notice}</div></div>
      </aside>}
      <main className="main-area">
        <div className="editor-toolbar"><div className="crumb"><Code2 size={15}/> {activeProject?.name ?? 'LOCAL SANDBOX'} <span>/</span> <strong>{filename}</strong></div><div className="toolbar-actions"><label className="toolbar-button"><input type="file" accept=".xq,.txt" hidden onChange={openLocalFile}/><Folder size={15}/> Open</label><button className="toolbar-button" onClick={downloadFile}><Save size={15}/> Download</button><button className="toolbar-button" onClick={saveFile} disabled={busy}><Cloud size={15}/> {busy?'Saving…':'Save cloud'}</button><button className="run-button" onClick={runCode}><Play size={14} fill="currentColor"/> RUN</button></div></div>
        <div className="editor-wrap"><div className="line-numbers">{Array.from({length:Math.max(lines,1)},(_,i)=><div key={i}>{i+1}</div>)}</div><textarea id="code-editor" spellCheck={false} value={code} onChange={e=>setCode(e.target.value)} aria-label="XENQ code editor" /></div>
        {showKeyboard && <section className="keyboard-panel"><div className="panel-heading"><span><Keyboard size={15}/> XENQ GLYPH KEYBOARD</span><button className="tiny-icon" onClick={()=>setShowKeyboard(false)}><X size={15}/></button></div><div className="glyph-grid">{glyphs.map(([name,glyph])=><button key={name} className="glyph-key" onClick={()=>insertGlyph(glyph)} title={`Insert ${name}`}>{glyph}<small>{name}</small></button>)}</div><div className="keyboard-note">Tap a glyph to insert its private-use character at the cursor. Portable aliases such as @NUL and @VEX remain supported by this prototype.</div></section>}
        <section className={`terminal-panel ${terminalOpen?'':'collapsed'}`}><div className="panel-heading"><span><Terminal size={15}/> XENQ TERMINAL</span><div className="terminal-controls"><span className="terminal-state">BROWSER RUNTIME</span><button className="tiny-icon" onClick={()=>setTerminalOpen(!terminalOpen)}><ChevronDown size={15}/></button></div></div>{terminalOpen && <div className="terminal-body"><div className="terminal-line"><span className="prompt">xenq&gt;</span> run {filename}</div>{output.map((line,i)=><div className="output-line" key={i}>{line}</div>)}{error && <div className="error-line">ERROR: {error}</div>}</div>}</section>
      </main>
    </div>
    <footer className="statusbar"><span><span className="status-dot"></span> XENQ READY</span><span><Database size={13}/> {user.email}</span><span>UTF-8</span><span>Ln {lines}</span><span>LANGUAGE: XENQ</span></footer>
  </div>
}
