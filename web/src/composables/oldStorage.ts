/**
 * The localStorage of an older app version that this one can not read itself: the iOS apps before 3.0 showed their
 * pages from file URLs, 3.0 from app://, so the shell reads the old storage once and hands it over as a JSON string in
 * window.__oldStorage (apple/iOS/App.swift OldStorage) on the first run after the update. {} everywhere else.
 */
export function oldStorage(): Record<string, string> {
  try {
    const s = (window as unknown as { __oldStorage?: string }).__oldStorage
    const o: unknown = s ? JSON.parse(s) : null
    return o && typeof o === 'object' ? (o as Record<string, string>) : {}
  } catch { return {} }
}

/** a JSON value of the old storage */
export function oldJson<T>(key: string): T | null {
  try {
    const s = oldStorage()[key]
    return s ? (JSON.parse(s) as T) : null
  } catch { return null }
}
