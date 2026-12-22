import {Component, useEffect, useState} from 'react'
import {Link} from 'react-router'
import {api} from './api'

export const money = n => Number(n).toLocaleString('ru-RU', {maximumFractionDigits: 2}) + ' ₽'
export const states = {
  new:'Новый', confirmed:'Подтверждён', shipped:'В доставке', done:'Выполнен', cancelled:'Отменён'
}

export function useTitle(title) {
  useEffect(() => { document.title = title + ' · Полка' }, [title])
}
export function useDebounce(value) {
  const [delayed, set] = useState(value)
  useEffect(() => {
    const id = setTimeout(() => set(value), 350)
    return () => clearTimeout(id)
  }, [value])
  return delayed
}
export function useData(path) {
  const [result, set] = useState({})
  const [attempt, retry] = useState(0)
  useEffect(() => {
    if (!path) return
    let current = true
    api(path).then(data => {
      if (current) set({path, attempt, data})
    }).catch(error => {
      if (current) set({path, attempt, error})
    })
    return () => { current = false }
  }, [path, attempt])
  const loaded = result.path === path && result.attempt === attempt
  return {...(loaded ? result : {}), reload: () => retry(x => x + 1)}
}

export function Pending({query}) {
  if (query.error?.status === 404) return <Missing />
  if (query.error) return <div role="alert">{query.error.message} <button onClick={query.reload}>Повторить</button></div>
  return <div className="grid" aria-label="Загрузка" aria-busy="true">
    {[1,2,3,4].map(n => <div key={n} className="skeleton" />)}
  </div>
}
export function Missing() {
  useTitle('Не найдено')
  return <section><h1>404</h1><p>Здесь ничего нет.</p><Link to="/">Вернуться в каталог</Link></section>
}
export function Pager({page, data, change}) {
  if (!data.next && !data.previous) return null
  return <div className="row center">
    <button disabled={!data.previous} onClick={() => change(page - 1)}>Назад</button>
    <strong>{page}</strong>
    <button disabled={!data.next} onClick={() => change(page + 1)}>Дальше</button>
  </div>
}
export class Boundary extends Component {
  state = {broken:false}
  static getDerivedStateFromError() { return {broken:true} }
  render() {
    return this.state.broken
      ? <section role="alert"><h1>Что-то пошло не так</h1><a href="/">На главную</a></section>
      : this.props.children
  }
}

// Общие управляемые поля. Ошибки DRF остаются рядом с вводом.
export function Field({label, name, model, set, error, options, ...props}) {
  const attrs = {name, value:model[name] ?? '', required:true,
    onChange:e => set({...model, [name]:e.target.value}), ...props}
  return <label>{label}
    {options ? <select {...attrs}><option value="">Выберите</option>
      {options.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}</select>
      : <input {...attrs} />}
    {error?.fields?.[name] && <small role="alert">{[].concat(error.fields[name]).join(' ')}</small>}
  </label>
}

export function useSubmit(action) {
  const [busy, setBusy] = useState(false)
  const [error, fail] = useState(null)
  async function submit(e) {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    fail(null)
    try { await action() } catch (reason) { fail(reason) }
    finally { setBusy(false) }
  }
  return {busy, error, submit}
}
export function Send({task, children, disabled}) {
  return <>{task.error && <p role="alert">{task.error.message}</p>}
    <button disabled={task.busy || disabled}>{task.busy ? 'Отправляем…' : children}</button></>
}
