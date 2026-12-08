import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

function isPrivilegedSupabaseKey(value: string): boolean {
	if (/^sb_secret_/i.test(value)) return true
	const payload = value.split('.')[1]
	if (!payload) return false
	try {
		const base64 = payload.replace(/-/g, '+').replace(/_/g, '/')
		const decoded = JSON.parse(atob(base64.padEnd(Math.ceil(base64.length / 4) * 4, '='))) as { role?: string }
		return decoded.role === 'service_role'
	} catch {
		return false
	}
}

export default defineConfig(({ mode }) => {
	const env = loadEnv(mode, '.', '')
	if (isPrivilegedSupabaseKey(env.VITE_SUPABASE_PUBLISHABLE_KEY ?? '')) {
		throw new Error('A Supabase secret/service-role key was assigned to VITE_SUPABASE_PUBLISHABLE_KEY. Remove it; this value is bundled into public browser assets.')
	}
	return { plugins: [react()] }
})
