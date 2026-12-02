# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/);
versiones según [SemVer](https://semver.org/lang/es/).

## [2027-A.0] - 2026-12-02

### Agregado

- **cohort**: soportar motor JPlag multi-lenguaje y verificarlo en doctor (`71e3002`)
- **cohort**: matriz de similitud de un lote de entregas sobre el AST (`bd8878a`)
- **docente**: weyl suggest propone refactorizaciones comparando con la solución, solo con --docente (QoL #1028) (`9c2caf1`)

### Cambiado

- **similitud**: check-plagiarism pasa a weyl similarity y el plagio de cohorte queda en dredd (N-ECO-12) (`1f9fb0e`)
- **cli**: tomar el contrato de línea de comandos y los textos en español de yutani (N-ECO-14) (`5531583`)

### Corregido

- **cli**: anotar dict de datos en cohort_cmd para mypy (`4b204f6`)
- **plugin**: no tomar la solución de la cátedra por la entrega (`16798dc`)
- **mensajes**: unificar términos con el apunte (lazo, tiempo límite, falla) (`41dd28a`)
- **plugin**: informar a ripley la versión real de weyl (`3fefa34`)

### Documentación

- **readme**: sincronizar referencia generada de comandos (`fe74c0a`)
- **readme**: actualizar información de contacto (`a83f6b2`)
- **readme**: códigos de salida y salida JSON en la referencia generada (N-ECO-09) (`4a9558d`)
- **manual**: instalar desde git y no desde la ruta local del docente (N-ECO-21) (`9e884ff`)
- **readme**: referencia generada de requisitos por sistema y comandos (N-ECO-09) (`222a065`)

### Mantenimiento

- **workflows**: actualizar actions a versiones con Node.js 24 (`d886bc8`)
- **deps**: actualizar pin de yutani a 6e42d7ab (`c335a21`)
- **deps**: actualizar URL de yutani a INGCOM-UNRN (`d8dcf73`)
- **mypy**: tipos del paquete sin errores y exigidos en el CI (`15f4aee`)
- **ruff**: exigir las reglas B (bugbear, sin B008) (`e4fc0c6`)
- **deps**: sube yutani a cf49348 (problemas de YAML en español) y alinea fijaciones (`c98ae9f`)
- **deps**: subir yutani a 31f79c9 (taxonomía común de hallazgos) (`9576c50`)
- **deps**: subir yutani a 4b99a42 (N-ECO-14) (`98ca0a6`)

## [0.2.0] - 2026-09-28

Primera versión con registro de cambios; lo anterior está en el historial de git.

### Agregado

- **cli**: cumplir el contrato de línea de comandos de LINEAMIENTOS §3.2 (N-ECO-04) (`86355d7`)

### Corregido

- **tipos**: importar los nombres de typing usados en anotaciones (N-ECO-08) (`6d573e0`)

### Documentación

- agregar el texto de la licencia GPL-3.0-or-later que declara pyproject (N-ECO-06) (`a726686`)
- incorporar manual de uso integral y referencia tecnica (weyl) (`9fef133`)

### Mantenimiento

- **calidad**: verificar errores de Python y dependencias vulnerables (N-ECO-08, N-ECO-13) (`0f655d3`)
- **deps**: mover las dependencias de desarrollo a dependency-groups (N-ECO-07) (`76df7f7`)
