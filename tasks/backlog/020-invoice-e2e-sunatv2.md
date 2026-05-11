Created: 2026-05-10
---

# internal/invoice + internal/sunatv2: definir pipeline E2E de factura

## Contexto

Se quiere retomar el flujo E2E de factura priorizando una API parecida a la version anterior, pero evitando acoplar `sunatv2` a un documento especifico.

`internal/invoice` sera el paquete del documento factura y contendra sus structs en `invoice.go`. Los tests E2E de factura viviran en `internal/invoice/invoice_test.go` con paquete `invoice_test`. Por ahora no se quieren tests unitarios en ese paquete.

Para mantener `sunatv2` reutilizable con otros documentos futuros como boleta o notas, la construccion del XML del documento no debe vivir dentro de `sunatv2.Issuer`. El paquete `invoice` debe construir su `UnsignedXML` y luego `sunatv2.Issuer` debe encargarse de firmar, zippear y enviar.

## Objetivo

Definir e implementar una primera version del pipeline E2E de factura donde `internal/invoice` construye el XML unsigned del documento y `internal/sunatv2` expone un `Issuer` reusable para `SignXML`, `ZipXML` y `SendBill`.

## Diseño E2E esperado

El test E2E de factura debe poder escribirse con esta forma:

```go
issuer := newTestSunatV2(t)

doc := invoice.Invoice{
	// payload
}

unsigned, err := invoice.XML(doc)
if err != nil {
	t.Fatalf("build invoice xml: %v", err)
}

signed, err := issuer.SignXML(unsigned)
if err != nil {
	t.Fatalf("sign invoice xml: %v", err)
}

zip, err := issuer.ZipXML(signed)
if err != nil {
	t.Fatalf("zip invoice xml: %v", err)
}

submission := retryOn401(t, func() (sunatv2.BillSubmission, error) {
	return issuer.SendBill(t.Context(), zip)
})

if submission.CDR.Code != "0" {
	t.Fatalf("expected CDR code 0, got %q: %s", submission.CDR.Code, submission.CDR.Description)
}
```

Este flujo fija estas decisiones:

- `invoice.XML(doc)` construye el XML unsigned del documento.
- `sunatv2.Issuer` no conoce `invoice.Invoice`.
- `sunatv2.Issuer` empieza en el paso posterior al XML unsigned.
- Los tests E2E de factura viven junto al documento, no en `sunatv2`.

## Diseño de paquetes esperado

### `internal/invoice`

- `invoice.go`
- `invoice_test.go`
- `xml.go` o equivalente para `invoice.XML(doc)`

Responsabilidades:

- ser dueño del payload `Invoice`
- construir el XML unsigned de factura
- contener los tests E2E de factura en `package invoice_test`

No debe ser responsable de:

- firma XML
- ZIP
- transporte SOAP
- envio a SUNAT

### `internal/sunatv2`

Archivos esperados inicialmente:

- `issuer.go`
- `steps.go`
- `send.go`
- `soap.go`
- `config.go`
- `errors.go`
- `types.go`

Responsabilidades:

- implementar el pipeline tecnico posterior al XML unsigned
- firmar XML
- zippear XML firmado
- enviar `sendBill`
- parsear la respuesta y devolver `BillSubmission`

Subdependencias separadas o equivalentes:

- `soap`
- `certsign`
- `clock`

La implementacion tecnica de firma, ZIP, SOAP y envio puede basarse en `internal/sunat` como referencia de comportamiento, extrayendo o adaptando lo necesario sin asumir que esa estructura actual sea el contrato final.

La forma de `Issuer` debe ser reusable para otros documentos futuros. Por eso no debe tener metodos como `InvoiceXML(doc invoice.Invoice)`.

## Cambio esperado

- Crear el paquete `internal/invoice` como dueño del documento factura.
- Mantener en `internal/invoice/invoice.go` los structs de factura.
- Mantener en `internal/invoice/invoice_test.go` los tests E2E del documento usando `package invoice_test`.
- Exponer una API de construccion de XML desde `internal/invoice` con esta forma conceptual:
- `unsigned, err := invoice.XML(doc)`
- Crear el paquete `internal/sunatv2` como implementacion concreta del pipeline SUNAT v2.
- Definir en `internal/sunatv2` un `Issuer` reusable que no dependa de `invoice.Invoice`.
- Exponer en `internal/sunatv2.Issuer` estas operaciones:
- `SignXML(unsigned)`
- `ZipXML(signed)`
- `SendBill(ctx, zip)`
- Mantener la estructura tecnica similar a la actual de SUNAT, con dependencias separadas para `soap`, `certsign` y `clock`.
- Permitir que la implementacion de `sunatv2` use `internal/sunat` como referencia para firma, ZIP, SOAP y envio.
- Hacer que el flujo E2E de factura quede asi:
- `unsigned, err := invoice.XML(doc)`
- `signed, err := issuer.SignXML(unsigned)`
- `zip, err := issuer.ZipXML(signed)`
- `submission, err := issuer.SendBill(ctx, zip)`
- Mantener el contrato de `sunatv2.Issuer` enfocado en el pipeline tecnico posterior al XML unsigned para que pueda reutilizarse con otros documentos.
- Considerar como regla de construccion XML que los campos opcionales representados como `nil` no generan nodo XML.
- No tocar los paquetes `internal/model` ni `internal/sunat`.
- Mantener fuera de este ticket el rediseño de dominio amplio, services adicionales, repositories u otras interfaces futuras del paquete `invoice`.

## Criterios de aceptación

- [ ] Existe `internal/invoice` con `invoice.go` como paquete del documento factura.
- [ ] Existe `internal/invoice/invoice_test.go` con tests E2E en `package invoice_test`.
- [ ] `internal/invoice` no contiene tests unitarios en este alcance inicial.
- [ ] `internal/invoice` expone una API para construir el XML unsigned de factura sin depender de `sunatv2.Issuer`.
- [ ] Existe `internal/sunatv2` con un `Issuer` reusable que no recibe `invoice.Invoice` directamente.
- [ ] `internal/sunatv2.Issuer` expone `SignXML`, `ZipXML` y `SendBill`.
- [ ] El flujo E2E de factura puede escribirse con la secuencia `invoice.XML(doc) -> issuer.SignXML(...) -> issuer.ZipXML(...) -> issuer.SendBill(...)`.
- [ ] La separacion permite agregar otros documentos en el futuro sin cambiar la API de `sunatv2.Issuer` para el pipeline posterior al XML unsigned.
- [ ] El builder XML omite nodos opcionales cuando el campo correspondiente sea `nil`.
- [ ] La implementacion no modifica `internal/model` ni `internal/sunat`.

## Fuera de alcance

- Diseñar ahora el dominio completo de `invoice` con services, repositories y otras interfaces futuras.
- Unificar en este ticket todos los documentos SUNAT bajo una sola abstraccion de dominio.
- Agregar tests unitarios en `internal/invoice`.
- Resolver el diseño final de paquetes compartidos si luego aparecen tipos tecnicos comunes a varios documentos.
- Cambiar o migrar codigo existente dentro de `internal/model` o `internal/sunat`.
