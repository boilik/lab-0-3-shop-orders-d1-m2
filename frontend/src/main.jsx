import {createRoot} from 'react-dom/client'
import {BrowserRouter, Routes, Route, Outlet} from 'react-router'

function Layout({title}) {
  return <><header>{title}</header><Outlet /></>
}

createRoot(document.getElementById('root')).render(<BrowserRouter>
  <Routes>
    <Route element={<Layout title="Полка" />}>
      {['/', 'books/:id', 'login', 'register', 'cart', 'checkout', 'orders', 'orders/:id', '*'].map(path =>
        <Route key={path} path={path} element={<p>{path}</p>} />)}
    </Route>
    <Route path="staff" element={<Layout title="Рабочее место" />}>
      {['orders', 'books', 'books/:id', 'promos'].map(path =>
        <Route key={path} path={path} element={<p>{path}</p>} />)}
    </Route>
  </Routes>
</BrowserRouter>)
