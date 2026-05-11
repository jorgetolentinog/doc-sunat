Created: 2026-05-10
---

# internal/modelv2: crear modelos de factura one-to-one con XML SUNAT

## Contexto

`internal/model/invoice.go` representa una version anterior del modelado y ya no debe tomarse como contrato vigente. Sirve solo como referencia historica de implementacion.

La fuente de verdad para los nuevos modelos de factura debe ser la documentacion estructurada en `docs/sunat/reference/sunat-guide-csv/invoice.csv` y `docs/sunat/reference/sunat-xsd-mandatory-csv/invoice.csv`. El primer archivo define la estructura completa de elementos y atributos; el segundo indica los campos mandatorios minimos segun XSD.

El objetivo del nuevo paquete `internal/modelv2` no es reinterpretar el dominio ni simplificar nombres, sino reflejar el comprobante observable esperado por SUNAT con una correspondencia estructural cercana al XML, pero sin meter infraestructura ni metadata de serializacion dentro del modelo de dominio.

## Objetivo

Crear los nuevos modelos de factura en `internal/modelv2`, alineados con la estructura observable del comprobante SUNAT, respetando la jerarquia de los bloques funcionales definidos en los CSV de referencia y excluyendo nodos o atributos puramente tecnicos de XML/UBL.

## Cambio esperado

- Crear el paquete `internal/modelv2` para los modelos de factura.
- Modelar `Invoice` como struct raiz y agregar los tipos anidados necesarios para reflejar la jerarquia observable del comprobante.
- Mantener dentro del modelo solo los campos que afectan el contenido funcional u observable del comprobante.
- Dejar fuera del modelo los nodos de infraestructura XML/UBL y la metadata fija de serializacion.
- Usar nombres derivados directamente de los nodos funcionales XML/UBL/SUNAT, sin aliases ni reinterpretaciones de dominio innecesarias.
- Tratar `docs/sunat/reference/sunat-guide-csv/invoice.csv` como fuente de verdad para la estructura completa y `docs/sunat/reference/sunat-xsd-mandatory-csv/invoice.csv` como complemento para obligatoriedad minima.
- Agregar comentarios breves solo cuando el nombre del nodo o atributo no sea suficientemente claro por si mismo.
- Mantener fuera de este paquete cualquier logica de validacion, defaults, build XML, serializacion custom o adaptadores desde/hacia `internal/model`.

## Regla de modelado reusable

Usar esta regla como plantilla para los siguientes documentos en `modelv2`:

1. Si un nodo o atributo cambia el contenido funcional, el payload observable o la semantica tributaria del comprobante, debe vivir dentro del modelo.
2. Si un nodo o atributo existe solo para infraestructura XML/UBL, firma, namespaces, extensiones o metadata fija de serializacion, debe vivir fuera del modelo.
3. Si un atributo transporta informacion funcional aunque viaje como atributo XML, debe permanecer en el modelo.
4. Si un atributo solo declara catalogos, agencias, URIs, nombres de lista o convenciones tecnicas de serializacion sin cambiar la semantica del comprobante, debe quedar fuera del modelo.

Ejemplos fuera del modelo:

- `ext:UBLExtensions`
- `ds:Signature`
- `cbc:UBLVersionID`
- `cbc:CustomizationID`
- `cbc:ProfileID`
- `cbc:InvoiceTypeCode`
- atributos como `@listName`, `@listAgencyName`, `@listURI`, `@schemeName`, `@schemeAgencyName`, `@schemeURI` cuando solo describen convenciones de serializacion

Ejemplos dentro del modelo:

- `cbc:DocumentCurrencyCode` como dato funcional de moneda
- `@currencyID` cuando cambia el significado del monto
- `@unitCode` cuando cambia el significado de la cantidad
- `@schemeID` cuando identifica funcionalmente el tipo de documento u otro codigo observable

## Criterios de aceptación

- [ ] Existe `internal/modelv2` con modelos de factura y tipos anidados suficientes para representar la estructura del XML.
- [ ] La estructura de structs mantiene correspondencia con la jerarquia observable del comprobante, sin incluir infraestructura XML/UBL ni metadata fija de serializacion.
- [ ] No se introducen nombres reinterpretados, aliases de dominio ni aplanamientos que rompan la jerarquia observable del XML.
- [ ] Los nodos repetibles del comprobante se representan como slices y solo permanecen como campos los atributos que afectan semantica funcional.
- [ ] Los comentarios agregados solo aclaran nombres opacos; no redefinen ni abstraen el contrato XML.
- [ ] `internal/model/invoice.go` no se usa como fuente de verdad cuando entre en conflicto con los CSV de referencia.

## Fuera de alcance

- Modelos de boleta, notas de credito, notas de debito, resumen diario o comunicacion de baja.
- Migrar consumidores actuales a `internal/modelv2`.
- Implementar validaciones, defaults, builders XML o logica de serializacion.
- Normalizar, traducir o renombrar conceptos del XML para hacerlos mas amigables.
