# Integración con Open-Meteo (PB-03)

Cliente implementado en `ecoclima/openmeteo.py` y probado con `pytest` en `tests/test_openmeteo.py`.

## Endpoints
- **Geocoding:** `https://geocoding-api.open-meteo.com/v1/search?name={ciudad}`
- **Histórico diario:** `https://archive-api.open-meteo.com/v1/archive`

## Configuración
- **Cabecera `User-Agent`:** `ProMeteo/0.1 (ingesta-climatica)` (`CABECERAS`).
- **Timeout:** `10` segundos (`TIEMPO_ESPERA`).
- **Zona horaria:** `Europe/Madrid`.

## Mapeo de campos (`daily`)
| Campo en Open-Meteo | Columna en consola |
| --- | --- |
| `time` | `Fecha` |
| `temperature_2m_mean` | `Temp (°C)` |
| `relative_humidity_2m_mean` | `Humedad (%)` |
| `wind_speed_10m_max` | `Viento` |
| `precipitation_sum` | `Lluvia` |

## Errores y resiliencia
- **HTTP `429`:** informa del límite de peticiones y devuelve `None`.
- **HTTP `503`:** informa de indisponibilidad temporal y devuelve `None`.
- **`requests.Timeout`:** informa de agotamiento del tiempo de espera y devuelve `None`.
- **Otros fallos / JSON inválido:** registra el error y devuelve `None` sin interrumpir el flujo.

## Fixture de pruebas
- `tests/fixtures/open_meteo_ejemplo.json` (usada en `test_mostrar_datos_openmeteo_con_fixture`).
