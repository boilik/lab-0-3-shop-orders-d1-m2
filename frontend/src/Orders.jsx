import {useRef, useState} from 'react'
import {Link, useParams, useSearchParams} from 'react-router'
import {api} from './api'
import {useAccount} from './Account'
import {useData, useTitle, useSubmit, Send, Field, money, states, Pager, Pending} from './ui'

function Profile() {
  const {user,setUser} = useAccount()
  const [model,set] = useState({birth_date:user.birth_date})
  const [saved,note] = useState(false)
  const task = useSubmit(async () => {
    setUser(await api('auth/me/','PATCH',model))
    note(true)
  })
  return <form className="paper" onSubmit={task.submit}>
    <h2>{user.username}</h2>
    <Field label="Дата рождения" type="date" name="birth_date" model={model}
      max={new Date().toISOString().slice(0,10)} error={task.error} set={x => { note(false); set(x) }}/>
    <Send task={task}>Сохранить</Send>
    {saved && <span role="status">Дата сохранена</span>}
  </form>
}

export default function Orders({staff = false}) {
  const [params,change] = useSearchParams()
  const path = staff ? 'staff/orders/' : 'orders/'
  const query = useData(path+'?'+params)
  const title = staff ? 'Заказы' : 'Личный кабинет'
  useTitle(title)
  const data = query.data
  return <>
    <h1>{title}</h1>
    <div className="split">
      <section className="stack">
        {!data ? <Pending query={query}/> : <>
          {!data.count && <p>Пока нет заказов</p>}
          {data.results.map(o => <Link className="paper row spread" to={'/'+path+o.id} key={o.id}>
            <span>Заказ №{o.id} · {new Date(o.created).toLocaleDateString('ru-RU')}</span>
            <span>{states[o.status]}</span><strong>{money(o.total)}</strong>
          </Link>)}
          <Pager data={data} page={Number(params.get('page') || 1)}
            change={page => change({...Object.fromEntries(params),page})}/>
        </>}
      </section>
      {staff ? <label>Статус<select value={params.get('status') || ''}
        onChange={e => change(e.target.value ? {status:e.target.value} : {})}>
        <option value="">Все</option>
        {Object.entries(states).map(([v,s]) => <option value={v} key={v}>{s}</option>)}
      </select></label> : <Profile/>}
    </div>
  </>
}

export function Receipt({staff = false}) {
  const {id} = useParams()
  const path = (staff ? 'staff/' : '')+'orders/'+id+'/'
  const query = useData(path)
  const order = query.data
  useTitle('Заказ №'+id)
  const task = useSubmit(async () => {
    if (!confirm('Изменить статус заказа №'+id+'?')) return
    await api(path+(staff ? 'status/' : 'cancel/'),'POST',{status:next.current})
    query.reload()
  })
  const next = useRef(null)
  if (!order) return <Pending query={query}/>
  return <>
    <Link to={staff ? '/staff/orders' : '/orders'}>К списку заказов</Link>
    <h1>Заказ №{id}</h1>
    <div className="split">
      <section className="paper stack">
        {order.items.map(i => <div key={i.book} className="row spread">
          <span>{i.title} × {i.quantity}</span><strong>{money(i.price*i.quantity)}</strong>
        </div>)}
        <hr/>
        <span>Скидка {order.code} · {money(order.discount)}</span>
        <strong>Итого · {money(order.total)}</strong>
      </section>
      <section className="paper stack">
        <h2>{states[order.status]}</h2>
        <div>{order.recipient} · {order.phone}<br/>{order.address}</div>
        {order.transitions.map(status =>
          <button key={status} disabled={task.busy} onClick={e => { next.current=status; task.submit(e) }}>
            {({confirmed:'Подтвердить',shipped:'Передать в доставку',done:'Завершить',cancelled:'Отменить заказ'})[status]}
          </button>)}
        {task.error && <p role="alert">{task.error.message}</p>}
      </section>
    </div>
  </>
}
