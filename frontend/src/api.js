export const host = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
const key = 'polka.auth'
export const session = () => JSON.parse(localStorage.getItem(key) || 'null')
export function remember(pair) {
  if (pair) localStorage.setItem(key, JSON.stringify(pair))
  else localStorage.removeItem(key)
}
const unavailable = 'Сервер магазина недоступен. Проверьте соединение и повторите попытку.'

async function send(path, method, data, access) {
  const multipart = data instanceof FormData
  const headers = {}
  if (access) headers.Authorization = 'Bearer ' + access
  if (data && !multipart) headers['Content-Type'] = 'application/json'
  try {
    return await fetch(host + '/api/' + path, {
      method, headers, body: multipart ? data : JSON.stringify(data),
      signal: AbortSignal.timeout(10000),
    })
  } catch {
    throw new Error(unavailable)
  }
}

let refreshing
async function renew(refresh) {
  const res = await send('auth/token/refresh/', 'POST', {refresh})
  if (res.status >= 500) throw new Error(unavailable)
  const data = await res.json()
  if (session()?.refresh !== refresh) throw new Error('Вход изменился.')
  if (!res.ok) {
    remember(null)
    window.dispatchEvent(new Event('expired'))
    throw new Error('Срок входа истёк. Войдите снова.')
  }
  remember({refresh, ...data})
}

export async function api(path, method = 'GET', body) {
  const pair = session()
  const access = ['auth/register/', 'auth/token/'].includes(path) ? null : pair?.access
  let response = await send(path, method, body, access)
  if (response.status === 401 && access && pair.refresh === session()?.refresh) {
    // Пока шёл запрос, другой компонент уже мог обновить пару.
    if (access === session().access) {
      refreshing ??= renew(pair.refresh).finally(() => { refreshing = null })
      await refreshing
    }
    response = await send(path, method, body, session()?.access)
  }
  if (response.status >= 500) throw new Error(unavailable)
  const data = await response.json()
  if (!response.ok) {
    const message = data.detail || Object.values(data).flat().join(' ')
    throw Object.assign(new Error(message), {fields: data, status: response.status})
  }
  return data
}
