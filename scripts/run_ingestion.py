#!/usr/bin/env python3
"""
Script de ingesta completa — Agro Datos Gov Co
Descarga todos los datasets de datos.gov.co y los guarda en data/raw/

Uso:
    python scripts/run_ingestion.py
    python scripts/run_ingestion.py --dataset eva_reciente
    python scripts/run_ingestion.py --dept "Valle del Cauca" --anio 2024
"""

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ingestion.orchestrator import AgriDataOrchestrator, DATASETS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("run_ingestion")


def parse_args():
    parser = argparse.ArgumentParser(description="Ingesta de datos agropecuarios")
    parser.add_argument("--dataset", choices=list(DATASETS.keys()), help="Dataset específico a descargar")
    parser.add_argument("--dept", help="Filtrar por departamento")
    parser.add_argument("--anio", type=int, help="Filtrar por año")
    parser.add_argument("--palmira", action="store_true", help="Solo datos de Palmira")
    parser.add_argument("--full-eva", action="store_true", help="Descargar y unificar EVA completa")
    parser.add_argument("--format", choices=["parquet", "csv"], default="parquet", help="Formato de salida")
    return parser.parse_args()


def save(df: pd.DataFrame, name: str, fmt: str, layer: str = "raw") -> None:
    out_dir = Path("data") / layer
    out_dir.mkdir(parents=True, exist_ok=True)
    if fmt == "parquet":
        path = out_dir / f"{name}.parquet"
        df.to_parquet(path, index=False, engine="pyarrow")
    else:
        path = out_dir / f"{name}.csv"
        df.to_csv(path, index=False)
    logger.info("✅ Guardado: %s (%d filas, %d cols)", path, len(df), len(df.columns))


def main():
    args = parse_args()
    orch = AgriDataOrchestrator()

    if args.full_eva:
        logger.info("=== Descargando EVA unificada (2006-2024) ===")
        df = orch.fetch_full_eva()
        save(df, "eva_unificada_2006_2024", args.format, layer="curated/production")
        return

    if args.palmira:
        logger.info("=== Datos de Palmira (76520) ===")
        df_h, df_r = orch.fetch_palmira()
        save(df_h, "palmira_eva_historica", args.format, layer="raw/eva_historica")
        save(df_r, "palmira_eva_reciente", args.format, layer="raw/eva_2019_2024")
        return

    if args.dataset:
        where = None
        if args.dept:
            ds = DATASETS[args.dataset]
            where = f"{ds['dept_field']}='{args.dept}'"
            if args.anio:
                where += f" AND {ds['year_field']}={args.anio}"
        df = orch.fetch_dataset(args.dataset, where=where)
        name = args.dataset
        if args.dept:
            name += f"_{args.dept.lower().replace(' ', '_')}"
        if args.anio:
            name += f"_{args.anio}"
        save(df, name, args.format)
        return

    # Default: descargar todo
    logger.info("=== Ingesta completa de todos los datasets ===")

    logger.info("--- EVA Histórica (2006-2018) ---")
    df_hist = orch.fetch_dataset("eva_historica")
    save(df_hist, "eva_historica_nacional", args.format, "raw/eva_historica")

    logger.info("--- EVA Reciente (2019-2024) ---")
    df_rec = orch.fetch_dataset("eva_reciente")
    save(df_rec, "eva_2019_2024_nacional", args.format, "raw/eva_2019_2024")

    logger.info("--- Suelos AGROSAVIA ---")
    df_suelo = orch.fetch_dataset("suelos_agrosavia")
    save(df_suelo, "suelos_agrosavia_nacional", args.format, "raw/suelos_agrosavia")

    logger.info("--- Datos Palmira ---")
    df_ph, df_pr = orch.fetch_palmira()
    save(df_ph, "palmira_eva_historica", args.format, "data/marts/palmira")
    save(df_pr, "palmira_eva_reciente", args.format, "data/marts/palmira")

    logger.info("--- Valle del Cauca (2024) ---")
    df_vh, df_vr = orch.fetch_valle_del_cauca(anio=2024)
    save(df_vh, "valle_eva_historica", args.format, "data/marts/valle_del_cauca")
    save(df_vr, "valle_eva_2024", args.format, "data/marts/valle_del_cauca")

    logger.info("✅ Ingesta completa finalizada.")


if __name__ == "__main__":
    main()
