import {useEffect, useState} from 'react'
import {useNavigate, useParams} from 'react-router'
import {api, host} from './api'
import {useData, useTitle, useSubmit, Send, Field, Pending} from './ui'

function Editor({initial, options}) {
  const [book,set] = useState(initial)
  const [file,select] = useState(null)
  const [preview,show] = useState('')
  const go = useNavigate()
  useEffect(() => {
    if (!file) return
    const url = URL.createObjectURL(file)
    show(url)
    return () => URL.revokeObjectURL(url)
  }, [file])
  const task = useSubmit(async () => {
    const data = new FormData()
    for (const k of ['title','description','year','age','genre','publisher','stock','price']) data.append(k,book[k])
    for (const id of book.authors) data.append('authors',id)
    if (file) data.append('image',file)
    await api('staff/books/'+(book.id ? book.id+'/' : ''),book.id ? 'PATCH' : 'POST',data)
    go('/staff/books?q='+encodeURIComponent(book.title))
  })
  const field = {model:book, set, error:task.error}
  return <form className="paper" onSubmit={task.submit}>
    <Field {...field} label="Название книги" name="title" maxLength={160} pattern=".*\S.*"/>
    <Field {...field} label="Аннотация" name="description" pattern=".*\S.*"/>
    <div className="split">
      <section className="stack">
        <label>Авторы
          <select required multiple value={book.authors.map(String)}
            onChange={e => set({...book,authors:Array.from(e.target.selectedOptions,x => x.value)})}>
            {options.authors.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
          </select>
          {task.error?.fields?.authors && <small role="alert">{task.error.fields.authors}</small>}
        </label>
        <Field {...field} name="publisher" label="Издательство" options={options.publishers}/>
        <Field {...field} name="genre" label="Жанр" options={options.genres}/>
        <Field {...field} name="age" label="Маркировка" options={[0,6,12,16,18].map(id => ({id,name:id+'+'}))}/>
      </section>
      <section className="stack">
        <Field {...field} name="year" type="number" label="Год издания" min={1} max={9999}/>
        <Field {...field} name="price" type="number" label="Цена, ₽" min={0.01} max={99999999.99} step="0.01"/>
        <Field {...field} name="stock" type="number" label="Остаток" min={0} max={2147483647}/>
        <label>Обложка<input type="file" accept="image/*" onChange={e => select(e.target.files[0])}/>
          {task.error?.fields?.image && <small role="alert">{task.error.fields.image}</small>}
        </label>
        {(file || book.picture) && <img className="thumb" src={file ? preview : host+book.picture} alt="Предпросмотр"/>}
      </section>
    </div>
    <Send task={task}>Сохранить книгу</Send>
  </form>
}

export default function EditBook() {
  const {id} = useParams()
  const fresh = id === 'new'
  const book = useData(fresh ? null : 'staff/books/'+id+'/')
  const options = useData('options/')
  const title = fresh ? 'Добавить книгу' : 'Редактировать книгу'
  useTitle(title)
  if (!options.data) return <Pending query={options}/>
  if (!fresh && !book.data) return <Pending query={book}/>
  return <><h1>{title}</h1>
    <Editor key={id} initial={fresh ? {authors:[]} : book.data} options={options.data}/></>
}
