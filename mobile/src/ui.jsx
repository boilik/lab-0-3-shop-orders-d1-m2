import {createContext, useContext} from 'react'
import {Pressable, Text, View, StyleSheet, useColorScheme} from 'react-native'

const light = {bg:'#f8f6f0',card:'#fffefa',ink:'#19352f',accent:'#185645',on:'#fff',red:'#a33214'}
const dark = {bg:'#101c1b',card:'#1c332f',ink:'#fff8e9',accent:'#a4e1c4',on:'#102720',red:'#ffb099'}
export const useColors = () => useColorScheme() === 'dark' ? dark : light
export const Auth = createContext(null)
export const useAuth = () => useContext(Auth)
export const s = StyleSheet.create({
  stack:{padding:18,gap:14,flexGrow:1},
  row:{flexDirection:'row',flexWrap:'wrap',gap:10},
  button:{minWidth:46,minHeight:48,paddingHorizontal:15,paddingVertical:12,borderRadius:12,alignItems:'center',justifyContent:'center'},
  input:{minHeight:50,paddingHorizontal:14,borderWidth:1,borderRadius:10,fontSize:17},
  card:{padding:18,gap:10,borderRadius:16,minHeight:48},
})
export function T({children,big,error}) {
  const c=useColors()
  return <Text style={{fontWeight:big?'700':'400',fontSize:big?23:17,color:error?c.red:c.ink}}>{children}</Text>
}
export function Button({children,onPress,disabled,secondary}) {
  const c=useColors()
  return <Pressable accessibilityRole="button" disabled={disabled} onPress={onPress}
    style={({pressed})=>[s.button,{opacity:disabled||pressed?0.65:1,backgroundColor:secondary?c.card:c.accent}]}>
    <Text style={{fontSize:16,fontWeight:'600',color:secondary?c.ink:c.on}}>{children}</Text>
  </Pressable>
}
export function Panel({children}) {
  const c=useColors()
  return <View style={[s.card,{backgroundColor:c.card}]}>{children}</View>
}
