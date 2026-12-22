import * as SecureStore from 'expo-secure-store'

const key = 'polka.auth'
export async function read() {
  const value = await SecureStore.getItemAsync(key)
  return value ? JSON.parse(value) : null
}
export function write(pair) {
  return pair ? SecureStore.setItemAsync(key,JSON.stringify(pair)) : SecureStore.deleteItemAsync(key)
}
