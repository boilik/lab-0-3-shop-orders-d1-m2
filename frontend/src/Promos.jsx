import {useState} from 'react'
import {api} from './api'
import {useData, useSubmit, useTitle, Send, Field, Pending, money} from './ui'

const initial = {kind:'percent',minimum:0,limit:10}
function Disable({id,refresh}) {
  const task = useSubmit(async () => {
    if (!confirm('Отключить промокод?')) return
    await api('staff/promos/'+id+'/disable/','POST')
    refresh()
  })
  return <form onSubmit={task.submit}><Send task={task}>Отключить</Send></form>
}

export default function Promos() {
  useTitle('Промокоды')
  const codes = useData('staff/promos/')
  const [model,set] = useState(initial)
  const task = useSubmit(async () => {
    if (model.ends <= model.starts) throw Error('Окончание должно быть позже начала.')
    await api('staff/promos/','POST',{...model,
      starts:new Date(model.starts).toISOString(),ends:new Date(model.ends).toISOString()})
    set(initial)
    codes.reload()
  })
  const field = {model,set,error:task.error}
  return <>
    <h1>Промокоды</h1>
    <div className="split">
      <section className="stack">
        {codes.data ? codes.data.map(p => <div className="paper row spread" key={p.id}>
          <div><strong>{p.code} · {p.kind === 'percent' ? Number(p.amount)+'%' : money(p.amount)}</strong>
            <p>От {money(p.minimum)} · Использовано {p.used} из {p.limit}</p>
            <div>До {new Date(p.ends).toLocaleString('ru-RU')}</div>
          </div>
          {p.active ? <Disable id={p.id} refresh={codes.reload}/> : 'Отключён'}
        </div>) : <Pending query={codes}/>}
      </section>
      <form className="paper" onSubmit={task.submit}>
        <h2>Новый промокод</h2>
        <Field {...field} label="Код" name="code" maxLength={30} pattern=".*\S.*"/>
        <Field {...field} label="Тип" name="kind" options={[{id:'percent',name:'Проценты'},{id:'fixed',name:'Рубли'}]}/>
        <Field {...field} label="Размер скидки" name="amount" type="number" step="0.01" min={0.01}
          max={model.kind === 'percent' ? 100 : 99999999.99}/>
        <Field {...field} label="Минимальная сумма" name="minimum" type="number" step="0.01" min={0}/>
        <Field {...field} label="Лимит" name="limit" type="number" min={1} max={2147483647}/>
        <Field {...field} label="Начало" name="starts" type="datetime-local"/>
        <Field {...field} label="Окончание" name="ends" type="datetime-local" min={model.starts}/>
        <Send task={task}>Создать код</Send>
      </form>
    </div>
  </>
}
