import {useEffect,useRef,useState} from 'react'
import {View,TextInput,Image,FlatList,ScrollView,KeyboardAvoidingView,Platform,ActivityIndicator} from 'react-native'
import {SafeAreaView} from 'react-native-safe-area-context'
import Storage from '@react-native-async-storage/async-storage'
import {base,request,states} from '../api'
import {useAuth,useColors,T,Panel,Button,s} from '../ui'

const tabs = ['Каталог','Корзина','Профиль']
const money = value => Number(value).toFixed(2)+' ₽'
const fields = {recipient:'Получатель',phone:'Телефон',address:'Адрес',code:'Промокод (если есть)'}

function Feed({orders,add,items}) {
  const [rows,setRows]=useState([])
  const [page,setPage]=useState(1)
  const [more,setMore]=useState(false)
  const [busy,wait]=useState(true)
  const [error,fail]=useState('')
  const [retry,again]=useState(0)
  const [query,search]=useState('')
  const [term,filter]=useState('')
  const c=useColors()
  useEffect(()=>{
    let live=true
    const path=orders?'orders/?':'books/?q='+encodeURIComponent(term)+'&'
    request(path+'page='+page).then(data=>{
      if(!live) return
      setRows(prev=>page===1?data.results:[...prev,...data.results])
      setMore(!!data.next)
    }).catch(e=>{if(live) fail(e.message)}).finally(()=>{if(live) wait(false)})
    return ()=>{live=false}
  },[page,term,orders,retry])
  function reload(q) {
    fail('');wait(true);setPage(1);filter(q);setRows([]);again(n=>n+1)
  }
  return <View style={{flex:1}}>
    {!orders && <View style={{flexDirection:'row',gap:8,paddingHorizontal:16}}>
      <TextInput value={query} onChangeText={search} style={[s.input,{flex:1,color:c.ink,borderColor:c.accent}]}
        placeholder="Книга или автор" placeholderTextColor={c.ink} accessibilityLabel="Поиск"
        onSubmitEditing={()=>reload(query.trim())}/>
      <Button onPress={()=>reload(query.trim())}>Найти</Button>
    </View>}
    <FlatList data={rows} keyExtractor={row=>String(row.id)} contentContainerStyle={s.stack}
      onRefresh={()=>reload(term)} refreshing={busy&&page===1}
      onEndReachedThreshold={0.25}
      onEndReached={()=>{if(!busy&&more&&!error){wait(true);setPage(page+1)}}}
      ListEmptyComponent={!busy&&!error?<T>{orders?'Заказов пока нет':'Книги не найдены'}</T>:null}
      ListFooterComponent={error?<Panel><T error>{error}</T><Button onPress={()=>{fail('');wait(true);again(n=>n+1)}}>Повторить</Button></Panel>:busy?<ActivityIndicator color={c.accent}/>:null}
      renderItem={({item:b})=>{
        if(orders) return <Panel>
          <T big>№{b.id} · {states[b.status]}</T>
          <T>{new Date(b.created).toLocaleDateString('ru-RU')}</T>
          {b.items.map(i=><T key={i.book}>{i.title} × {i.quantity} · {money(i.price*i.quantity)}</T>)}
          {!!b.code&&<T>{b.code} · скидка {money(b.discount)}</T>}
          <T big>Итого {money(b.total)}</T>
        </Panel>
        const qty=items.find(i=>i.id===b.id)?.quantity||0
        return <Panel><View style={{flexDirection:'row',gap:14}}>
          {!!b.picture&&<Image resizeMode="contain" source={{uri:base+b.picture}} style={{width:91,height:146}}/>}
          <View style={{flex:1,gap:6}}>
            <T big>{b.title}</T><T>{b.author_names.join(', ')}</T>
            <T>{b.year} · {b.age}+ · {money(b.price)}</T>
            <Button disabled={qty>=b.stock} onPress={()=>add(b,qty+1)}>
              {!b.stock?'Нет в наличии':qty?'В корзине: '+qty:'В корзину'}
            </Button>
          </View>
        </View></Panel>
      }}/>
  </View>
}

export default function Shop(){
  const {user,logout}=useAuth()
  const key='polka.cart.'+user?.id
  const c=useColors()
  const [tab,go]=useState(0)
  const [items,set]=useState([])
  const [ready,setReady]=useState(false)
  const [form,fill]=useState({recipient:'',phone:'',address:'',code:''})
  const [error,fail]=useState('')
  const [busy,wait]=useState(false)
  const lock=useRef(false)
  useEffect(()=>{
    let live=true
    Storage.getItem(key).then(raw=>{
      const list=JSON.parse(raw||'[]')
      if(live&&Array.isArray(list)) set(list.filter(i=>i?.id&&i.quantity>0))
    }).catch(()=>{if(live) fail('Не удалось прочитать корзину.')}).finally(()=>{if(live)setReady(true)})
    return ()=>{live=false}
  },[key])
  useEffect(()=>{
    if(ready) Storage.setItem(key,JSON.stringify(items)).catch(()=>fail('Корзина не сохранена на устройстве.'))
  },[items,key,ready])
  function change(book,quantity){
    if(lock.current) return
    fail('')
    set(prev=>{
      const rest=prev.filter(i=>i.id!==book.id)
      if(!quantity)return rest
      const row={...book,quantity}
      return prev.some(i=>i.id===book.id)?prev.map(i=>i.id===book.id?row:i):[...prev,row]
    })
  }
  async function submit(){
    if(lock.current||!items.length)return
    if(!form.recipient.trim()||!form.address.trim()||!/^\+?[0-9]{10,15}$/.test(form.phone.trim())){
      fail('Укажите получателя, адрес и телефон из 10–15 цифр.');return
    }
    lock.current=true;wait(true);fail('')
    try {
      await request('orders/',{...form,items:items.map(i=>({book:i.id,quantity:i.quantity}))})
      set([]);fill({recipient:'',phone:'',address:'',code:''});go(2)
    }catch(e){fail(e.message)}
    finally{lock.current=false;wait(false)}
  }
  const count=items.reduce((sum,i)=>sum+i.quantity,0)
  if(!ready)return <ActivityIndicator/>
  return <SafeAreaView style={{flex:1,backgroundColor:c.bg}}>
    <View style={{padding:18}}><T big>{tab===2?user?.username+' · Мои заказы':tabs[tab]}</T></View>
    {tab===0&&<Feed add={change} items={items}/>}
    {tab===2&&<><Feed orders/><Button secondary onPress={logout}>Выйти</Button></>}
    {tab===1&&<KeyboardAvoidingView style={{flex:1}} behavior={Platform.OS==='ios'?'padding':'height'}>
      <ScrollView contentContainerStyle={s.stack} keyboardShouldPersistTaps="handled">
        {!count?<Panel><T>Корзина пуста</T><Button onPress={()=>go(0)}>Открыть каталог</Button></Panel>:<>
          {items.map(i=><Panel key={i.id}>
            <T big>{i.title}</T><T>{money(i.price)} × {i.quantity}</T>
            <View style={s.row}>
              <Button disabled={busy} onPress={()=>change(i,i.quantity-1)}>−</Button>
              <Button disabled={busy||i.quantity>=i.stock} onPress={()=>change(i,i.quantity+1)}>+</Button>
              <Button disabled={busy} secondary onPress={()=>change(i,0)}>Убрать</Button>
            </View>
          </Panel>)}
          <T big>Сумма {money(items.reduce((sum,i)=>sum+i.quantity*i.price,0))}</T>
          <T>Скидку и наличие проверит магазин при оформлении.</T>
          {Object.entries(fields).map(([field,label])=><View key={field} style={{gap:6}}>
            <T>{label}</T><TextInput style={[s.input,{color:c.ink,borderColor:c.accent}]}
              editable={!busy} accessibilityLabel={label} value={form[field]}
              keyboardType={field==='phone'?'phone-pad':'default'}
              onChangeText={v=>fill(prev=>({...prev,[field]:v}))}/>
          </View>)}
          {!!error&&<T error>{error}</T>}
          <Button onPress={submit} disabled={busy}>{busy?'Отправляем…':'Оформить заказ'}</Button>
        </>}
      </ScrollView>
    </KeyboardAvoidingView>}
    <View style={{flexDirection:'row',padding:6,backgroundColor:c.card}}>
      {tabs.map((label,i)=><View key={label} style={{flex:1}}>
        <Button disabled={busy} secondary={i!==tab} onPress={()=>go(i)}>{i===1&&count?label+' · '+count:label}</Button>
      </View>)}
    </View>
  </SafeAreaView>
}
