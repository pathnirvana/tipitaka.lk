/**
 * The stars of the Sarala Tipitaka app and site before 3.0 (pitaka.lk/main until 2026-10): localStorage
 * 'main-bookmarks', a list of that site's numeric node ids. They become stars on the same suttas here, once.
 *  - the website and the Android app: the same origin as before, so the old key is still in localStorage
 *  - the iOS app: the old storage is handed over by the shell (web/src/composables/oldStorage.ts)
 * data/old-node-ids.json (old id -> tree key) is nginx/nodeid_mapping.map of pathnirvana/pitaka.lk, the map of the
 * redirects of the old links; it is loaded only when there are old stars.
 */
import { useBookmarks, type Bookmark } from '@/stores/bookmarks'
import { useTree } from '@/stores/tree'
import { useSettings } from '@/stores/settings'
import { oldStorage } from '@/composables/oldStorage'

export const OLD_BOOKMARKS_KEY = 'main-bookmarks'
export const MIGRATED_KEY = 'pitaka.lk-old-bookmarks-migrated'

function oldIds(): string[] {
  const ids: string[] = []
  const given = oldStorage()[OLD_BOOKMARKS_KEY] // handed over on one start only: kept, in case this run fails
  try { if (given && !localStorage.getItem(OLD_BOOKMARKS_KEY)) localStorage.setItem(OLD_BOOKMARKS_KEY, given) } catch { /* no storage */ }
  const sources: (string | null | undefined)[] = [given]
  try { sources.push(localStorage.getItem(OLD_BOOKMARKS_KEY)) } catch { /* no storage */ }
  for (const s of sources) {
    try {
      const list: unknown = s ? JSON.parse(s) : null
      if (Array.isArray(list)) for (const id of list) if (!ids.includes(String(id))) ids.push(String(id))
    } catch { /* not a list */ }
  }
  return ids
}

/** returns the number of stars added; a failure (the data not ready) leaves it for the next start */
export async function migrateOldBookmarks(): Promise<number> {
  try {
    // a list handed over by the shell counts even after an earlier start found nothing (the shell gives it once)
    if (localStorage.getItem(MIGRATED_KEY) && !oldStorage()[OLD_BOOKMARKS_KEY]) return 0
    const ids = oldIds()
    let added = 0
    if (ids.length) {
      const map = (await import('../data/old-node-ids.json')).default as Record<string, string>
      const keys = ids.map(id => map[id]).filter(Boolean)
      const paths = await useTree().getPaths(keys) // only the suttas of this edition
      const language = useSettings().treeLanguage
      const stars: Bookmark[] = []
      for (const key of keys) {
        const path = paths.get(key)
        if (path && !stars.some(b => b.key === key)) stars.push({ key, language, eInd: null, type: null, text: null, hText: null, file: path[path.length - 1].file })
      }
      added = useBookmarks().addOlder(stars)
    }
    localStorage.setItem(MIGRATED_KEY, new Date().toISOString().slice(0, 10))
    return added
  } catch { return 0 }
}
