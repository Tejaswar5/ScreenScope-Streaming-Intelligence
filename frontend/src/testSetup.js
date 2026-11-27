import '@testing-library/jest-dom/vitest'

const storageData = new Map()

const testStorage = {
  get length() {
    return storageData.size
  },
  clear() {
    storageData.clear()
  },
  getItem(key) {
    return storageData.has(String(key)) ? storageData.get(String(key)) : null
  },
  setItem(key, value) {
    storageData.set(String(key), String(value))
  },
  removeItem(key) {
    storageData.delete(String(key))
  },
  key(index) {
    return Array.from(storageData.keys())[index] ?? null
  },
}

Object.defineProperty(window, 'localStorage', {
  configurable: true,
  value: testStorage,
})

Object.defineProperty(globalThis, 'localStorage', {
  configurable: true,
  value: testStorage,
})
