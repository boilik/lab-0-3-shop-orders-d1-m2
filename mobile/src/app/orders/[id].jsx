import {useEffect,useState,useCallback} from 'react'
import {ScrollView,View,Alert,ActivityIndicator,Platform} from 'react-native'
import {useLocalSearchParams} from 'expo-router'
import {SafeAreaView} from 'react-native-safe-area-context'
import {request,states} from '../../api'
import {T,Panel,Button,s} from '../../ui'

const labels={confirmed:'Подтвердить',cancelled:'Отменить заказ',shipped:'Передать в доставку',done:'Завершить'}

export default function Order() {
  const {id}=useLocalSearchParams()
  const [order,set]=useState(null)
  const [error,fail]=useState('')
  const [busy,wait]=useState(true)
  const path='staff/orders/'+id+'/'
  const submit=useCallback(async status=>{
    wait(true)
    fail('')
    try { set(await request(path+(status?'status/':''),status?{status}:undefined)) }
    catch (e) { fail(e.message) }
    finally { wait(false) }
  },[path])
  useEffect(()=>{ void Promise.resolve().then(() => submit()) },[submit])
  function confirmChange(status) {
    const message='Заказ №'+id+' · '+labels[status]+'?'
    if (Platform.OS==='web') {
      if (window.confirm(message)) submit(status)
    } else {
      Alert.alert('Изменение статуса',message,[
        {text:'Назад',style:'cancel'},
        {text:labels[status],onPress:()=>submit(status),style:status==='cancelled'?'destructive':'default'}
      ])
    }
  }
  return <SafeAreaView style={{flex:1}} edges={['bottom','left','right']}>
    <ScrollView contentContainerStyle={s.stack}>
      {order && <>
        <T big>№{id} · {states[order.status]}</T>
        <Panel><T>{order.recipient}</T><T>{order.phone}</T><T>{order.address}</T></Panel>
        <Panel>
          {order.items.map(i=><T key={i.book}>{i.title} · {i.quantity} × {i.price} ₽</T>)}
          {!!order.code && <T>{order.code} · скидка {order.discount} ₽</T>}
          <T big>Итого {order.total} ₽</T>
        </Panel>
      </>}
      <View style={{flex:1}}/>
      {busy && <ActivityIndicator/>}
      {!!error && <><T error>{error}</T><Button onPress={()=>submit()}>Повторить</Button></>}
      {order?.transitions.map(status=><Button key={status} disabled={busy}
        secondary={status==='cancelled'} onPress={()=>confirmChange(status)}>{labels[status]}</Button>)}
    </ScrollView>
  </SafeAreaView>
}
