# BASE10 compartible — RTX 5080 / Ryzen 9800X3D

Configuración elegida tras ver mundo e imagen correcta caminando y conduciendo
en un equipo con **32 GB RAM**. Es una base experimental, no una garantía de
estabilidad, seguridad, 30 FPS ni compatibilidad de todos los efectos. La variante
con **64 GB de RAM** requiere una comparación medida: más RAM no aumenta los 16 GB físicos de VRAM de la GPU
ni demuestra que desaparezcan los tirones o la corrupción de imagen.

Esta carpeta contiene **sólo textos, scripts, licencia y parche**. No contiene
juego, partidas, ejecutables, SDK, shaders, imágenes, logs ni cachés. Hace falta
el juego propio completo; tener sólo su EXE no basta. No descarga juego ni SDK,
no modifica antivirus/Windows y no inicia nada al importar o comprobar el plan.

## Equipo de referencia verificado

| Componente | Equipo donde se eligió BASE10 |
| --- | --- |
| CPU | AMD Ryzen 7 9800X3D, 8 núcleos / 16 hilos |
| GPU | NVIDIA GeForce RTX 5080, 16 GB de VRAM |
| RAM instalada | 32 GB |
| Sistema | Windows 11 Pro, versión 10.0.26300 / build 26300 |
| Driver informado por Windows | 32.0.16.2101 |
| Salida del perfil base | 2560 × 1440 (1440p) |

La comparación con la misma CPU/GPU y **64 GB de RAM** está
**pendiente**: este paquete no incluye resultados medidos de esa variante.
Los datos anteriores identifican el entorno de referencia; no son requisitos
mínimos ni una promesa de rendimiento para otro equipo o driver.

## Cambios incluidos en BASE10

El parche reproducible contiene **9 archivos modificados y 2 añadidos** sobre el
commit fijado. Los cambios de código local y los ajustes upstream se distinguen
a continuación; que una opción esté activada no demuestra una ganancia causal.

| Cambio incluido | Mecanismo y límite |
| --- | --- |
| Espera de pipelines (`pipeline/make.rs`) | Termina la espera cuando el trabajo se aplaza por memoria y ya no está en cola; ese aplazamiento no se trata como un timeout consumido. Mantiene la distinción con trabajo nuevamente en cola y no obliga a compilar sin memoria. |
| Presión de commit (`host.rs`, `memguard.rs`) | Permite reclamar los pools libres ya existentes también al alcanzarse el suelo de commit disponible **actual**, sin contar crecimiento hipotético del archivo de paginación. Conserva los suelos de admisión y los recursos vivos. No garantiza recuperar toda la RAM. |
| Copias idle de VRAM (`resource.rs`, `VICTORY_VRAM_IDLE_FIX=1`) | Corrige un segundo filtro que impedía aplicar la política elegida cuando coincidían presión RAM y VRAM. Conserva edad, referencias, estado de escritura y retirada diferida; retirar una copia no equivale a liberación física inmediata. |
| Herramienta de pipelines (`pipeline/known.rs`, `pipeline/library.rs`, ejemplo `prepare_used_masked.rs`) | Añade preparación dirigida de variantes masked y verificación load-only separada, conservando las recetas normales. Es una herramienta auxiliar de la fuente; este lanzador no la ejecuta ni distribuye recetas o cachés del juego. |
| Pool CPU opcional (`shadow.rs`) | El parche incluye el experimento `VICTORY_RAM_IDLE_TRIM`, pero BASE10 lo deja **OFF** (`0`). No se presenta como ahorro demostrado ni como una corrección activa. |
| Observador de cámara (`draw.rs`, `host.rs`, `streamline/fsr/camera.rs` y nuevo `rawtrace.rs`) | Diagnóstico CPU acotado con `VICTORY_RAW_CAMERA_TRACE=1`: registra una cámara candidata. No cambia el render ni implementa streaming por zonas o un radio de 1000 m; las unidades espaciales no están validadas. |
| Cristales/reflejos (`VICTORY_RAYMISS_KEEP=1`) | Ajuste ya disponible en el upstream fijado, conservado tras observar cristales más limpios en una prueba. Persistieron otros artefactos; no prueba corrección total de cristales, brillo o reflejos. |
| Alias y descriptores (`VICTORY_ALIAS_TARGETS=0`, `VICTORY_DYNAMIC_SLOTS=393216`) | Dos opciones upstream disponibles en F10, seleccionadas para esta base. No son un trasplante completo de la release oficial 29.02 ni prueban por sí solas menos RAM o más FPS. |

Esta base se seleccionó tras comprobar la carga del mundo, el control del personaje
y una imagen correcta en recorridos a pie y en vehículo. La evaluación visual y la
fluidez percibida son distintas de una comparación A/B de la misma escena. Un HUD instantáneo de FPS
no es la media de conducción. **No se ha demostrado una ganancia causal, 30 FPS
sostenidos ni que RAM/VRAM estén resueltas**; la presión de memoria seguía siendo
un punto de investigación.

BASE10 no activa ni incorpora los posteriores cambios de retirada ordenada de
Recursos V2, el reclaim de listas idle ni el contador global de asignaciones del
diagnóstico 15. Tampoco incluye streaming de 1000 m. El diagnóstico de cámara y
POOL_STATS sí pertenecen a esta base. Las partidas y las cachés calentadas de
las pruebas locales se excluyen del paquete, por lo que una carga nueva puede
comportarse de otra forma.

## 1. Qué ejecutable usar

BASE10 añade código local: un release oficial puede ignorar silenciosamente
`VICTORY_VRAM_IDLE_FIX` y `VICTORY_RAW_CAMERA_TRACE`. Por eso el lanzador acepta:

- El F10 original con SHA-256
  `f10c5d53d3f585d9e333190fd764436a76a53c0f5c99169aa118c1202e362712`.
- Una reconstrucción de la fuente exacta, junto a su recibo
  `victory.exe.base10.json`, creado por `compilar.ps1`.

El hash identifica bytes; no es un análisis de malware. El recibo local tampoco
es una firma. No se promete reconstruir el mismo hash F10 con otra versión MSVC.
El paquete usa BASE10 elegida, **no** el diagnóstico 15 de contadores del allocator.

## 2. Compilar la fuente exacta (si no tiene ese F10)

Requisitos instalados manualmente: Git, Python **3.11+**, Rust **1.98.1** para
`x86_64-pc-windows-msvc`, MSVC C++ x64 y Windows SDK con `dxc.exe`. Abra una
**Developer PowerShell x64**. Los scripts no instalan estas herramientas.

Obtenga el repositorio público y fije el commit, nunca HEAD cambiante:

```powershell
git clone https://github.com/trustno1-coder/VIctory-NVIDIA.git VIctory-base10
git -C VIctory-base10 checkout --detach 829188e969ffd2907e5867c5d9aca29bd91cb1b6
git -C VIctory-base10 status --short
# Debe estar limpio. Cambie PAQUETE por la ruta absoluta de esta carpeta.
git -C VIctory-base10 apply --check 'PAQUETE\patches\0001-base10.patch'
git -C VIctory-base10 apply 'PAQUETE\patches\0001-base10.patch'
python -B 'PAQUETE\base10.py' --action verify-source --source 'RUTA_ABSOLUTA\VIctory-base10'
```

Se comprueban los **429 archivos** del manifiesto `fuente-base10.json` tras
normalizar CRLF a LF. El parche modifica 9 archivos y añade 2; incluye las
herramientas auxiliares de aquella fuente, que el lanzamiento normal no ejecuta.
La fuente y el parche se fijan al commit
[`829188e`](https://github.com/trustno1-coder/VIctory-NVIDIA/tree/829188e969ffd2907e5867c5d9aca29bd91cb1b6).

**En una instalación sin caché Cargo**, descargue explícitamente las dependencias
antes del build. Este paso manual usa red; `--frozen` por sí solo fallará si faltan:

```powershell
cd 'RUTA_ABSOLUTA\VIctory-base10'
cargo +1.98.1 fetch --locked --target x86_64-pc-windows-msvc
& 'PAQUETE\compilar.ps1' -SourceDir 'RUTA_ABSOLUTA\VIctory-base10'
```

El build usa `--frozen --release -p victory --target x86_64-pc-windows-msvc
--jobs 2`, `+crt-static`, sin features diagnósticas ni `--all-features`. Si usa
Rust portable, indique `-RustBinDir 'RUTA_ABSOLUTA\rust\bin'`. No compile con
el juego abierto o con la memoria casi agotada. Se exige la fuente fijada; no
se ejecuta `cargo fmt`, no se desactivan guardias y no se fuerza el sistema.
El build emite el EXE y su recibo al directorio `target-base10`; consérvelos juntos.

Si su política bloquea `compilar.ps1`, puede ejecutar los mismos pasos manualmente
en una Developer PowerShell x64, sin cambiar esa política. Compruebe primero que
`rustup toolchain list` ya incluye 1.98.1; no se instala desde el build:

```powershell
python -B 'PAQUETE\base10.py' --action verify-source --source 'RUTA_ABSOLUTA\VIctory-base10'
cd 'RUTA_ABSOLUTA\VIctory-base10'
# Use una shell nueva sin variables VICTORY_* de otras pruebas.
$env:RUSTFLAGS = '-C target-feature=+crt-static'
$env:VICTORY_BUILD_NAME = 'v2026.11.29.01 + BASE10-compartida'
$env:CARGO_TARGET_DIR = Join-Path (Get-Location) 'target-base10'
cargo +1.98.1 build --frozen --release -p victory --target x86_64-pc-windows-msvc --jobs 2
# SÓLO si cargo terminó con código 0:
python -B 'PAQUETE\base10.py' --action receipt --source 'RUTA_ABSOLUTA\VIctory-base10' --victory-exe "$env:CARGO_TARGET_DIR\x86_64-pc-windows-msvc\release\victory.exe"
```

## 3. Configurar rutas propias y revisar antes de jugar

Copie `config.ejemplo.toml` como `config.usuario.toml` y rellene rutas **absolutas**.
La copia local está ignorada: no la comparta porque contiene sus rutas personales.
Use `game_dir` si el EXE suelto está fuera de la carpeta de datos del juego.

```powershell
& .\iniciar.ps1                   # Sólo plan; sin crear HOME ni iniciar juego
& .\iniciar.ps1 -Accion prepare   # Sólo prepara estado privado, con juego cerrado
& .\iniciar.ps1 -Accion play      # Inicio manual explícito
```

Puede sustituir valores con `-VictoryExe`, `-GameExe`, `-GameDir`, `-StreamlineDir`,
`-StateRoot`, `-Perfil` o `-RTExperimental`. Si Windows bloquea scripts, revise su
política habitual; este paquete no cambia ExecutionPolicy ni la configuración.
La alternativa directa, que no ejecuta scripts PowerShell, es:

```powershell
python -B .\base10.py --action plan
python -B .\base10.py --action prepare
python -B .\base10.py --action play --preset nativo
# Ejemplo opcional: --preset dlss-quality-fg2 (requiere SDK propio)
```

Por defecto, el estado nuevo queda en `LOCALAPPDATA/VIctory-Base10-Compartida`.
Cada perfil tiene HOME y caché separados; todos comparten **sólo el DATA nuevo
del mismo jugador**, para continuar su progreso. El paquete no incluye ni importa partidas
existentes, ni copia o restaura datos de otras instalaciones. Para usar su propio progreso,
haga primero su copia de seguridad y siga el mecanismo de importación del runtime
manualmente. No apunte `state_root` a un directorio ajeno lleno.

El inicio reaplica el preset y hace una copia local `victory-settings.anterior.txt`.
Los ajustes F1 de la sesión pueden funcionar, pero se sustituyen al próximo inicio;
para cambiar DLSS/FG/RT de forma persistente elija el perfil/configuración. No se
resetea DATA. No borre cachés automáticamente entre mediciones. Los reinicios F1
pueden prolongar el lanzador; éste mantiene su bloqueo hasta que ya no vea el juego
ni VIctory y pasen 12 s. El código de salida es el del primer proceso, no toda la cadena.

## 4. Perfiles expuestos

| Perfil | DLSS | FG | RT/BVH |
| --- | --- | --- | --- |
| `nativo` (base) | OFF | OFF | OFF |
| `dlss-quality` | Quality | OFF | OFF |
| `dlss-quality-fg2` | Quality | 2x | OFF |
| `todo-experimental` | Quality | 2x | ON experimental |

Todos usan salida 1440, Series X y límite 1000. `rt_experimental=true` o
`-RTExperimental` permite RT explícito en otro perfil. Para volver a base:
`-Perfil nativo`, `rt_experimental=false` y sin `-RTExperimental`.

Los seis valores de menú y argv coinciden; FG OFF es **0**, FG 2x es **2**
(el valor legado 1 también representaba 2x). El núcleo conserva ALIAS_TARGETS=0,
DYNAMIC_SLOTS=393216, VRAM_IDLE_FIX=1, RAYMISS_KEEP=1, RAW_CAMERA_TRACE=1,
POOL_STATS=1, PROCESS_MEMORY/MEMORY_TRACE/PROCESS_HEAPS/RAM_IDLE_TRIM=0.
WAVE_FOLDED se deja sin definir. Cámara sólo observa una candidata CPU;
**no implementa streaming por radio de 1000 m**. No se añaden RetireOrder,
Coalesce ni otros parches de pruebas posteriores. Reflexión estimada OFF,
ambient 0.8, aire/niebla 1.5, WaterLight=0 y CardAwake=0 reproducen la imagen base.
La exclusión de shaders `LEAVE_OUT` usa el default upstream del commit, sin copiar
presets de versiones nuevas. Se limpian todas las variables VICTORY heredadas.

## 5. NVIDIA y RT: archivos propios, sin desbloqueadores

DLSS/FG requiere NVIDIA Streamline. Consígalo manualmente desde el proyecto
[oficial NVIDIA-RTX/Streamline](https://github.com/NVIDIA-RTX/Streamline), aceptando
sus licencias, o revise/ejecute manualmente `Get-NVIDIA-DLSS.cmd` / `victory get-dlss`
de la fuente fijada. Su script fija Streamline **v2.14.16** y comprueba firma NVIDIA;
no omita esa comprobación. Aquí no se llama a esos descargadores.

`streamline_dir` debe ser la carpeta que contiene estas ocho DLL:
`sl.interposer.dll`, `sl.common.dll`, `sl.dlss.dll`, `sl.dlss_g.dll`,
`sl.reflex.dll`, `sl.pcl.dll`, `nvngx_dlss.dll`, `nvngx_dlssg.dll`.
También se detecta `nvidia-sdk/Streamline/bin/x64` junto a su VIctory, si ya existe.
La ruta se pone en el entorno **antes** de preparar el runtime y en `--set`.
No se necesita MFG Unlocker para RTX 5080; se deja desactivado.

RT activa la ruta real `VICTORY_BVH_BUILDER=1` y exige `XboxBvhBuilder.dll` en
`game_dir`, procedente de su propio paquete. No se suministra esa DLL.
Esta implementación de RT/BVH está incompleta: puede producir corrupción,
exceso de brillo, sombras ausentes, lentitud y más presión de memoria. No basta
una RTX 5080 para garantizar que funcione. Mantener RAYMISS_KEEP=1 no demuestra
que se corrijan todos los cristales/whiteouts. No se cambian guardias ni flags
de depuración BVH. Si falla la imagen, cierre normalmente y vuelva a `nativo`.

## 6. Comparación 32 GB frente a 64 GB

Primero compare **nativo**, mismo EXE/hash, misma partida propia, escena, cámara,
hora/clima, recorrido y duración. Registre aparte la primera carga con caché fría
y una repetición ya calentada. La primera sesión con FG puede hacer precarga o
reinicios automáticos del runtime; no se desactivan esos mecanismos.

Use `comparacion.ejemplo.json` como plantilla vacía. Separe FPS renderizados de
FPS presentados con FG, y el HUD instantáneo de una media ponderada del tramo.
Anote intervalos >100 ms, pausas/menús/foco y confirmación visual. Compare private
y working set como medidas distintas; registre commit usado/límite contemporáneo,
margen físico y VRAM/budget sin sumarlos como si fueran RAM independiente.
Una lectura puntual de GPU no es una media, y fallos de página no prueban paging
duro. No active el censo PROCESS_MEMORY para medir FPS: puede perturbar la sesión.

Después pruebe un cambio gráfico a la vez. 64 GB pueden aportar margen de RAM,
pero no prueban causalidad ni más FPS. Sin la misma escena/caché no hay A/B justo.

## 7. Comprobaciones de este paquete

`python -B -m unittest -v test_base10.py` usa únicamente fixtures temporales y no
ejecuta el juego, Cargo ni DLL. Se comprobó el parche contra los textos exactos
del pin y los 11 resultados coinciden con BASE10. Estas pruebas no validan imagen,
rendimiento, ausencia de malware ni que un juego concreto termine de cargar.
En el host de preparación la entrada `.ps1` fue bloqueada por ExecutionPolicy;
se verificó su sintaxis sin cambiar la política y se probaron los cuatro planes
por la entrada Python, con fixtures y sin iniciar un EXE.
El SHA del parche y el manifiesto están en `PAQUETE-SHA256.json`.

Véase `NOTICE.md` y `COPYING` para atribución/licencia GPL y redistribución.
