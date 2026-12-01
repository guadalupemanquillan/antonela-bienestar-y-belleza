# Risks

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Un mensaje sale mal a una clienta | Alto | V1: todo mensaje pasa por la cola de aprobación de Antonela |
| Se confirma, mueve o cancela un turno sin Antonela | Alto | Regla dura en código: solo Antonela cambia el estado del turno |
| Se toca plata (señas) | Alto | El sistema no cobra ni devuelve; solo pasa el alias o link que ella cargó |
| Se borran datos | Alto | No existe función de borrar clientas ni turnos |
| Datos de clientas en GitHub | Alto | `data/` y `.env` fuera de git; base en Supabase |
| Datos de salud en la ficha | Medio | Solo campos permitidos hasta que Antonela defina la ficha |
| Meta bloquea el número | Medio | Número nuevo verificado; nunca el personal |
| Se inventan precios o pautas | Medio | Las respuestas salen solo de la base y de sus skills |
| Antonela se agobia | Medio | Un paso por vez, todo desde el celular |
| Costo de IA | Bajo | Tope de gasto por mes y modo de prueba sin IA |
