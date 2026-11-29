"""Verificación conservadora de menciones genéricas contra el catálogo."""
import re
from app.reglas import normalizar

OMITIR = set('de del el la los las un una unos unas dos tres cuatro cinco seis siete ocho nueve diez once doce veinte y por favor fardo fardos caja cajas display displays quintal quintales botella botellas lata latas unidad unidades'.split())


def singular(token):
    return token[:-1] if token.endswith('s') and len(token) > 3 else token


def candidatos_genericos(texto, catalogo):
    texto = re.sub(r':\s*[0-9]+\s*$', '', texto)
    tokens = re.findall(r'[a-z]+|\d+(?:[.,]\d+)?', normalizar(texto))
    # Quintal identifica una presentación; no debe eliminarse.
    if any(t in {"quintal", "quintales"} for t in tokens):
        return []
    # Cantidades enteras iniciales pueden quitarse; los números de
    # presentación interiores se conservan y desactivan esta expansión.
    while tokens and tokens[0].isdigit():
        tokens.pop(0)
    utiles = [singular(t) for t in tokens if t not in OMITIR]
    if len(utiles) != 1 or not utiles[0].isalpha():
        return []
    termino = utiles[0]
    candidatos = set()
    for sku, producto in catalogo.productos.items():
        palabras = {singular(t) for t in re.findall(r'[a-z]+', normalizar(producto['nombre']))}
        if termino in palabras:
            candidatos.add(sku)
    for alias in catalogo.sinonimos:
        if termino in {singular(t) for t in re.findall(r'[a-z]+', normalizar(alias['alias']))}:
            candidatos.add(alias['sku'])
    return sorted(candidatos) if len(candidatos) > 1 else []


def verificar_plan(plan, catalogo):
    """No altera el plan original ni elige un SKU por disponibilidad."""
    copia = plan.model_copy(deep=True)
    for operacion in copia.operaciones:
        if operacion.accion == 'habitual':
            continue
        posibles = candidatos_genericos(operacion.texto, catalogo)
        if posibles:
            operacion.candidatos = sorted(set(posibles) | set(operacion.candidatos))
    return copia
