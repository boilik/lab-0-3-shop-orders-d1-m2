// Только для проверки экранов в браузере. На Android используется SecureStore.
export async function read() {
  return JSON.parse(sessionStorage.getItem('polka.preview') || 'null')
}
export async function write(pair) {
  if (pair) sessionStorage.setItem('polka.preview',JSON.stringify(pair))
  else sessionStorage.removeItem('polka.preview')
}
