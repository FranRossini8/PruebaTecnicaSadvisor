# Runbook: Problemas de conexión a la VPN corporativa

## Alcance
Usuarios que trabajan de forma remota y no logran conectarse a la VPN o, estando conectados, no acceden a los recursos internos.

## Error 809 (no se puede establecer la conexión)
Suele aparecer en redes de hoteles, aeropuertos o bares que bloquean los puertos UDP 500 y 4500.
1. Probar desde otra red, por ejemplo compartiendo internet desde el celular.
2. Si en la otra red conecta, el problema es de la red de origen: no requiere intervención de soporte.
3. Si tampoco conecta, reiniciar el cliente VPN y el equipo, y volver a intentar.

## Error de certificado
1. Descargar nuevamente el perfil de VPN desde el portal de autoservicio.
2. Eliminar el perfil anterior del cliente e importar el nuevo.
3. Verificar que la fecha y hora del equipo sean correctas, porque un reloj desfasado invalida el certificado.

## Conecta pero no abre los sistemas internos
1. Desconectar y volver a conectar la VPN.
2. Limpiar la caché de DNS (en Windows, ejecutar `ipconfig /flushdns` en una consola).
3. Probar acceder al sistema por su dirección interna completa.

## Cuándo escalar
- Si después de seguir estos pasos el problema persiste más de 30 minutos, escalar a Redes nivel 2.
- Si varios usuarios reportan el mismo error al mismo tiempo, abrir un incidente de Redes de inmediato.
