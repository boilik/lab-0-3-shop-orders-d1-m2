import {useEffect, useState} from 'react'
import {Link, useParams, useSearchParams} from 'react-router'
import {host} from './api'
import {useData, useTitle, useDebounce, Pending, Pager, money} from './ui'

function Search({value, update}) {
  const [text, set] = useState(value)
  const delayed = useDebounce(text)
  useEffect(() => {
    if (delayed !== value) update('q', delayed)
  }, [delayed, value, update])
  return <label>Поиск<input type="search" value={text} placeholder="Название или автор"
    maxLength={160} onChange={e => set(e.target.value)}/></label>
}

export function Catalog({staff = false, action}) {
  const [params, change] = useSearchParams()
  const books = useData((staff ? 'staff/' : '') + 'books/?' + params)
  const opts = useData('options/')
  useTitle(staff ? 'Управление книгами' : 'Каталог')
  function update(key, value) {
    const next = new URLSearchParams(params)
    if (key !== 'page') next.delete('page')
    if (value) next.set(key, value)
    else next.delete(key)
    change(next, {replace:key === 'q'})
  }
  function filter(name, label, list) {
    return <label>{label}<select value={params.get(name) || ''} onChange={e => update(name,e.target.value)}>
      <option value="">{name === 'sort' ? 'По названию' : 'Все'}</option>
      {list?.map(o => <option value={o.id} key={o.id}>{o.name}</option>)}
    </select></label>
  }
  return <>
    <div className="row spread"><h1>{staff ? 'Книги' : 'Каталог'}</h1>
      {staff ? <Link className="button" to="/staff/books/new">Добавить книгу</Link>
        : <span>{books.data && 'Найдено книг · ' + books.data.count}</span>}</div>
    <div className="filters">
      <Search key={params.get('q')} value={params.get('q') || ''} update={update}/>
      {filter('genre','Жанр',opts.data?.genres)}
      {filter('author','Автор',opts.data?.authors)}
      <label>Год<input type="number" placeholder="Все" min={1} max={9999} value={params.get('year') || ''}
        onChange={e => update('year',e.target.value)}/></label>
      {filter('age','Возраст',[0,6,12,16,18].map(id => ({id,name:id+'+'})))}
      {filter('sort','Сортировка',[{id:'price',name:'Сначала дешевле'},{id:'-price',name:'Сначала дороже'}])}
      <button className="bare" onClick={() => change({})}>Сбросить</button>
    </div>
    {opts.error && <Pending query={opts}/>}
    {!books.data ? <Pending query={books}/> : <>
      {!books.data.count && <p>Ничего не найдено. Попробуйте снять фильтры.</p>}
      <div className="grid">{books.data.results.map(book =>
        <article key={book.id}>
          <Link to={(staff ? '/staff' : '') + '/books/' + book.id}>
            <div className="cover">{book.picture ? <img src={host + book.picture} alt=""/> : <span>Нет обложки</span>}<span>{book.age}+</span></div>
            <h2>{book.title}</h2>
          </Link>
          <div className="muted">{book.author_names.join(', ')}</div>
          <div className="row spread price">
            <strong>{money(book.price)}</strong>
            {staff ? <Link to={'/staff/books/'+book.id}>Изменить</Link> : action?.(book)}
          </div>
        </article>)}</div>
      <Pager data={books.data} page={Number(params.get('page') || 1)} change={n => update('page', n)}/>
    </>}
  </>
}

export function Details({action}) {
  const {id} = useParams()
  const query = useData('books/' + id + '/')
  const book = query.data
  useTitle(book?.title || 'Книга')
  if (!book) return <Pending query={query}/>
  return <div className="detail">
    <div className="cover">{book.picture ? <img src={host + book.picture} alt={book.title}/> : <span>Нет обложки</span>}</div>
    <section>
      <Link to="/">Все книги</Link>
      <h1>{book.title}</h1>
      <h2>{book.author_names.join(', ')}</h2>
      <p>{book.genre_name} · {book.age}+ · {book.publisher_name}, {book.year}</p>
      <p>{book.description}</p><p>В наличии {book.stock} шт.</p>
      <div className="row"><strong>{money(book.price)}</strong>{action?.(book)}</div>
    </section>
  </div>
}
