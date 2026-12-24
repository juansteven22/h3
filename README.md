# Preparación de la prueba Android

## Resultado actual

Hay tres modelos de prueba del proyecto, con esqueletos de 25, 27 y 27 nodos,
y doce clips nuevos de transformación. Los clips se articularon para cada
esqueleto; no son animaciones extraídas de Halo 3. No interpolan una malla entre
dos criaturas: reproducen salida, cambio de cuerpo y llegada. Falta revisión visual
dentro del juego. El paquete público de Halonimator de 16 nodos no se mezcló con
estos esqueletos.

`assets_test/maps/c10.map` se compiló con Invader. Se volvieron a extraer sus
18 tags de prueba para comprobar nodos de modelo y colisión, checksums, nombres
de clips y capacidad de escalada. Las fuentes y el mapa R2V13 se conservan aparte.
El mapa de prueba por sí solo no contiene la IA nativa nueva.

El adaptador incluye un cargador de perfil de prueba. Su archivo de activación
es `flood_pureforms_test.bin`, de 48 bytes, generado junto al mapa. Contiene
los índices explícitos de paleta, cantidad de entradas y las identidades de
esqueleto. No busca tags por nombre. Un archivo ausente, truncado, con índices
inválidos o que no corresponda a los modelos cargados impide la activación.
Después de cargar una partida, el perfil puede volver a registrar los actores.

El archivo se abre respecto al directorio de trabajo de datos del juego. La
ubicación efectiva de ese directorio en Android y la carga del perfil aún
deben comprobarse al ejecutar la APK. Los parámetros de daño, distancia y demora
son ajustes de prueba, no valores recuperados de los tags comerciales.

## APK: todavía no generada

La compilación oficial se realiza en Linux/WSL. En el equipo actual, WSL devuelve
`E_ACCESSDENIED`, Docker no permite acceder al daemon y no hay SDK/NDK configurado.
`android_test/preflight.json` registra la inspección; no es una APK ni acredita
una compilación completa del motor.

Se prepararon `tools/build_android_test.py` y
`.github/workflows/android-flood-test.yml` para compilar en un runner Linux de
GitHub Actions. El flujo todavía no se ha ejecutado. Descarga la revisión fijada,
aplica el parche del motor y utiliza el instalador de dependencias de upstream.
Necesita que GitHub Actions esté habilitado y acceso de red para esas dependencias.
Si una etapa falla, hay que corregirla y repetir la compilación; no hay resultado
Android validado hasta obtener el artefacto.

La APK se prepara con `applicationId = com.halo.decomp.pureformstest` para que
tenga su propia instalación y directorio de datos. No sustituye la aplicación
actual. Después de una compilación correcta, el artefacto esperado es
`android_test/OpenCE_Flood_Pureforms_Test.apk`. Es una compilación debug para
pruebas, sin validación de juego en el teléfono.

Solo se necesitan el workflow, el script y `integration/opence_pureforms.patch`
en el repositorio de compilación. No se deben incluir mapas ni recursos del juego
en ese repositorio. Los avisos de origen ya se incluyen en el parche.

## Publicacion desde la copia local completa

La copia local del proyecto incluye `Publicar_Compilacion_Halo.cmd`, en la
carpeta principal `halo`. Este lanzador publica solo los seis archivos de
compilacion/documentacion revisados en `juansteven22/h3`, rama
`flood-android-test`. Git puede pedir la autenticacion habitual del propietario.
El informe queda en `android_test/publish_report.json`. Los lanzadores locales
no forman parte del repositorio publico de compilacion.

La guia local `docs/EJECUTAR_COMPILACION.md` explica la publicacion y la recogida
opcional mediante `Recoger_APK_Halo.cmd`. Este ultimo requiere GitHub CLI ya
instalado y autenticado. Los registros de compilacion tambien se conservan en
el artefacto `OpenCE-Flood-Build-Logs`, incluso si el trabajo falla.

Estos scripts realizan el flujo normal de compilacion del proyecto. No
conceden acceso adicional a ChatGPT, no cambian permisos de Windows y no
instalan ni reemplazan datos del telefono.

## Comprobaciones al tener la APK

1. Instalar la aplicación de prueba y darle sus propios datos del juego mediante
   el flujo normal de OpenCE. Conservar los datos y partidas de la aplicación actual.
2. Usar la copia de prueba de `c10.map` y colocar su perfil binario en el directorio
   de datos que usa el motor. Verificar primero que el perfil se activa.
3. Comprobar salida y llegada de las seis transiciones, que el cuerpo anterior
   solo desaparece al terminar su clip y que no se duplica ni se pierde el actor.
4. Observar acercamiento, daño a distancia y transición pared-suelo. Probar carga
   de partida, muerte e interrupción de animaciones. Registrar problemas visuales,
   colisión y rendimiento antes de ampliar el número de Flood activos.

No se ha instalado ni modificado nada en el teléfono durante esta preparación.
