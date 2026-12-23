// На Windows старые версии Ninja не поддерживают длинные пути к файлам .o.
// CMake сокращает их с помощью хеша каталога при достижении указанного лимита.
const fs = require('node:fs')
const path = require('node:path')
const file = path.join(__dirname, 'android', 'app', 'build.gradle')
const original = fs.readFileSync(file, 'utf8')
const marker = '    defaultConfig {'
if (!original.includes(marker)) throw Error('Проверьте секцию defaultConfig в android/app/build.gradle')
if (!original.includes('CMAKE_OBJECT_PATH_MAX=')) {
  const block = marker + '\n' + [
    '        externalNativeBuild {',
    '            cmake { arguments "-DCMAKE_OBJECT_PATH_MAX=240" }',
    '        }',
  ].join('\n')
  fs.writeFileSync(file, original.replace(marker, block))
}
console.log('Android: длина путей CMake ограничена.')
