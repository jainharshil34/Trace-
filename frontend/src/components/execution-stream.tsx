import { useEffect, useEffectEvent, useState } from 'react'

export type TraceEvent = { id: number; at: string; kind: string; message: string; data: unknown }

export function useExecutionStream(path: string, refresh: () => void) {
  const update = useEffectEvent(refresh)
  const [offline, setOffline] = useState(false)
  useEffect(() => {
    setOffline(false)
    if (!path) return
    const stream = new EventSource('/api/' + path + '/events')
    let timer: number | undefined
    stream.onopen = () => setOffline(false)
    stream.onerror = () => setOffline(true)
    stream.addEventListener('trace', () => {
      if (timer === undefined) timer = window.setTimeout(() => {
        timer = undefined
        update()
      }, 80)
    })
    stream.addEventListener('done', () => {
      stream.close()
      update()
    })
    return () => { stream.close(); window.clearTimeout(timer) }
  }, [path])
  return offline
}

export async function localApi<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch('/api/' + path, body === undefined ? undefined : {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
  })
  if (!response.ok) throw new Error((await response.json()).detail || response.statusText)
  return response.json()
}
