"""
Orchestrator principal de datos agropecuarios — datos.gov.co
Universidad Nacional de Colombia, Sede Palmira
Concurso Datos al Ecosistema 2026
"""

import logging
import os
import time
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parents[2] / "config" / ".env")

logger = logging.getLogger(__name__)

# ─── Constantes ──────────────────────────────────────────────────────────────

BASE_URL = "https://www.datos.gov.co/resource"

DATASETS: dict[str, dict] = {
    "eva_historica": {
        "id": "2pnw-mmge",
        "name": "Evaluaciones Agropecuarias Municipales EVA 2006-2018",
        "entity": "Ministerio de Agricultura y Desarrollo Rural",
        "rows": 206_068,
        "columns": 17,
        "license": "CC-BY-SA 4.0",
        "year_field": "a_o",
        "dept_field": "departamento",
        "mun_field": "municipio",
        "crop_field": "cultivo",
    },
    "eva_reciente": {
        "id": "uejq-wxrr",
        "name": "EVA 2019-2024 Base Agrícola",
        "entity": "UPRA",
        "rows": 141_073,
        "columns": 18,
        "license": "CC0 1.0",
        "year_field": "a_o",
        "dept_field": "departamento",
        "mun_field": "municipio",
        "crop_field": "cultivo",
    },
    "suelos_agrosavia": {
        "id": "ch4u-f3i5",
        "name": "Resultados de Análisis de Laboratorio Suelos en Colombia",
        "entity": "AGROSAVIA",
        "rows": None,
        "columns": 30,
        "license": "CC-BY-SA 4.0",
        "year_field": "fecha_de_an_lisis",
        "dept_field": "departamento",
        "mun_field": "municipio",
        "crop_field": "cultivo",
    },
}

# Código DIVIPOLA municipio Palmira
PALMIRA_CODE = "76520"
VALLE_DEPT_CODE = "76"
VALLE_DEPT_NAME_HIST = "VALLE DEL CAUCA"
VALLE_DEPT_NAME_REC = "Valle del Cauca"


# ─── Cliente API ─────────────────────────────────────────────────────────────

class SocrataClient:
    """Cliente para la API SODA de datos.gov.co."""

    def __init__(self, app_token: Optional[str] = None):
        self.app_token = app_token or os.getenv("SOCRATA_APP_TOKEN")
        self.session = requests.Session()
        if self.app_token:
            self.session.headers.update({"X-App-Token": self.app_token})
            logger.info("Socrata App Token configurado.")
        else:
            logger.warning("Sin App Token — se aplican límites de throttling.")

    def fetch(
        self,
        dataset_id: str,
        where: Optional[str] = None,
        select: Optional[str] = None,
        order: Optional[str] = None,
        limit: int = 50_000,
        offset: int = 0,
    ) -> list[dict]:
        """Descarga registros de un dataset via SODA API con paginación."""
        url = f"{BASE_URL}/{dataset_id}.json"
        params: dict = {"$limit": limit, "$offset": offset}
        if where:
            params["$where"] = where
        if select:
            params["$select"] = select
        if order:
            params["$order"] = order

        all_records: list[dict] = []
        page = 0

        while True:
            params["$offset"] = page * limit
            try:
                resp = self.session.get(url, params=params, timeout=60)
                resp.raise_for_status()
            except requests.RequestException as exc:
                logger.error("Error al consultar %s: %s", url, exc)
                raise

            batch = resp.json()
            if not batch:
                break

            all_records.extend(batch)
            logger.info("Página %d — %d registros acumulados", page + 1, len(all_records))

            if len(batch) < limit:
                break

            page += 1
            time.sleep(0.5)  # Respetar límites de la API

        return all_records

    def fetch_dataframe(self, dataset_id: str, **kwargs) -> pd.DataFrame:
        """Retorna los resultados como DataFrame de pandas."""
        records = self.fetch(dataset_id, **kwargs)
        return pd.DataFrame(records)


# ─── Orquestador principal ────────────────────────────────────────────────────

class AgriDataOrchestrator:
    """
    Orquestador de datos agropecuarios gubernamentales colombianos.

    Integra las bases EVA (histórica + reciente) y análisis de suelos
    AGROSAVIA para análisis de producción, calidad de suelos y modelos
    predictivos de rendimiento agrícola.

    Ejemplo de uso:
        orch = AgriDataOrchestrator()
        df_hist, df_rec = orch.fetch_valle_del_cauca(anio=2024)
        df_palmira = orch.fetch_palmira()
        df_corr = orch.correlate_production_soils("Valle del Cauca", "Aguacate")
    """

    def __init__(self, app_token: Optional[str] = None, output_dir: Optional[Path] = None):
        self.client = SocrataClient(app_token=app_token)
        self.output_dir = output_dir or Path("data/raw")

    # ── Métodos de ingesta ────────────────────────────────────────────────────

    def fetch_dataset(
        self,
        dataset_key: str,
        where: Optional[str] = None,
        limit: int = 50_000,
    ) -> pd.DataFrame:
        """Descarga un dataset por su clave de configuración."""
        ds = DATASETS[dataset_key]
        logger.info("Descargando: %s [%s]", ds["name"], ds["id"])
        return self.client.fetch_dataframe(ds["id"], where=where, limit=limit)

    def fetch_valle_del_cauca(
        self, anio: Optional[int] = None
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Retorna datos de producción del Valle del Cauca (histórica + reciente).

        Args:
            anio: Año específico a filtrar (opcional).

        Returns:
            Tuple (df_historica, df_reciente)
        """
        # EVA Histórica usa nombres en mayúsculas
        where_hist = f"departamento='{VALLE_DEPT_NAME_HIST}'"
        if anio and 2006 <= anio <= 2018:
            where_hist += f" AND a_o={anio}"

        # EVA Reciente usa capitalización normal
        where_rec = f"departamento='{VALLE_DEPT_NAME_REC}'"
        if anio and 2019 <= anio <= 2024:
            where_rec += f" AND a_o={anio}"

        df_hist = self.fetch_dataset("eva_historica", where=where_hist)
        df_rec = self.fetch_dataset("eva_reciente", where=where_rec)

        return df_hist, df_rec

    def fetch_palmira(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Retorna datos de producción de Palmira (código DIVIPOLA 76520).

        Returns:
            Tuple (df_historica, df_reciente)
        """
        logger.info("Descargando datos de Palmira (código %s)...", PALMIRA_CODE)
        df_hist = self.fetch_dataset("eva_historica", where=f"c_d_mun='{PALMIRA_CODE}'")
        df_rec = self.fetch_dataset("eva_reciente", where=f"c_digo_dane_municipio='{PALMIRA_CODE}'")
        return df_hist, df_rec

    def fetch_suelos_valle(self) -> pd.DataFrame:
        """Descarga análisis de suelos AGROSAVIA para el Valle del Cauca."""
        return self.fetch_dataset(
            "suelos_agrosavia",
            where=f"departamento='{VALLE_DEPT_NAME_HIST}'",
        )

    def fetch_full_eva(self) -> pd.DataFrame:
        """
        Descarga y concatena EVA histórica (2006-2018) + reciente (2019-2024).

        Normaliza columnas para producir un DataFrame unificado.

        Returns:
            DataFrame con columnas unificadas: departamento, municipio,
            cultivo, anio, area_sembrada_ha, area_cosechada_ha,
            produccion_t, rendimiento_t_ha, ciclo_cultivo
        """
        logger.info("Descargando EVA histórica completa...")
        df_hist = self.fetch_dataset("eva_historica")

        logger.info("Descargando EVA 2019-2024 completa...")
        df_rec = self.fetch_dataset("eva_reciente")

        # ── Normalizar columnas ─────────────────────────────────────────────
        df_hist = df_hist.rename(columns={
            "rea_sembrada_ha": "area_sembrada_ha",
            "rea_cosechada_ha": "area_cosechada_ha",
            "producci_n_t": "produccion_t",
            "rendimiento_t_ha": "rendimiento_t_ha",
            "a_o": "anio",
            "ciclo_de_cultivo": "ciclo_cultivo",
        })
        df_hist["fuente"] = "EVA-2006-2018-MADR"
        df_hist["nombre_cientifico"] = df_hist.get("nombre_cientifico", None)

        df_rec = df_rec.rename(columns={
            "rea_sembrada": "area_sembrada_ha",
            "rea_cosechada": "area_cosechada_ha",
            "producci_n": "produccion_t",
            "a_o": "anio",
            "ciclo_del_cultivo": "ciclo_cultivo",
            "nombre_cient_fico_del_cultivo": "nombre_cientifico",
        })
        df_rec["fuente"] = "EVA-2019-2024-UPRA"

        # Columnas comunes
        common_cols = [
            "departamento", "municipio", "cultivo", "anio", "periodo",
            "area_sembrada_ha", "area_cosechada_ha", "produccion_t",
            "rendimiento_t_ha", "ciclo_cultivo", "nombre_cientifico", "fuente",
        ]
        cols_hist = [c for c in common_cols if c in df_hist.columns]
        cols_rec = [c for c in common_cols if c in df_rec.columns]

        df_unified = pd.concat(
            [df_hist[cols_hist], df_rec[cols_rec]],
            ignore_index=True
        )

        # Conversión de tipos
        numeric_cols = ["area_sembrada_ha", "area_cosechada_ha", "produccion_t", "rendimiento_t_ha"]
        for col in numeric_cols:
            if col in df_unified.columns:
                df_unified[col] = pd.to_numeric(df_unified[col], errors="coerce")
        df_unified["anio"] = pd.to_numeric(df_unified["anio"], errors="coerce").astype("Int64")

        logger.info(
            "EVA unificada: %d registros, %d columnas, años %d-%d",
            len(df_unified),
            len(df_unified.columns),
            df_unified["anio"].min(),
            df_unified["anio"].max(),
        )
        return df_unified

    # ── Métodos de correlación ─────────────────────────────────────────────────

    def correlate_production_soils(
        self, departamento: str, cultivo: str
    ) -> pd.DataFrame:
        """
        Correlaciona datos de producción EVA con análisis de suelos AGROSAVIA.

        Args:
            departamento: Nombre del departamento.
            cultivo: Nombre del cultivo.

        Returns:
            DataFrame con producción + variables de suelo por municipio.
        """
        df_prod = self.fetch_dataset(
            "eva_reciente",
            where=f"departamento='{departamento}' AND cultivo='{cultivo}'",
        )
        df_suelo = self.fetch_dataset(
            "suelos_agrosavia",
            where=f"departamento='{departamento.upper()}' AND cultivo='{cultivo}'",
        )
        if df_suelo.empty:
            logger.warning("Sin datos de suelo para %s en %s", cultivo, departamento)
            return df_prod

        # Agregar suelos por municipio (media de parámetros)
        soil_numeric = ["ph_agua_suelo", "materia_organica", "fosforo_bray_ii",
                        "potasio_intercambiable", "calcio_intercambiable"]
        soil_agg = (
            df_suelo[["municipio"] + [c for c in soil_numeric if c in df_suelo.columns]]
            .apply(pd.to_numeric, errors="coerce")
            .groupby(df_suelo["municipio"].str.title())
            .mean()
            .reset_index()
        )

        df_prod["municipio_norm"] = df_prod["municipio"].str.title()
        df_merged = df_prod.merge(soil_agg, left_on="municipio_norm", right_on="municipio", how="left")
        return df_merged

    # ── Persistencia ──────────────────────────────────────────────────────────

    def save_parquet(self, df: pd.DataFrame, layer: str, name: str) -> Path:
        """Guarda un DataFrame en formato Parquet en la capa indicada."""
        out_dir = Path("data") / layer
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{name}.parquet"
        df.to_parquet(path, index=False, engine="pyarrow")
        logger.info("Guardado: %s (%d filas)", path, len(df))
        return path
