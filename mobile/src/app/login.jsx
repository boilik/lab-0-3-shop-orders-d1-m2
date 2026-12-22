import {useState} from 'react'
import {KeyboardAvoidingView, Platform, TextInput, ScrollView} from 'react-native'
import {SafeAreaView} from 'react-native-safe-area-context'
import {useAuth, useColors, s, T, Button} from '../ui'

export default function Login() {
  const {login}=useAuth()
  const c=useColors()
  const [username,name]=useState('')
  const [password,pass]=useState('')
  const [busy,wait]=useState(false)
  const [error,fail]=useState('')
  async function submit() {
    if (busy) return
    wait(true)
    fail('')
    try { await login({username:username.trim(),password}) }
    catch (e) { fail(e.message) }
    finally { wait(false) }
  }
  const style=[s.input,{color:c.ink,borderColor:c.accent,backgroundColor:c.card}]
  return <SafeAreaView style={{flex:1}}>
    <KeyboardAvoidingView style={{flex:1}} behavior={Platform.OS==='ios'?'padding':'height'}>
      <ScrollView contentContainerStyle={[s.stack,{justifyContent:'center'}]} keyboardShouldPersistTaps="handled">
        <T big>Полка · Заказы</T><T>Вход для сотрудников</T>
        <T>Логин</T>
        <TextInput style={style} value={username} onChangeText={name} accessibilityLabel="Логин"
          autoCorrect={false} autoCapitalize="none" autoComplete="username" returnKeyType="next"/>
        <T>Пароль</T>
        <TextInput style={style} value={password} onChangeText={pass} accessibilityLabel="Пароль"
          secureTextEntry autoComplete="current-password" returnKeyType="done" onSubmitEditing={submit}/>
        {!!error && <T error>{error}</T>}
        <Button onPress={submit} disabled={busy||!username.trim()||!password}>{busy?'Проверяем…':'Войти'}</Button>
      </ScrollView>
    </KeyboardAvoidingView>
  </SafeAreaView>
}
