# Runbook: Errores 502 y 503 en la API pública

## Alcance
Guardia de operaciones de nivel 1 ante reportes de errores 502 (Bad Gateway) o 503 (Service Unavailable) en la API pública.

## Diagnóstico inicial
1. Revisar la página de estado interna para descartar un incidente ya abierto.
2. Abrir el tablero de monitoreo de la API y verificar la tasa de errores 5xx de los últimos 15 minutos y si se concentra en un nodo.

## Mitigación
- Si los errores se concentran en un solo nodo del gateway, reiniciar el despliegue con `kubectl rollout restart deployment/api-gateway -n prod`. Solo lo puede ejecutar la persona de guardia.
- Esperar 5 minutos y confirmar en el tablero que la tasa de errores volvió a menos del 1 %.

## Declarar incidente
- Si la tasa de errores 5xx supera el 5 % durante más de 10 minutos, o el reinicio no la reduce, declarar un incidente de severidad 2 y avisar a la guardia de Plataforma.
- Publicar un aviso en la página de estado a los 15 minutos de iniciado el problema y actualizarlo cada 30 minutos.

## Comunicación con clientes
Responder a los clientes que reportaron el problema con el enlace a la página de estado. No comprometer tiempos de resolución.
