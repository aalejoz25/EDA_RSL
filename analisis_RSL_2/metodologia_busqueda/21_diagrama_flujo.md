# Paso 21. Diagrama del flujo integral de la RSL

Este diagrama representa el proceso operativo vigente y diferencia el análisis del corpus identificado del análisis final de estudios primarios incluidos.

```mermaid
flowchart TD
    A[Protocolo autónomo v1.4<br/>preguntas y elegibilidad] --> B[Estrategia v2.2-candidate<br/>consulta adaptada por plataforma]

    B --> E1[Scopus<br/>592 · CSV · completo]
    B --> E2[IEEE Xplore<br/>85 · CSV · completo]
    B --> E3[Web of Science<br/>414 · XLS · completo]
    B --> E4[ScienceDirect<br/>38 · BibTeX · completo]

    E1 --> F{¿Cuatro exportes<br/>completos y conciliados?}
    E2 --> F
    E3 --> F
    E4 --> F
    F -- No --> E0[Completar la fuente o parte pendiente<br/>sin sustituir el formato original]
    E0 --> F
    F -- Sí --> G[Registrar consulta, conteo,<br/>partes, formato y SHA-256]

    G --> H[Ingesta aislada<br/>ingest_references.py --no-historical]
    H --> I[raw_records.csv<br/>normalized_records.csv]
    I --> J[Deduplicación y fusión<br/>DOI · identificador · título-autor-año]
    J --> K{¿Conteos conciliados y<br/>conflictos adjudicados?}
    K -- No --> L[Revisión manual de auditorías<br/>y candidatos ambiguos]
    L --> K
    K -- Sí --> M[Corpus maestro congelado<br/>unique_records.csv + canonical_id]

    M --> EN[Enriquecimiento de metadatos<br/>Crossref · OpenAlex · SCImago · completo]
    EN -.-> N[Notebook etapa identification<br/>línea base de auditoría · completo]
    N --> O[analysis_runs/run/identification]

    EN --> S[Recuperación legal de texto completo<br/>OA · biblioteca · acceso institucional · autor]
    S --> T[Ledger documental completo<br/>622 verificados · 19 probables · 125 no recuperados]

    T -.-> Z[Zotero opcional<br/>gestión bibliográfica y adjuntos]
    Z -.-> Z1[zotero_inventory.csv<br/>vinculado por canonical_id]

    EN --> P[Paquete RIS de 766 títulos y resúmenes<br/>sin top-N · completo]
    P --> Q[Cribado en Elicit + supervisión humana<br/>tipo · pertinencia · include/exclude/uncertain]
    Q --> SD[screening_decisions.csv<br/>una decisión por canonical_id]
    SD --> V2[Excluidos por título/resumen<br/>razón estandarizada]
    SD --> C[Incluidos o inciertos<br/>candidatos a texto completo]
    T --> C
    Z1 -.-> C

    C --> FT[Elegibilidad a texto completo<br/>búsqueda dirigida si falta el informe]
    FT --> NR[Informe buscado no recuperado<br/>report_not_retrieved]
    FT --> V1[Evidencia secundaria<br/>secondary_studies.csv]
    FT --> V3[Estudios primarios incluidos<br/>primary_studies.csv]

    V3 --> ER[Extracción y riesgo de sesgo<br/>texto completo · Elicit + verificación humana]
    ER --> RP[Informe Elicit y matrices verificadas<br/>processing log · manifiesto · SHA-256]

    V3 --> X[analysis_corpus.py + notebook included_primary<br/>filtrado por canonical_id]
    X --> Y[analysis_runs/run/included_primary<br/>resultados y figuras finales]

    Y --> AC[Síntesis y manuscrito desde evidencia verificada<br/>PRISMA desde ledgers reconciliados]
    RP -.-> AC

    classDef complete fill:#d8f3dc,stroke:#2d6a4f,color:#1b4332;
    classDef active fill:#fff3bf,stroke:#e67700,color:#5f3b00;
    classDef pending fill:#f1f3f5,stroke:#868e96,color:#343a40;
    classDef gate fill:#dbeafe,stroke:#2563eb,color:#1e3a8a;

    class A,B,E1,E2,E3,E4,G,H,I,J,M,EN,N,O,S,T,P complete;
    class Q active;
    class E0,L,Z,Z1,SD,V2,C,FT,NR,V1,V3,ER,RP,X,Y,AC pending;
    class F,K gate;
```

## Estado actual

Los cuatro conjuntos oficiales `v2.2-candidate` están completos y conciliados: 1.129 registros antes de deduplicar. La corrida `ingest_20260914_v22_candidate` produjo 766 referencias únicas; el enriquecimiento, la línea base de identificación y la recuperación documental exhaustiva ya fueron ejecutados. Hay 622 PDF verificados, 19 probables y 125 informes no recuperados. El paquete RIS de 766 títulos y resúmenes está preparado; la etapa activa es el cribado inicial asistido en Elicit con supervisión humana. La elegibilidad a texto completo, extracción, riesgo de sesgo y síntesis siguen pendientes.

## Artefacto que conecta las etapas

`canonical_id`, generado en `unique_records.csv`, debe conservarse en análisis, Zotero, Elicit, recuperación PDF, cribado, elegibilidad, extracción y síntesis. `record_id` permanece reservado para la trazabilidad de las filas originales antes de deduplicar.
