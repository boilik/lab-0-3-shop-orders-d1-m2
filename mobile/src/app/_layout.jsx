import {useEffect, useState} from 'react'
import {Stack} from 'expo-router'
import {View, ActivityIndicator} from 'react-native'
import {StatusBar} from 'expo-status-bar'
import {Auth, useColors, T, Button, s} from '../ui'
import {read,write} from '../vault'
import {request,onExpiry} from '../api'

export default function Root() {
  const c = useColors()
  const [user,set] = useState(null)
  const [checking,check] = useState(true)
  const [error,fail] = useState('')
  async function restore() {
    check(true)
    fail('')
    try {
      if (await read()) {
        const profile = await request('auth/me/')
        if (profile.role === 'manager') set(profile)
        else await write(null)
      }
    } catch (e) { fail(e.message) }
    finally { check(false) }
  }
  useEffect(() => {
    onExpiry(() => set(null))
    void Promise.resolve().then(restore)
  }, [])
  async function logout() {
    await write(null)
    set(null)
  }
  async function login(credentials) {
    await write(await request('auth/token/', credentials))
    try {
      const me = await request('auth/me/')
      if (me.role !== 'manager') throw Error('Для работы с заказами нужен аккаунт сотрудника.')
      set(me)
    } catch (e) {
      await write(null)
      throw e
    }
  }
  if (checking || error) return <View style={[s.stack,{backgroundColor:c.bg,justifyContent:'center'}]}>
    {checking ? <ActivityIndicator color={c.accent}/> : <>
      <T error>{error}</T><Button onPress={restore}>Повторить</Button>
      <Button secondary onPress={async()=>{await logout();fail('')}}>Ко входу</Button>
    </>}
  </View>
  return <Auth.Provider value={{user,login,logout}}>
    <StatusBar style="auto"/>
    <Stack screenOptions={{headerStyle:{backgroundColor:c.card},headerTintColor:c.ink,contentStyle:{backgroundColor:c.bg}}}>
      <Stack.Protected guard={!user}>
        <Stack.Screen name="login" options={{headerShown:false}}/>
      </Stack.Protected>
      <Stack.Protected guard={!!user}>
        <Stack.Screen name="(tabs)" options={{headerShown:false}}/>
        <Stack.Screen name="orders/[id]" options={{title:'Состав заказа'}}/>
      </Stack.Protected>
    </Stack>
  </Auth.Provider>
}
