import {createContext, useContext, useEffect, useState} from 'react'
import {Link, Navigate, Outlet, useLocation, useNavigate} from 'react-router'
import {api, session, remember} from './api'
import {Field, Send, useSubmit, useTitle} from './ui'

const Account = createContext(null)
export const useAccount = () => useContext(Account)

export function AccountProvider({children}) {
  const [user, setUser] = useState(null)
  const [checking, check] = useState(Boolean(session()))
  const [problem, fail] = useState('')
  useEffect(() => {
    function expired() { setUser(null) }
    window.addEventListener('expired', expired)
    if (session()) api('auth/me/').then(setUser).catch(e => {
      if (session()) fail(e.message)
    }).finally(() => check(false))
    return () => window.removeEventListener('expired', expired)
  }, [])
  async function login({username, password}) {
    remember(await api('auth/token/', 'POST', {username,password}))
    setUser(await api('auth/me/'))
  }
  function logout() { remember(null); setUser(null) }
  if (checking) return <p>Проверяем вход…</p>
  if (problem) return <p role="alert">{problem} <button onClick={() => location.reload()}>Повторить</button></p>
  return <Account.Provider value={{user, setUser, login, logout}}>{children}</Account.Provider>
}

export function Guard({staff = false}) {
  const {user} = useAccount()
  const {pathname, search} = useLocation()
  if (!user) return <Navigate to="/login" state={{from:pathname + search}} replace />
  if (staff && user.role !== 'manager') return <Denied />
  return <Outlet />
}
function Denied() {
  useTitle('Нет доступа')
  return <section><h1>Нет доступа</h1><Link to="/">В каталог</Link></section>
}

export function Access({register = false}) {
  const {login} = useAccount()
  const {state} = useLocation()
  const go = useNavigate()
  const [model, set] = useState({})
  const title = register ? 'Регистрация' : 'Вход'
  useTitle(title)
  const task = useSubmit(async () => {
    if (register) await api('auth/register/', 'POST', {...model, birth_date:model.birth_date || null})
    await login(model)
    go(state?.from || '/', {replace:true})
  })
  const field = {model, set, error:task.error}
  return <form className="paper compact" onSubmit={task.submit}>
    <h1>{title}</h1>
    <Field {...field} label="Логин" name="username" maxLength={150} autoComplete="username"
      pattern="[\p{L}\p{N}_.@+\-]+" title="Буквы, цифры и знаки @ . + - _" />
    <Field {...field} label="Пароль" name="password" type="password" minLength={register ? 8 : 1}
      maxLength={128} autoComplete={register ? 'new-password' : 'current-password'}/>
    {register && <Field {...field} label="Дата рождения для книг 18+" name="birth_date" type="date"
      max={new Date().toISOString().slice(0,10)} required={false}/>}
    <Send task={task}>{register ? 'Создать аккаунт' : 'Войти'}</Send>
    <Link to={register ? '/login' : '/register'} state={state}>{register ? 'Уже есть аккаунт' : 'Регистрация'}</Link>
  </form>
}
