"""Comparación de campos comerciales; independiente del proveedor del LLM."""
def normalizar(campo, valor):
    if campo == 'lineas':
        return sorted(valor, key=lambda fila: fila['sku'])
    if campo == 'motivos_revision':
        return sorted(valor)
    if campo == 'sustituciones':
        return sorted(valor, key=lambda fila: (fila['sku_solicitado'],fila['sku_entregado']))
    if campo == 'pendientes':
        return sorted((fila['motivo'],tuple(sorted(fila.get('opciones',[])))) for fila in valor)
    return valor


def diferencias(esperado, obtenido):
    fallos=[]
    for campo, valor in esperado.items():
        try:
            igual=normalizar(campo,valor)==normalizar(campo,obtenido[campo])
        except (KeyError, TypeError, ValueError):
            igual=False
        if not igual:
            fallos.append(campo)
    return fallos
