import {Platform} from 'react-native'
import {read,write} from './vault'

export const base = Platform.OS === 'web' ? 'http://127.0.0.1:8000' : process.env.EXPO_PUBLIC_API_URL
export const states = {
  new:'Новый',confirmed:'Подтверждён',shipped:'В доставке',done:'Выполнен',cancelled:'Отменён'
}
let expire = () => {}
export function onExpiry(fn) { expire = fn }

async function send(path,body,access) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(),10000)
  try {
    const headers = {'Content-Type':'application/json'}
    if (access) headers.Authorization = 'Bearer '+access
    const response = await fetch(base+'/api/'+path, {
      method:body ? 'POST' : 'GET',headers,body:JSON.stringify(body),signal:controller.signal
    })
    return {status:response.status, data:await response.json()}
  } catch {
    throw Error('Нет связи с магазином. Проверьте Wi-Fi и сервер.')
  } finally { clearTimeout(timer) }
}

let refreshing
async function renew(refresh) {
  const res = await send('auth/token/refresh/',{refresh})
  if (res.status >= 500) throw Error('Сервер временно недоступен.')
  if ((await read())?.refresh !== refresh) throw Error('Сеанс изменился.')
  if (res.status !== 200) {
    await write(null)
    expire()
    throw Error('Войдите заново.')
  }
  await write({refresh,...res.data})
}

export async function request(path,body) {
  const pair = path === 'auth/token/' ? null : await read()
  let res = await send(path,body,pair?.access)
  if (res.status === 401 && pair) {
    if ((await read())?.access === pair.access) {
      refreshing ??= renew(pair.refresh).finally(() => { refreshing = null })
      await refreshing
    }
    res = await send(path,body,(await read())?.access)
  }
  if (res.status >= 400) {
    const message = res.data.detail || Object.values(res.data).flat().join(' ')
    throw Error(message || 'Запрос не выполнен.')
  }
  return res.data
}
