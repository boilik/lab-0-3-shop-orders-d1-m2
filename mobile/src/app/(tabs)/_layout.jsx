import {Tabs} from 'expo-router'
import {Text} from 'react-native'
import {useColors} from '../../ui'

function icon(symbol) {
  function Icon({color}) {
    return <Text style={{color,fontSize:21}}>{symbol}</Text>
  }
  return Icon
}

export default function Menu() {
  const c=useColors()
  return <Tabs screenOptions={{
    headerStyle:{backgroundColor:c.card},headerTintColor:c.ink,
    tabBarStyle:{backgroundColor:c.card},tabBarActiveTintColor:c.accent,tabBarInactiveTintColor:c.ink,
    sceneStyle:{backgroundColor:c.bg}
  }}>
    <Tabs.Screen name="index" options={{title:'Заказы',tabBarIcon:icon('☰')}}/>
    <Tabs.Screen name="profile" options={{title:'Профиль',tabBarIcon:icon('◎')}}/>
  </Tabs>
}
