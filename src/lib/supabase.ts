import { createClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL?.trim() ?? ''
const key = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY?.trim() ?? ''
const REQUEST_TIMEOUT_MS = 20_000

async function fetchWithTimeout(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
	const controller = new AbortController()
	const timeout = globalThis.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS)
	const onAbort = () => controller.abort(init?.signal?.reason)
	if (init?.signal?.aborted) onAbort()
	else init?.signal?.addEventListener('abort', onAbort, { once: true })
	try {
		return await fetch(input, { ...init, signal: controller.signal })
	} finally {
		globalThis.clearTimeout(timeout)
		init?.signal?.removeEventListener('abort', onAbort)
	}
}

function isValidProjectUrl(value: string): boolean {
	try {
		const parsed = new URL(value)
		const local = parsed.hostname === 'localhost' || parsed.hostname === '127.0.0.1'
		return (parsed.protocol === 'https:' || (local && parsed.protocol === 'http:')) &&
			!parsed.username && !parsed.password && !parsed.search && !parsed.hash &&
			(parsed.pathname === '/' || parsed.pathname === '') &&
			!value.includes('YOUR-PROJECT')
	} catch {
		return false
	}
}

function isPublicBrowserKey(value: string): boolean {
	if (!value || /^sb_secret_/i.test(value)) return false
	if (value.startsWith('sb_publishable_')) return true
	try {
		const payload = value.split('.')[1]
		if (!payload) return false
		const decoded = JSON.parse(atob(payload.replace(/-/g, '+').replace(/_/g, '/'))) as { role?: string }
		return decoded.role === 'anon'
	} catch {
		return false
	}
}

export const isSupabaseConfigured = isValidProjectUrl(url) && isPublicBrowserKey(key)
export const supabaseConfigError = !url || !key
	? 'Set the Supabase project URL and publishable key in your deployment environment.'
	: !isValidProjectUrl(url)
		? 'The Supabase URL must be the project root URL, without /rest/v1 or another path.'
		: !isPublicBrowserKey(key)
			? 'Use a Supabase publishable key (or legacy anon key), never a secret or service-role key.'
			: ''

export const supabase = isSupabaseConfigured
	? createClient(url, key, {
		  global: { fetch: fetchWithTimeout },
			auth: {
				persistSession: true,
				autoRefreshToken: true,
				detectSessionInUrl: true,
				flowType: 'pkce',
			},
		})
	: null
