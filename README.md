# Anonimización de datos personales con Python

Proyecto de la asignatura Cultura Digital y Sociedad (Universidad Nacional de Chimborazo), Unidad 3: Datos, Privacidad y Seguridad en la Era Digital.

El script `anonimizacion.py` genera un conjunto de datos **ficticio** de 300 clientes y le aplica cuatro técnicas de protección de la privacidad que se alinean con el GDPR, la CCPA y la Ley Orgánica de Protección de Datos Personales del Ecuador.

## Técnicas aplicadas

| Paso | Técnica | Qué hace | Principio que cumple |
|------|---------|----------|----------------------|
| 1 | Supresión | Elimina el nombre y el correo | Minimización de datos (art. 5 GDPR) |
| 2 | Seudonimización | Reemplaza la cédula por un hash SHA-256 con sal secreta | Seudonimización (art. 4.5 y 32 GDPR) |
| 3 | Generalización y k-anonimato | Agrupa la edad en rangos de 10 años, la ciudad en región y suprime los grupos con menos de 5 personas | Sweeney (2002) |
| 4 | Privacidad diferencial | Añade ruido de Laplace a los conteos y al gasto medio por región | Dwork (2006) |

## Requisitos

- Python 3.10 o superior
- pandas y numpy

```bash
pip install -r requirements.txt
```

## Ejecución

```bash
python anonimizacion.py
```

El programa muestra en la terminal el resultado de cada paso y guarda dos archivos en la carpeta `datos/`:

- `clientes_original.csv`: datos ficticios antes de anonimizar.
- `clientes_anonimizados.csv`: datos listos para compartir, sin identificadores directos y con k-anonimato de al menos 5.

## Resultados obtenidos

- Con la edad y la ciudad exactas, el conjunto tiene k = 1, es decir, hay personas únicas que podrían ser reidentificadas.
- Después de generalizar y suprimir los grupos pequeños, el conjunto alcanza k = 5 y conserva 261 de los 300 registros.
- Con privacidad diferencial (epsilon = 1) los conteos por región cambian en una o dos personas, mientras que el gasto medio de la Amazonía, que tiene pocos clientes, recibe más ruido. Esto muestra el equilibrio entre privacidad y utilidad: cuanto más pequeño es un grupo, más difícil es publicar sus datos sin exponer a alguien.

## Parámetros

En la parte superior del script se pueden cambiar:

- `K_MINIMO`: tamaño mínimo de cada grupo (por defecto 5).
- `EPSILON`: presupuesto de privacidad (por defecto 1.0). Un valor menor protege más, pero añade más ruido.

## Aviso

Todos los datos son generados al azar. Ningún nombre, cédula o correo pertenece a una persona real.

## Autor

Paúl Andrés Guerra Vicuña
