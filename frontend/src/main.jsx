import {Suspense, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {BrowserRouter, Routes, Route, Outlet, Link, NavLink, useLocation} from 'react-router'
import {AccountProvider, Access, Guard, useAccount} from './Account'
import {Boundary, Missing} from './ui'
import {Catalog, Details} from './Catalog'
import './theme.css'

const theme = localStorage.getItem('polka.theme')
if (theme) document.documentElement.dataset.theme = theme

function Mode() {
  const [dark, set] = useState(theme ? theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches)
  function change() {
    const next = dark ? 'light' : 'dark'
    document.documentElement.dataset.theme = next
    localStorage.setItem('polka.theme', next)
    set(!dark)
  }
  return <button className="bare" onClick={change}>{dark ? 'Светлая' : 'Тёмная'} тема</button>
}

function Layout({staff = false}) {
  const {user, logout} = useAccount()
  const location = useLocation()
  return <>
    <header><nav>
      <Link className="brand" to="/"><span>❚❚❙</span>Полка</Link>
      {staff ? <>
        <NavLink to="/staff/orders">Заказы</NavLink>
        <NavLink to="/staff/books">Книги</NavLink>
        <NavLink to="/staff/promos">Промокоды</NavLink>
        <Link to="/">Витрина</Link>
      </> : <>
        <NavLink to="/">Каталог</NavLink>
        {user?.role === 'manager' && <Link to="/staff/orders">Рабочее место</Link>}
      </>}
      <Mode/>
      {user ? <button className="bare" onClick={logout}>Выйти · {user.username}</button> :
        <Link className="button" to="/login" state={{from:location.pathname + location.search}}>Войти</Link>}
    </nav></header>
    <main><Boundary key={location.key}>
      <Suspense fallback={<p>Загрузка…</p>}><Outlet/></Suspense>
    </Boundary></main>
  </>
}

function App() {
  return <Routes>
    <Route element={<Layout/>}>
      <Route index element={<Catalog/>}/>
      <Route path="books/:id" element={<Details/>}/>
      <Route path="login" element={<Access/>}/>
      <Route path="register" element={<Access register/>}/>
      <Route path="*" element={<Missing/>}/>
    </Route>
    <Route element={<Guard staff/>}>
      <Route path="staff" element={<Layout staff/>}>
        <Route path="books" element={<Catalog staff/>}/>
        <Route path="*" element={<p>Рабочее место</p>}/>
      </Route>
    </Route>
  </Routes>
}

createRoot(document.getElementById('root')).render(
  <BrowserRouter><AccountProvider><App/></AccountProvider></BrowserRouter>
)
