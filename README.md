# ProMeteo · Proyecto II — Ingesta climática en Python

## Objetivo

ProMeteo es una aplicación desarrollada en Python que permite
centralizar, validar, almacenar y consultar mediciones meteorológicas
de diferentes municipios de la Comunidad de Madrid.

El Proyecto II amplía las funcionalidades desarrolladas en el
Proyecto I mediante la integración de datos meteorológicos externos
obtenidos de Open-Meteo y la implementación de un proceso ETL
(Extract, Transform, Load).

La aplicación permite combinar mediciones introducidas manualmente
con mediciones obtenidas automáticamente desde la API, utilizando
un modelo de datos común y conservando la procedencia de cada registro.

## Contexto y problema

El Ayuntamiento cuenta con estaciones automáticas, pero parte de
la red urbana depende todavía de mediciones manuales enviadas en
partes de papel al final de la jornada.

Esto provoca retrasos y errores de formato que dificultan:

- Centralizar las mediciones de diferentes municipios.
- Detectar errores humanos y valores meteorológicos fuera de rango.
- Identificar situaciones de riesgo por calor, viento o lluvia.
- Mantener un histórico meteorológico fiable.
- Integrar datos procedentes de diferentes fuentes.
- Evitar registros duplicados.
- Comparar mediciones manuales y automáticas.
- Garantizar la trazabilidad de los datos almacenados.

ProMeteo aborda estas necesidades mediante la digitalización de
registros manuales, la integración de una API meteorológica y la
normalización de los datos antes de almacenarlos.

## Evolución del proyecto

### Proyecto I

- Registro manual de mediciones meteorológicas.
- Validación de fechas, zonas y valores numéricos.
- Persistencia de registros en archivos JSON.
- Consulta del histórico y filtrado por zona.
- Modificación y eliminación de registros.
- Control de duplicados.
- Sistema de alertas meteorológicas.
- Interfaces de consola, escritorio y web.
- Cálculo de estadísticas.
- Pruebas automatizadas.

### Proyecto II

- Integración de Open-Meteo como fuente externa.
- Catálogo de 37 municipios de la Comunidad de Madrid.
- Normalización de nombres de municipios.
- Implementación del proceso ETL.
- Modelo común para registros manuales y automáticos.
- Identificación de la procedencia mediante el campo `fuente`.
- Validación de unidades y estructura de las respuestas de la API.
- Tratamiento de valores nulos e inválidos.
- Control de duplicados mediante una clave compuesta.
- Almacenamiento conjunto de ambas fuentes.
- Visualización unificada del histórico en consola.
- Ampliación de las pruebas automatizadas.

## Funcionalidades disponibles

La interfaz principal de consola dispone de siete opciones:

| Opción | Función |
|---|---|
| 1. Registrar | Introduce y almacena una medición manual validada. |
| 2. Consultar por zona | Muestra las mediciones manuales y automáticas de un municipio. |
| 3. Consultar histórico local | Muestra todos los registros almacenados en formato tabular. |
| 4. Consultar Open-Meteo | Obtiene, transforma y almacena datos externos de un municipio y rango de fechas. |
| 5. Modificar | Permite seleccionar un registro y modificar uno de sus campos. |
| 6. Borrar | Solicita confirmación antes de eliminar un registro. |
| 7. Salir | Finaliza la aplicación. |

Las consultas locales y el registro manual pueden realizarse sin
conexión a Internet.

La consulta de Open-Meteo requiere conexión a Internet.

## Modelo interno de datos

Los registros manuales y automáticos utilizan la misma estructura,
tomando como referencia las mediciones diarias de Open-Meteo.

| Campo | Tipo | Descripción |
|---|---|---|
| `fecha` | str | Fecha de la medición en formato YYYY-MM-DD. |
| `zona` | str | Nombre normalizado del municipio. |
| `temperatura` | float | Temperatura media diaria en °C. |
| `humedad` | float | Humedad relativa media diaria en %. |
| `viento` | float | Velocidad máxima diaria del viento en km/h. |
| `lluvia` | float | Precipitación acumulada diaria en mm. |
| `fuente` | str | Procedencia del registro: manual u open-meteo. |

### Ejemplo de registro manual

```json
{
    "fecha": "2024-06-05",
    "zona": "Madrid",
    "temperatura": 23.0,
    "humedad": 60.0,
    "viento": 21.0,
    "lluvia": 0.0,
    "fuente": "manual"
}
```

### Ejemplo de registro automático

```json
{
    "fecha": "2024-06-05",
    "zona": "Madrid",
    "temperatura": 22.5,
    "humedad": 65.0,
    "viento": 20.5,
    "lluvia": 0.0,
    "fuente": "open-meteo"
}
```

Los valores anteriores son ficticios y se utilizan únicamente para
ilustrar la estructura de los registros.

Ambos registros pueden coexistir en el histórico porque proceden
de fuentes diferentes.

El campo `fuente` es asignado por la aplicación y no forma parte
de los campos editables del menú de modificación.

## Validación de datos

La aplicación comprueba los datos antes de incorporarlos al histórico.

| Campo | Valores admitidos |
|---|---|
| Fecha | Desde 2021-01-01 hasta la fecha actual. |
| Zona | Municipio incluido en el catálogo activo. |
| Temperatura | Entre -50 y 50 °C. |
| Humedad | Entre 0 y 100 %. |
| Viento | Entre 0 y 250 km/h. |
| Lluvia | Entre 0 y 800 mm. |
| Fuente | manual u open-meteo. |

Los límites numéricos son inclusivos.

También se rechazan valores numéricos no finitos, valores booleanos
utilizados como mediciones y fechas con formatos incorrectos.

En los registros automáticos se comprueba adicionalmente:

- La estructura de la respuesta de Open-Meteo.
- La existencia de los campos meteorológicos necesarios.
- La correspondencia entre las fechas y los valores recibidos.
- Las unidades de medida.
- La ausencia de valores nulos en cada medición incorporada.

Los registros automáticos incompletos o inválidos se descartan.
No se sustituyen valores desconocidos por ceros ni se inventan
mediciones meteorológicas.

## Normalización de municipios

El catálogo activo contiene 37 municipios de la Comunidad de Madrid.

Los municipios y sus coordenadas se configuran en `config.json`.

La normalización permite reconocer un mismo municipio aunque el
usuario introduzca diferencias de mayúsculas, minúsculas, tildes
o espacios.

| Entrada | Nombre almacenado |
|---|---|
| madrid | Madrid |
| MADRID | Madrid |
| Madrid | Madrid |
| mostoles | Móstoles |
| MOSTOLES | Móstoles |
| alcala de henares | Alcalá de Henares |
| ALCALÁ DE HENARES | Alcalá de Henares |

El nombre almacenado para los nuevos registros de consola corresponde
al nombre definido en el catálogo activo.

La denominación `Madrid Capital` se ha sustituido por `Madrid`.

Las zonas anteriores que no pertenecen al catálogo actual no se
admiten como nuevos municipios desde la consola.

La normalización se centraliza en `ecoclima/validaciones.py` para
evitar duplicar esta lógica en otros módulos.

## Integración con Open-Meteo

Open-Meteo proporciona datos meteorológicos mediante una API HTTP.

ProMeteo utiliza este proveedor para consultar datos meteorológicos
diarios correspondientes a un municipio y un intervalo de fechas.

### Variables meteorológicas

| Campo de Open-Meteo | Campo interno | Unidad |
|---|---|---|
| `time` | `fecha` | YYYY-MM-DD |
| `temperature_2m_mean` | `temperatura` | °C |
| `relative_humidity_2m_mean` | `humedad` | % |
| `wind_speed_10m_max` | `viento` | km/h |
| `precipitation_sum` | `lluvia` | mm |

Las consultas se realizan utilizando la zona horaria `Europe/Madrid`.

Se solicitan explícitamente las unidades Celsius, kilómetros por
hora y milímetros.

La transformación comprueba que las unidades recibidas coincidan
con las esperadas por el modelo interno.

Actualmente, la consulta histórica utiliza la geocodificación de
Open-Meteo para obtener las coordenadas del municipio.

El uso directo de las coordenadas configuradas y su verificación
geográfica quedan pendientes de revisión.

### Documentación del proveedor

- Open-Meteo: https://open-meteo.com/
- API histórica: https://open-meteo.com/en/docs/historical-weather-api
- Geocodificación: https://open-meteo.com/en/docs/geocoding-api

## Proceso ETL

El proceso ETL permite obtener información de una fuente externa,
adaptarla al modelo interno y almacenarla de forma controlada.

```mermaid
flowchart TD
    A[API Open-Meteo] --> B[Extract: obtener respuesta JSON]
    B --> C[Transform: validar estructura y unidades]
    C --> D[Normalizar municipio, fecha y tipos]
    D --> E{Registro válido}
    E -->|No| F[Descartar registro]
    E -->|Sí| G[Asignar fuente open-meteo]
    H[Registro manual] --> I[Validar y normalizar]
    I --> J[Asignar fuente manual]
    G --> K[Control de duplicados]
    J --> K
    K --> L{Clave existente}
    L -->|Sí| M[Rechazar u omitir duplicado]
    L -->|No| N[Load: guardar en JSON]
    N --> O[Histórico unificado]
    O --> P[Consultas y alertas]
```

### 1. Extract — Extracción

La fase de extracción obtiene los datos meteorológicos mediante
peticiones HTTP a Open-Meteo.

Responsabilidades:

- Consultar el municipio solicitado.
- Obtener sus coordenadas mediante geocodificación.
- Solicitar los datos del intervalo de fechas indicado.
- Recuperar la respuesta en formato JSON.
- Gestionar errores de conexión y respuestas no válidas.
- Aplicar el tiempo de espera configurado.

Módulo responsable:

`ecoclima/openmeteo.py`

Función principal:

`obtener_datos_openmeteo()`

### 2. Transform — Transformación

La fase de transformación convierte la respuesta externa al modelo
interno de ProMeteo.

Responsabilidades:

- Comprobar la estructura de la respuesta.
- Validar las unidades meteorológicas.
- Normalizar los nombres de los municipios.
- Validar fechas y rangos numéricos.
- Convertir las mediciones numéricas a `float`.
- Descartar registros incompletos o inválidos.
- Asignar la fuente `open-meteo`.
- Generar registros con la estructura interna común.

La transformación no realiza peticiones HTTP ni modifica
directamente el archivo JSON.

Módulos responsables:

- `ecoclima/openmeteo.py`
- `ecoclima/validaciones.py`

Función principal:

`transformar_datos_openmeteo()`

### 3. Load — Carga

La fase de carga incorpora los registros transformados al histórico
meteorológico local.

Responsabilidades:

- Comprobar la clave de identificación de cada registro.
- Evitar la incorporación de duplicados.
- Conservar los registros manuales existentes.
- Incorporar los registros automáticos válidos.
- Guardar los nuevos registros por lotes.
- Mantener la coherencia entre memoria y almacenamiento.
- Informar del resultado de la ingesta.

Módulo responsable:

`ecoclima/almacenamiento.py`

Función principal:

`agregar_registros()`

La coordinación de las tres fases se realiza actualmente desde
`consultar_openmeteo()` en `ecoclima/consola/main.py`.

## Control de duplicados

Cada registro se identifica mediante una clave compuesta por:

```python
(fecha, zona, fuente)
```

Dos registros se consideran duplicados cuando coinciden
simultáneamente la fecha, el municipio normalizado y la fuente.

| Fecha | Zona | Fuente | Resultado |
|---|---|---|---|
| 2024-06-05 | Madrid | manual | Admitido |
| 2024-06-05 | Madrid | open-meteo | Admitido |
| 2024-06-05 | Madrid | manual | Duplicado |
| 2024-06-05 | Madrid | open-meteo | Duplicado |
| 2024-06-06 | Madrid | manual | Admitido |
| 2024-06-05 | Móstoles | manual | Admitido |

Este sistema permite:

- Conservar mediciones manuales y automáticas de una misma fecha.
- Evitar duplicados de una misma fuente.
- Repetir una consulta a la API sin incorporar registros repetidos.
- Evitar que una ingesta automática sobrescriba registros manuales.
- Mantener la trazabilidad de las mediciones.

Si una nueva medición automática tiene una clave ya existente,
se omite sin sobrescribir el registro almacenado.

Este comportamiento proporciona idempotencia al proceso de carga:
repetir una misma ingesta no aumenta el número de registros existentes.

## Persistencia de datos

El histórico meteorológico se almacena en:

```text
data/datos_meteorologicos.json
```

Los registros manuales y automáticos comparten el mismo archivo JSON.

El módulo de almacenamiento proporciona funciones para:

- Cargar y guardar el histórico.
- Normalizar registros.
- Detectar duplicados.
- Incorporar registros individuales y por lotes.
- Modificar y eliminar registros.
- Filtrar por municipio.
- Identificar duplicados exactos y conflictos.

El guardado utiliza un archivo temporal y una sustitución atómica
del archivo de destino para reducir el riesgo de escrituras parciales.

También se comprueba que el histórico no haya cambiado desde su
carga antes de realizar las operaciones de actualización.

Si una operación de guardado falla, no se incorporan los cambios
a la lista de registros en memoria.

### Histórico inicial del Proyecto II

Se ha acordado comenzar el nuevo histórico sin los registros
de pruebas utilizados durante el Proyecto I.

El archivo inicial puede contener una lista vacía:

```json
[]
```

Antes de eliminar registros anteriores, debe comprobarse que
únicamente contienen datos de pruebas y realizar una copia de
seguridad.

Esta limpieza inicial no debe repetirse durante el arranque normal
de la aplicación.

Los nuevos registros manuales y automáticos deben conservarse
entre sesiones.

## Visualización del histórico

La interfaz principal de consola utiliza una presentación común
basada en el formato tabular original de Open-Meteo.

Los registros manuales y automáticos se muestran con las mismas
columnas y unidades.

Ejemplo ilustrativo:

```text
=== HISTÓRICO METEOROLÓGICO ===

Nº   Fecha       Zona        Temp (°C)   Humedad (%)   Viento   Lluvia   Fuente
--------------------------------------------------------------------------------
1    2024-06-05  Madrid      23.0        60.0          21.0     0.0      manual
2    2024-06-05  Madrid      22.5        65.0          20.5     0.0      open-meteo
3    2024-06-06  Móstoles    24.0        70.0          25.0     2.5      open-meteo
```

Se incorporan las columnas de número, municipio y fuente para
facilitar la identificación y gestión de los registros.

Las alertas meteorológicas se muestran después de la tabla para
no interrumpir la visualización de las mediciones.

## Alertas meteorológicas

ProMeteo conserva el sistema de alertas desarrollado en el Proyecto I.

Los umbrales actuales se definen en `config.json`.

| Alerta | Umbral |
|---|---|
| Calor | Superior a 35 °C. |
| Calor extremo para trabajadores | Superior a 38 °C. |
| Viento | Superior a 70 km/h. |
| Lluvia | Superior a 30 mm. |

Las alertas se muestran al guardar mediciones manuales y consultar
el histórico.

Ejemplo:

```text
[ALERTA] Lluvia (Registro 1)
```

Estos avisos son indicadores informativos del proyecto.

No sustituyen las alertas meteorológicas oficiales ni los protocolos
de prevención de riesgos laborales.

Debe tenerse en cuenta que la temperatura utilizada en el modelo
actual corresponde a una media diaria, no a una temperatura máxima.

## Gestión de errores

La aplicación contempla diferentes situaciones de error:

- Fechas y valores meteorológicos incorrectos.
- Municipios fuera del catálogo.
- Registros duplicados.
- Errores de conexión con Open-Meteo.
- Superación del tiempo de espera de una petición.
- Respuestas JSON incorrectas.
- Respuestas meteorológicas incompletas.
- Unidades incompatibles.
- Errores de lectura o escritura del histórico.
- Archivos de configuración ausentes o inválidos.

Si una consulta externa falla, la aplicación puede continuar
trabajando con los registros locales.

La gestión diferenciada de códigos HTTP, los reintentos controlados
y el registro detallado de peticiones forman parte de las mejoras
pendientes del Proyecto II.

## Estructura del proyecto

La lógica común se encuentra en el paquete `ecoclima/`.

ProMeteo es el nombre de la aplicación. Se conserva `ecoclima`
como identificador técnico interno para mantener la compatibilidad
con las importaciones, rutas y pruebas existentes.

Los archivos Python de la raíz permiten iniciar las distintas
interfaces disponibles.

Todos los comandos de esta documentación deben ejecutarse desde
la raíz del repositorio.

| Archivo o carpeta | Función |
|---|---|
| `ecoclima/consola/` | Interfaz principal de consola y variante con estadísticas. |
| `ecoclima/consola/main.py` | Menú principal e integración del proceso ETL. |
| `ecoclima/escritorio/` | Interfaces gráficas desarrolladas con Tkinter. |
| `ecoclima/web/` | Aplicación web desarrollada con Flask. |
| `ecoclima/rutas.py` | Define las rutas comunes del proyecto. |
| `ecoclima/validaciones.py` | Validación y normalización de datos meteorológicos. |
| `ecoclima/configuracion.py` | Carga y validación de la configuración. |
| `ecoclima/almacenamiento.py` | Persistencia JSON y control de duplicados. |
| `ecoclima/openmeteo.py` | Extracción y transformación de datos externos. |
| `ecoclima/alertas.py` | Evaluación de alertas meteorológicas. |
| `ecoclima/estadisticas.py` | Cálculos estadísticos. |
| `ecoclima/web/templates/` | Plantillas HTML de la aplicación web. |
| `ecoclima/web/static/` | Archivos de estilos de la aplicación web. |
| `main.py` | Archivo de inicio de la interfaz de escritorio. |
| `interfaz.py` | Archivo de inicio de la interfaz gráfica. |
| `menu_con_estadisticas.py` | Consola con funcionalidades estadísticas. |
| `interfaz_con_estadisticas.py` | Interfaz gráfica con estadísticas. |
| `app.py` | Archivo de inicio de la aplicación web. |
| `config.json` | URLs, municipios, coordenadas, umbrales y timeout. |
| `data/datos_meteorologicos.json` | Histórico meteorológico local. |
| `data/zonas_madrid.json` | Listado de los 37 municipios. |
| `docs/` | Documentación técnica y archivos de referencia. |
| `tests/` | Pruebas automatizadas. |
| `requirements.txt` | Dependencias del proyecto. |
| `pyproject.toml` | Configuración del proyecto y las pruebas. |
| `.env.example` | Plantilla de variables de entorno sin secretos. |
| `.gitignore` | Archivos locales excluidos del control de versiones. |
| `.github/workflows/ci.yml` | Configuración de integración continua. |

Documentación adicional:

[Manual de ProMeteo](docs/EcoClima-documentacion.txt)

## Requisitos

- Python 3.12 recomendado.
- Git.
- pip y venv.
- Dependencias declaradas en `requirements.txt`.
- Permisos de lectura sobre `config.json`.
- Permisos de escritura sobre la carpeta `data/`.
- Conexión a Internet para instalar dependencias y consultar Open-Meteo.

La aplicación puede ejecutarse en Windows y Linux, incluido WSL.

Las funcionalidades locales no requieren conexión a Internet una
vez instaladas las dependencias.

## Configuración y credenciales

La configuración principal se encuentra en `config.json`.

Este archivo permite definir:

- Proveedor meteorológico.
- URL de previsiones.
- URL de datos históricos.
- URL de geocodificación.
- Tiempo de espera de las peticiones HTTP.
- Municipios y coordenadas.
- Umbrales de alerta.
- Variables de entorno autorizadas para credenciales.

Al iniciar, ProMeteo valida:

- La estructura de la configuración.
- Las URLs HTTPS.
- La existencia de municipios.
- La ausencia de nombres de zona duplicados según la validación
  de configuración.
- Los rangos de latitud y longitud.
- Los umbrales meteorológicos.
- El tiempo de espera de las peticiones.

La validación de coordenadas comprueba sus rangos numéricos,
pero no garantiza su correspondencia geográfica con cada municipio.

Open-Meteo no requiere una clave para el acceso gratuito utilizado
en este proyecto.

Para otros proveedores que requieran credenciales, se utilizará
un archivo `.env` creado a partir de `.env.example`.

### Windows — PowerShell

```powershell
Copy-Item .env.example .env
```

### Linux / WSL

```bash
cp .env.example .env
```

El archivo `.env` no debe subirse a GitHub.

Las credenciales declaradas pueden obtenerse mediante la función
`obtener_credencial()` del módulo `ecoclima/configuracion.py`.

No deben incluirse claves de API, contraseñas ni otros secretos
directamente en el código fuente o en los archivos versionados.

Después de modificar `config.json`, debe reiniciarse la aplicación.

## Instalación en Windows

### 1. Instalar Git y Python

Si no están instalados, abre PowerShell y ejecuta:

```powershell
winget install --id Git.Git --exact --source winget
winget install --id Python.Python.3.12 --exact --source winget
```

Cierra y vuelve a abrir PowerShell.

Comprueba las versiones:

```powershell
git --version
py -3.12 --version
```

### 2. Clonar el repositorio

```powershell
git clone https://github.com/SebastianGironArcila/proyecto-ii-ingesta-climatica.git
cd proyecto-ii-ingesta-climatica
```

### 3. Crear el entorno virtual

```powershell
py -3.12 -m venv .venv
```

### 4. Instalar las dependencias

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 5. Ejecutar la aplicación de consola

```powershell
.\.venv\Scripts\python.exe -c "from ecoclima.consola.main import main; main()"
```

La instalación se considera correcta cuando aparece el menú
principal de siete opciones.

Introduce `7` para salir.

## Instalación en Linux / WSL

### 1. Comprobar las herramientas

```bash
git --version
python3 --version
```

Se recomienda utilizar Python 3.12.

En Ubuntu, si faltan Git o las herramientas de entornos virtuales,
pueden instalarse mediante:

```bash
sudo apt update
sudo apt install git python3 python3-venv python3-pip
```

### 2. Clonar el repositorio

```bash
git clone https://github.com/SebastianGironArcila/proyecto-ii-ingesta-climatica.git
cd proyecto-ii-ingesta-climatica
```

### 3. Crear y activar el entorno virtual

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Instalar las dependencias

```bash
python -m pip install -r requirements.txt
```

### 5. Ejecutar la aplicación

```bash
python -c "from ecoclima.consola.main import main; main()"
```

## Ejecutar la aplicación en otra sesión

No es necesario volver a instalar las dependencias cada vez que
se abre la aplicación.

### Windows

Desde la raíz del proyecto:

```powershell
.\.venv\Scripts\python.exe -c "from ecoclima.consola.main import main; main()"
```

### Linux / WSL

Desde la raíz del proyecto:

```bash
source .venv/bin/activate
python -c "from ecoclima.consola.main import main; main()"
```

## Ejemplo de uso

### 1. Registrar una medición manual

Selecciona la opción `1` del menú.

Introduce los siguientes valores de ejemplo:

| Campo | Valor |
|---|---|
| Fecha | 2024-06-05 |
| Zona | Madrid |
| Temperatura media diaria | 23 °C |
| Humedad relativa media diaria | 60 % |
| Velocidad máxima diaria del viento | 21 km/h |
| Precipitación acumulada diaria | 0 mm |

La aplicación asignará automáticamente la fuente `manual`.

Cuando aparezca el mensaje de registro guardado correctamente,
responde `n` para volver al menú.

### 2. Obtener datos de Open-Meteo

Selecciona la opción `4`.

Introduce:

| Campo | Valor |
|---|---|
| Municipio | Madrid |
| Fecha inicial | 2024-06-05 |
| Fecha final | 2024-06-05 |

La aplicación consultará la API, transformará la respuesta y guardará
los registros válidos que no estén duplicados.

Si la API devuelve una medición válida y todavía no está almacenada,
el resultado esperado será:

```text
--- RESULTADO DE LA INGESTA ---
Registros válidos: 1
Registros nuevos guardados: 1
Registros omitidos por clave duplicada: 0
```

### 3. Consultar el histórico unificado

Selecciona la opción `3`.

Deben aparecer los registros manuales y automáticos con la misma
estructura visual y su correspondiente fuente.

### 4. Comprobar el control de duplicados

Repite la misma consulta mediante la opción `4`.

Si el registro automático anterior se guardó correctamente y la API
vuelve a proporcionar una medición válida, el resultado esperado será:

```text
--- RESULTADO DE LA INGESTA ---
Registros válidos: 1
Registros nuevos guardados: 0
Registros omitidos por clave duplicada: 1
```

El registro manual debe permanecer intacto.

### 5. Comprobar la persistencia

Selecciona la opción `7` para salir.

Vuelve a iniciar la aplicación y selecciona la opción `3`.

Los registros guardados deben continuar disponibles.

## Pruebas automatizadas

El proyecto utiliza `pytest` para comprobar el funcionamiento
de los diferentes módulos.

Las pruebas utilizan archivos temporales y respuestas simuladas
cuando corresponde, evitando modificar el histórico real o depender
innecesariamente de una conexión a Internet.

### Ejecutar todas las pruebas

#### Windows

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

#### Linux / WSL

```bash
python -m pytest -v
```

### Ejecutar pruebas específicas

```bash
python -m pytest tests/test_validaciones.py -v
python -m pytest tests/test_almacenamiento.py -v
python -m pytest tests/test_openmeteo.py -v
python -m pytest tests/test_main.py -v
python -m pytest tests/test_alertas.py -v
```

### Resultado de las pruebas

En la última revisión local del desarrollo de las tareas PB-04,
PB-07 y PB-08 se han superado todas las pruebas de regresión.

| Módulo | Pruebas |
|---|---:|
| test_alertas.py | 32 |
| test_almacenamiento.py | 38 |
| test_main.py | 14 |
| test_openmeteo.py | 55 |
| test_validaciones.py | 104 |
| **Total** | **243** |

### Cobertura funcional

Las pruebas comprueban:

- Validación de fechas y valores meteorológicos.
- Normalización de municipios.
- Validación de fuentes.
- Detección de duplicados mediante clave compuesta.
- Coexistencia de registros manuales y automáticos.
- Persistencia en archivos JSON.
- Incorporación de registros por lotes.
- Conservación del histórico ante errores de guardado.
- Transformación de respuestas de Open-Meteo.
- Validación de unidades.
- Tratamiento de valores nulos.
- Respuestas incompletas o incorrectas.
- Errores de conexión.
- Funcionamiento del menú principal.
- Evaluación y visualización de alertas.

La superación de las pruebas automatizadas no sustituye la
comprobación funcional del ETL con respuestas reales del proveedor.

## Otras formas de utilizar ProMeteo

ProMeteo conserva las interfaces desarrolladas durante el Proyecto I.

| Modalidad | Archivo o módulo de inicio |
|---|---|
| Consola principal | `ecoclima/consola/main.py` |
| Escritorio | `main.py` o `interfaz.py` |
| Consola con estadísticas | `menu_con_estadisticas.py` |
| Escritorio con estadísticas | `interfaz_con_estadisticas.py` |
| Aplicación web | `app.py` |

Las diferentes interfaces comparten el archivo de almacenamiento
local cuando se ejecutan desde la misma copia del proyecto.

La integración completa del nuevo ETL y del formato visual unificado
se ha realizado actualmente en la consola principal.

La adaptación y comprobación de las demás interfaces queda pendiente.

### Interfaz gráfica de escritorio

La interfaz gráfica utiliza Tkinter.

#### Windows

```powershell
.\.venv\Scripts\python.exe interfaz.py
```

#### Linux / WSL

```bash
python interfaz.py
```

En Linux puede ser necesario instalar Tkinter:

```bash
sudo apt install python3-tk
```

En WSL también es necesario disponer de soporte para aplicaciones
gráficas.

Para comprobar Tkinter:

```bash
python -m tkinter
```

La interfaz permite registrar mediciones, consultar el histórico,
filtrar por zona, modificar registros, eliminar registros y realizar
consultas externas.

### Consultar estadísticas

El módulo `ecoclima/estadisticas.py` permite calcular:

- Media.
- Mediana.
- Moda.
- Mínimo.
- Máximo.

Los cálculos se realizan sobre las mediciones del histórico local
correspondientes al intervalo de fechas seleccionado.

#### Consola con estadísticas

Windows:

```powershell
.\.venv\Scripts\python.exe menu_con_estadisticas.py
```

Linux / WSL:

```bash
python menu_con_estadisticas.py
```

En esta variante, la opción `7` permite calcular estadísticas
y la opción `8` permite salir.

#### Escritorio con estadísticas

Windows:

```powershell
.\.venv\Scripts\python.exe interfaz_con_estadisticas.py
```

Linux / WSL:

```bash
python interfaz_con_estadisticas.py
```

La adaptación de los cálculos estadísticos para distinguir fuentes
y evitar interpretaciones incorrectas de mediciones correspondientes
a una misma fecha y municipio queda pendiente de revisión.

### Aplicación web con Flask

La aplicación web permite acceder a ProMeteo desde un navegador.

#### Windows

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt Flask
.\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1 --port 5000
```

#### Linux / WSL

```bash
python -m pip install -r requirements.txt Flask
python -m flask --app app run --host 127.0.0.1 --port 5000
```

Abre la siguiente dirección en el navegador:

http://127.0.0.1:5000/

Para detener el servidor, pulsa `Ctrl+C`.

Si el puerto está ocupado, utiliza `--port 5001` y accede a:

http://127.0.0.1:5001/

Flask utiliza las plantillas almacenadas en:

```text
ecoclima/web/templates/
```

Los estilos se encuentran en:

```text
ecoclima/web/static/
```

## Calidad del código

El desarrollo sigue los siguientes criterios:

- Separación de responsabilidades.
- Organización modular.
- Reutilización de funciones existentes.
- Validación centralizada.
- Nombres descriptivos de variables y funciones.
- Documentación mediante docstrings.
- Comentarios explicativos en las modificaciones relevantes.
- Aplicación de las recomendaciones de PEP 8.
- Gestión controlada de excepciones.
- Registro de actividad mediante logging.
- Pruebas automatizadas con pytest.
- Protección de credenciales mediante variables de entorno.

Las modificaciones correspondientes a las tareas del Proyecto II
se identifican mediante comentarios como:

```python
# NUEVO (PB-07): transformación de datos externos.

# MODIFICADO (PB-08): control de duplicados por fuente.
```

## Ética, fiabilidad y trazabilidad

El tratamiento de datos meteorológicos debe garantizar que la
información almacenada pueda interpretarse correctamente.

ProMeteo aplica los siguientes principios:

### Trazabilidad

Cada registro identifica su procedencia mediante el campo `fuente`.

Esto permite distinguir las mediciones introducidas manualmente
de las obtenidas mediante Open-Meteo.

### Integridad

Los registros se validan antes de incorporarse al histórico.

La carga automática no sobrescribe las mediciones manuales.

### Transparencia

Los datos incompletos o inválidos se descartan de forma explícita.

No se inventan mediciones ni se sustituyen valores desconocidos
por valores aparentemente válidos.

### Fiabilidad

Se utilizan pruebas automatizadas, validaciones de rangos y
controles de duplicados para reducir errores de procesamiento.

Los datos proporcionados por Open-Meteo pueden proceder de modelos
meteorológicos o conjuntos de reanálisis y no necesariamente de una
medición directa de una estación municipal.

Por tanto, las diferencias entre ambas fuentes deben interpretarse
teniendo en cuenta su origen y metodología.

### Seguridad

Las credenciales se gestionan mediante variables de entorno y
no deben almacenarse en el repositorio.

### Limitaciones

ProMeteo es un proyecto formativo.

Sus resultados no sustituyen los servicios meteorológicos oficiales
ni deben utilizarse como única fuente para tomar decisiones
relacionadas con la seguridad de las personas.

## Gestión del proyecto

El desarrollo se organiza mediante la metodología Scrum,
utilizando GitHub para el control de versiones, la gestión
del Product Backlog y la revisión de cambios.

### Equipo de desarrollo

- Doramas
- Sebastian
- Alejandra
- Mª Pilar
- Nayibeth

### Herramientas utilizadas

| Herramienta | Finalidad |
|---|---|
| Python | Lenguaje de programación. |
| Git | Control de versiones. |
| GitHub | Repositorio y colaboración. |
| GitHub Issues | Gestión de tareas. |
| GitHub Projects | Seguimiento del Product Backlog. |
| pytest | Pruebas automatizadas. |
| requests | Peticiones HTTP. |
| JSON | Persistencia de datos. |
| Tkinter | Interfaz gráfica de escritorio. |
| Flask | Aplicación web. |
| Open-Meteo | Proveedor de datos meteorológicos. |

### Flujo de trabajo

1. Seleccionar una tarea del Product Backlog.
2. Trabajar en una rama de desarrollo.
3. Implementar los cambios.
4. Ejecutar las pruebas correspondientes.
5. Actualizar la documentación.
6. Realizar commits descriptivos.
7. Subir los cambios a GitHub.
8. Crear un Pull Request.
9. Solicitar la revisión de otro integrante.
10. Integrar los cambios aprobados.

## Estado actual del desarrollo

| Tarea | Descripción | Estado |
|---|---|---|
| PB-04 | Modelo interno de datos y clave de duplicados. | Implementado y probado. |
| PB-07 | Transformación y normalización de datos externos. | Implementado y probado. |
| PB-08 | Persistencia e integración de registros. | Implementado en consola y probado a nivel de módulos. |
| PB-09 | Ingesta automática al arrancar. | Pendiente. |

La finalización de las tareas está sujeta al cumplimiento de sus
criterios de aceptación, la revisión del código y la aprobación
del Pull Request.

## Próximas mejoras

- Carga automática de datos al arrancar la aplicación.
- Reutilización de las coordenadas configuradas.
- Verificación geográfica de las coordenadas de los municipios.
- Eliminación de consultas de geocodificación redundantes.
- Centralización de la coordinación del ETL.
- Gestión diferenciada de errores HTTP.
- Implementación de reintentos controlados.
- Control de límites de peticiones.
- Registro estructurado de las consultas HTTP.
- Comparación de mediciones manuales y automáticas.
- Protección de la procedencia de los registros automáticos
  frente a modificaciones manuales.
- Adaptación de las interfaces de escritorio y web.
- Revisión de estadísticas por fuente.
- Pruebas automatizadas de integración completa del ETL.
- Verificación funcional con datos reales de Open-Meteo.
- Actualización del nombre visible de la aplicación en las
  interfaces de consola, escritorio y web.

## Repositorio

Proyecto II — Ingesta climática:

https://github.com/SebastianGironArcila/proyecto-ii-ingesta-climatica

---

**ProMeteo**

Proyecto formativo de desarrollo en Python e integración de datos
meteorológicos mediante procesos ETL.