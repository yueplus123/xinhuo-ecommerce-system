import { ElMessage } from 'element-plus'

const PY_COLL = (() => {
  try {
    return new Intl.Collator('zh-Hans-CN-u-co-pinyin', { sensitivity: 'base', numeric: true })
  } catch {
    return null
  }
})()

const PY_BOUND = '阿芭擦搭蛾发噶哈击喀垃妈拿哦啪期然撒塌挖昔压匝'
const PY_LET = 'ABCDEFGHJKLMNOPQRSTWXYZ'

export function firstLetter(name: string): string {
  const c = String(name || '').trim().charAt(0)
  if (/[a-z]/i.test(c)) return c.toUpperCase()
  if (PY_COLL && /[\u4e00-\u9fff]/.test(c)) {
    let letter = '#'
    for (let i = 0; i < PY_BOUND.length; i++) {
      if (PY_COLL.compare(c, PY_BOUND.charAt(i)) >= 0) letter = PY_LET.charAt(i)
      else break
    }
    return letter
  }
  return '#'
}

export function byLetter(a: string, b: string): number {
  const la = firstLetter(a)
  const lb = firstLetter(b)
  if (la !== lb) return la === '#' ? 1 : lb === '#' ? -1 : la < lb ? -1 : 1
  return PY_COLL ? PY_COLL.compare(a, b) : String(a).localeCompare(String(b))
}

export async function copyToClipboard(text: string, msg = '已复制，可以直接粘贴') {
  const val = String(text || '').trim()
  if (!val) return
  try {
    await navigator.clipboard.writeText(val)
  } catch {
    const ta = document.createElement('textarea')
    ta.value = val
    ta.setAttribute('readonly', '')
    ta.style.position = 'fixed'
    ta.style.opacity = '0'
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
  }
  ElMessage.success(msg)
}

export function shortUrl(url: string, max = 38): string {
  const clean = String(url || '').trim().replace(/^https?:\/\//i, '').split('?')[0]
  if (!clean) return ''
  return clean.length > max ? clean.slice(0, max) + '…' : clean
}

export type TextSeg = { type: 'text' | 'link'; value: string }

export function splitLinks(raw: string): TextSeg[] {
  const text = String(raw || '')
  if (!text) return []
  const re = /(https?:\/\/[^\s<>"，。；;]+)/g
  const out: TextSeg[] = []
  let last = 0
  let m: RegExpExecArray | null
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push({ type: 'text', value: text.slice(last, m.index) })
    out.push({ type: 'link', value: m[0] })
    last = m.index + m[0].length
  }
  if (last < text.length) out.push({ type: 'text', value: text.slice(last) })
  return out
}
