import {createContext, useContext, useState, useEffect} from 'react'
import {Link, useNavigate} from 'react-router'
import {api, host} from './api'
import {useAccount} from './Account'
import {Field, Send, useSubmit, useTitle, money} from './ui'

const Cart = createContext(null)
export const useBasket = () => useContext(Cart)
const key = 'polka.cart'
const empty = {items:[], code:''}

export function BasketProvider({children}) {
  const [cart, set] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(key))
      if (Array.isArray(saved?.items)) return saved
    } catch { return empty }
    return empty
  })
  useEffect(() => { localStorage.setItem(key,JSON.stringify(cart)) }, [cart])
  useEffect(() => {
    // Обновляем сведения об изданиях в ранее сохранённой корзине.
    const items = JSON.parse(localStorage.getItem(key) || 'null')?.items || []
    Promise.all(items.map(item => api('books/'+item.id+'/'))).then(books => {
      if (!books.length) return
      set(current => ({...current,items:current.items.map(item => ({
        ...item, ...books.find(book => book.id === item.id)
      }))}))
    }).catch(() => { /* При недоступном API оставляем сохранённый состав. */ })
  }, [])
  function adjust(book, quantity) {
    set(current => {
      const rest = current.items.filter(i => i.id !== book.id)
      if (quantity < 1) return rest.length ? {...current,items:rest} : empty
      const next = {...book,quantity}
      const items = rest.length === current.items.length
        ? [...rest,next] : current.items.map(i => i.id === book.id ? next : i)
      return {...current,items}
    })
  }
  const total = cart.items.reduce((sum,b) => sum + Math.round(b.price*100)*b.quantity, 0)/100
  return <Cart.Provider value={{...cart,total,adjust,
    clear:() => set(empty), apply:code => set(current => ({...current,code}))}}>
    {children}
  </Cart.Provider>
}

export function Counter() {
  const {items} = useBasket()
  return <Link to="/cart">Корзина · {items.reduce((n,b) => n+b.quantity,0)}</Link>
}
export function Add({book}) {
  const {items,adjust} = useBasket()
  const count = items.find(row => row.id === book.id)?.quantity || 0
  if (count) return <Link to="/cart">В корзине · {count}</Link>
  return <button disabled={!book.stock} onClick={() => adjust(book,1)}>
    {book.stock ? 'В корзину' : 'Нет в наличии'}
  </button>
}

function useOffer(code, total) {
  const [result, set] = useState({})
  useEffect(() => {
    if (!code) return
    let current = true
    api('promo/check/', 'POST', {code,total}).then(data => {
      if (current) set({code,total,discount:Number(data.discount)})
    }).catch(error => {
      if (current) set({code,total,error:error.message})
    })
    return () => { current = false }
  }, [code,total])
  if (!code) return {discount:0}
  if (result.code !== code || result.total !== total) return {pending:true,discount:0}
  return {discount:0,...result}
}

export function Basket({checkout = false}) {
  const {items,code,total,clear,apply,adjust} = useBasket()
  const [text, type] = useState(code)
  const {user} = useAccount()
  const [model, set] = useState({})
  const go = useNavigate()
  const offer = useOffer(code,total)
  const title = checkout ? 'Оформление' : 'Корзина'
  useTitle(title)
  const task = useSubmit(async () => {
    const order = await api('orders/', 'POST', {...model,code,
      items:items.map(({id,quantity}) => ({book:id, quantity}))})
    clear()
    go('/orders/' + order.id,{replace:true})
  })
  if (!items.length) return <><h1>Корзина пуста</h1><Link to="/">Выбрать книгу</Link></>
  const needsAge = items.some(b => b.age === 18)
  const today = new Date()
  const cutoff = new Date(today.getFullYear()-18,today.getMonth(),today.getDate())
  const blocked = needsAge && user && (!user.birth_date || new Date(user.birth_date+'T00:00') > cutoff)
  const invalid = blocked || offer.pending || Boolean(offer.error)
  const fields = {model, set, error:task.error}
  return <>
    <h1>{title}</h1>
    <div className="split">
      <section className="stack">
        {items.map(b => <div key={b.id} className="paper row spread">
          {b.picture && <img className="thumb" src={host+b.picture} alt=""/>}
          <div><Link to={'/books/'+b.id}>{b.title}</Link><br/>{money(b.price)} × {b.quantity} · {b.age}+</div>
          {!checkout && <div className="row">
            <button className="bare" aria-label={'Уменьшить количество '+b.title} onClick={() => adjust(b,b.quantity-1)}>−</button>
            {b.quantity}
            <button className="bare" aria-label={'Добавить экземпляр '+b.title} disabled={b.quantity >= b.stock} onClick={() => adjust(b,b.quantity+1)}>+</button>
            <button className="bare" onClick={() => adjust(b,0)}>Убрать</button>
          </div>}
          <strong>{money(b.price*b.quantity)}</strong>
        </div>)}
        {checkout && <Link to="/cart">Вернуться к корзине</Link>}
        {needsAge && <div role={blocked ? 'alert' : undefined}>
          Книги 18+ доступны совершеннолетним. {blocked && <Link to="/orders">Проверьте дату рождения в профиле</Link>}
        </div>}
      </section>
      <section className="paper stack">
        {!checkout && <form onSubmit={e => { e.preventDefault(); apply(text.trim().toUpperCase()) }}>
          <label>Промокод<input maxLength={30} value={text} onChange={e => type(e.target.value)}/></label>
          <div className="row">
            <button disabled={!text.trim() || offer.pending}>Применить</button>
            {code && <button className="bare" type="button" onClick={() => { apply(''); type('') }}>Убрать код</button>}
          </div>
        </form>}
        {offer.pending && 'Проверяем код…'}
        {offer.error && <p role="alert">{code} неприменим. {offer.error}</p>}
        <div>Книги · {money(total)}</div>
        <div>Скидка {code} · {money(offer.discount)}</div>
        <strong>Итого · {money(total-offer.discount)}</strong>
        {checkout ? <form onSubmit={task.submit}>
          <Field {...fields} label="Получатель" name="recipient" maxLength={120} pattern=".*\S.*"/>
          <Field {...fields} label="Телефон" name="phone" type="tel" pattern="\+?[0-9]{10,15}" title="10–15 цифр"/>
          <Field {...fields} label="Адрес доставки" name="address" maxLength={250} pattern=".*\S.*"/>
          <Send task={task} disabled={invalid}>Оформить заказ</Send>
        </form> : <button disabled={invalid} onClick={() => go('/checkout')}>К оформлению</button>}
      </section>
    </div>
  </>
}
