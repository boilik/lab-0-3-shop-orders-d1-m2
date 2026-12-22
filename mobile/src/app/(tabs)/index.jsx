import {useEffect,useState,useRef,useCallback} from 'react'
import {View,Pressable,FlatList,ActivityIndicator} from 'react-native'
import {router,usePathname} from 'expo-router'
import {useColors,T,Button,s} from '../../ui'
import {request,states} from '../../api'

export default function Queue() {
  const c=useColors()
  const [filter,choose]=useState('')
  const [orders,set]=useState([])
  const [busy,wait]=useState(true)
  const [error,fail]=useState('')
  const [next,page]=useState(null)
  const version=useRef(0)
  const pending=useRef(false)

  const load=useCallback(async (n=1) => {
    if (pending.current && n>1) return
    const id=++version.current
    pending.current=true
    wait(true)
    fail('')
    try {
      const result=await request('staff/orders/?page='+n+(filter?'&status='+filter:''))
      if (id!==version.current) return
      set(previous => n===1 ? result.results :
        [...previous,...result.results.filter(row => !previous.some(item=>item.id===row.id))])
      page(result.next ? n+1 : null)
    } catch (e) {
      if (id===version.current) fail(e.message)
    } finally {
      if (id===version.current) {
        pending.current=false
        wait(false)
      }
    }
  },[filter])

  const path=usePathname()
  useEffect(() => {
    const revision = version
    const timer=setTimeout(() => load(),0)
    return () => { clearTimeout(timer); revision.current++ }
  },[load,path])

  return <FlatList data={orders} contentContainerStyle={s.stack}
    refreshing={busy && orders.length>0} onRefresh={()=>load()}
    onEndReachedThreshold={0.35}
    onEndReached={()=>{if (next && !error && !busy) load(next)}}
    keyExtractor={item=>String(item.id)}
    ListHeaderComponent={<View style={s.row}>
      {Object.entries({'':'Все',...states}).map(([key,title])=>
        <Button key={key} secondary={filter!==key} onPress={()=>{
          if (key!==filter) { set([]);page(null);choose(key) }
        }}>{title}</Button>)}
    </View>}
    ListEmptyComponent={busy ? <ActivityIndicator color={c.accent}/> : !error && <T>Заказов пока нет</T>}
    ListFooterComponent={error ? <View style={{gap:12}}><T error>{error}</T>
      <Button onPress={()=>load()}>Повторить</Button></View> : null}
    renderItem={({item})=><Pressable accessibilityRole="button"
      style={[s.card,{backgroundColor:c.card}]} onPress={()=>router.push('/orders/'+item.id)}>
      <T big>№{item.id} · {states[item.status]}</T>
      <T>{item.recipient} · {item.total} ₽</T>
      <T>{new Date(item.created).toLocaleDateString('ru-RU')}</T>
    </Pressable>}/>
}



