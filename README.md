# 🌱 Agro Datos Gov Co
### Sistema de Integración y Análisis de Datos Agropecuarios — datos.gov.co

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Data: CC0/CC-BY-SA](https://img.shields.io/badge/Data-CC0%20%7C%20CC--BY--SA-orange.svg)](docs/references/licenses.md)
[![UNAL Palmira](https://img.shields.io/badge/UNAL-Sede%20Palmira-red.svg)](https://palmira.unal.edu.co)
[![Concurso](https://img.shields.io/badge/Concurso-Datos%20al%20Ecosistema%202026-purple.svg)](https://www.datos.gov.co/stories/s/Concurso-Datos-al-Ecosistema-2026/ddau-8cy9/)

> **Universidad Nacional de Colombia, Sede Palmira**  
> Integración, análisis y modelado de datos abiertos agropecuarios colombianos para investigación de alto impacto.

---

## 🎯 Objetivo

Orquestar, integrar y analizar los datos agropecuarios del portal de Datos Abiertos de Colombia (`datos.gov.co`) mediante una arquitectura Medallion (Bronze → Silver → Gold), habilitando:

- 📊 Series temporales de producción agrícola (2006–2024)
- 🧪 Correlación entre calidad de suelos y rendimiento por cultivo
- 🗺️ Análisis territorial con enfoque en el Valle del Cauca y Palmira
- 🤖 Modelos predictivos de rendimiento agrícola con IA
- 🏆 Propuesta para el **Concurso Datos al Ecosistema 2026: IA para Colombia**

---

## 📦 Datasets Integrados

| Dataset | ID | Entidad | Registros | Cobertura |
|---|---|---|---|---|
| EVA Histórica 2006–2018 | `2pnw-mmge` | MADR | 206,068 | Nacional |
| EVA 2019–2024 | `uejq-wxrr` | UPRA | 141,073 | Nacional |
| Análisis de Suelos | `ch4u-f3i5` | AGROSAVIA | Verificado | Nacional |
| CNA 2014 Uso de Tierra | GIS ESRI | DANE | Shapefile | Nacional |
| Cultivos Valle del Cauca | Portal Gov. | Gob. Valle | Anual | Departamental |

**Total registros EVA disponibles: 347,141 filas · 2006–2024 (18 años)**

---

## 🏗️ Arquitectura — Medallion Data Architecture

```
Bronze (Raw)        Silver (Staging)      Gold (Curated)       Marts
─────────────       ─────────────────     ──────────────────   ──────────────
datos.gov.co   ──► data/raw/          ──► data/staging/    ──► data/curated/
API Socrata         EVA histórica           Datos limpios        production/
Portal Valle        EVA 2019-2024           Datos validados      soils/
Portal Gob.         Suelos AGROSAVIA        Datos unificados     territory/
DANE / CNA          CNA 2014                                  ──► data/marts/
                                                                 palmira/
                                                                 valle_del_cauca/
                                                                 nacional/
```

---

## 🚀 Instalación Rápida

```bash
# Clonar repositorio
git clone https://github.com/VoidPerx/agro-datos-gov-co.git
cd agro-datos-gov-co

# Crear entorno virtual
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
cp config/.env.example config/.env
# Editar config/.env con tus credenciales opcionales (App Token Socrata)

# Ejecutar pipeline de ingesta
python scripts/run_ingestion.py
```

---

## 📁 Estructura del Proyecto

```
agro-datos-gov-co/
├── data/
│   ├── raw/                    # Bronze: datos crudos de la API
│   │   ├── eva_historica/      # EVA 2006-2018 (MADR)
│   │   ├── eva_2019_2024/      # EVA 2019-2024 (UPRA)
│   │   ├── suelos_agrosavia/   # Análisis de suelos AGROSAVIA
│   │   ├── cna_2014/           # Censo Nacional Agropecuario
│   │   └── valle_del_cauca/    # Datos regionales Valle
│   ├── staging/                # Silver: datos limpios y validados
│   ├── curated/                # Gold: datos analíticos integrados
│   │   ├── production/         # Producción agrícola unificada
│   │   ├── soils/              # Calidad de suelos
│   │   └── territory/          # Datos territoriales
│   └── marts/                  # Marts para análisis específicos
│       ├── palmira/            # Foco: municipio Palmira
│       ├── valle_del_cauca/    # Foco: departamento Valle
│       └── nacional/           # Análisis nacional
├── notebooks/
│   ├── 01_exploration/         # EDA por dataset
│   ├── 02_transformation/      # Transformaciones y limpieza
│   ├── 03_analysis/            # Análisis estadístico
│   └── 04_modeling/            # Modelos de ML/IA
├── src/
│   ├── ingestion/              # Clientes API y descarga
│   ├── transformation/         # ETL y limpieza
│   ├── analysis/               # Análisis estadístico
│   ├── visualization/          # Gráficos y mapas
│   ├── models/                 # Modelos predictivos
│   └── utils/                  # Utilidades comunes
├── tests/                      # Pruebas unitarias e integración
├── config/                     # Configuración y variables de entorno
├── scripts/                    # Scripts de ejecución
├── reports/                    # Informes y figuras generadas
├── docs/                       # Documentación técnica
└── .github/                    # CI/CD y plantillas
```

---

## 🔌 API Endpoints Verificados

```python
# Todos los endpoints están verificados y activos (abril 2026)

BASE = "https://www.datos.gov.co/resource"

ENDPOINTS = {
    "eva_historica":    f"{BASE}/2pnw-mmge.json",  # EVA 2006-2018
    "eva_reciente":     f"{BASE}/uejq-wxrr.json",  # EVA 2019-2024
    "suelos_agrosavia": f"{BASE}/ch4u-f3i5.json",  # Análisis suelos
}
```

---

## 👥 Equipo

| Nombre | Rol | Institución |
|---|---|---|
| J. Montilla | Investigador Principal | UNAL Sede Palmira |

---

## 📄 Licencia

- **Código:** MIT License — ver [LICENSE](LICENSE)
- **Datos EVA 2019-2024:** CC0 1.0 (Dominio Público)
- **Datos EVA Histórica / Suelos:** Creative Commons BY-SA 4.0

---

## 🏆 Concurso Datos al Ecosistema 2026

Este proyecto participa en el **Concurso Datos al Ecosistema 2026: IA para Colombia** organizado por MinTIC.

- 🔗 [Términos de referencia](https://www.datos.gov.co/stories/s/Concurso-Datos-al-Ecosistema-2026/ddau-8cy9/)
- 📅 Convocatoria: Abril 2026

---

*Universidad Nacional de Colombia, Sede Palmira · 2026*
