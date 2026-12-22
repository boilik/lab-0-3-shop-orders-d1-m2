import {useState} from 'react'
import {ScrollView,View,TextInput,KeyboardAvoidingView,Platform} from 'react-native'
import {useAuth,useColors,T,Panel,Button,s} from '../../ui'
import {request} from '../../api'

export default function Profile() {
  const {user,logout}=useAuth()
  const c=useColors()
  const [code,type]=useState('')
  const [amount,enter]=useState('')
  const [busy,wait]=useState(false)
  const [result,show]=useState('')
  const [error,fail]=useState('')
  async function check() {
    wait(true)
    show('')
    fail('')
    try {
      const offer=await request('promo/check/',{code,total:amount.replace(',','.')})
      show(offer.code+' · скидка '+offer.discount+' ₽')
    } catch (e) { fail(e.message) }
    finally { wait(false) }
  }
  const style=[s.input,{color:c.ink,borderColor:c.accent}]
  return <KeyboardAvoidingView style={{flex:1}} behavior={Platform.OS==='ios'?'padding':'height'}>
    <ScrollView contentContainerStyle={s.stack} keyboardShouldPersistTaps="handled">
      <Panel><T big>{user?.username}</T><T>Сотрудник магазина «Полка»</T></Panel>
      <Panel>
        <T big>Проверить скидку</T>
        <T>Промокод</T>
        <TextInput style={style} value={code} onChangeText={v=>{type(v);show('');fail('')}}
          accessibilityLabel="Промокод" autoCapitalize="characters" maxLength={30}/>
        <T>Сумма, ₽</T>
        <TextInput style={style} value={amount} onChangeText={v=>{enter(v);show('');fail('')}}
          accessibilityLabel="Сумма" keyboardType="decimal-pad"/>
        {!!result && <T>{result}</T>}
        {!!error && <T error>{error}</T>}
        <Button onPress={check} disabled={busy||!code.trim()||!amount}>Проверить</Button>
      </Panel>
      <View style={{flex:1}}/>
      <Button secondary onPress={logout}>Выйти</Button>
    </ScrollView>
  </KeyboardAvoidingView>
}
