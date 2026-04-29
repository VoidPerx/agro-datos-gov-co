"""
Tests unitarios para el orquestador de datos agropecuarios
"""

import pandas as pd
import pytest
from unittest.mock import MagicMock, patch
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "src"))

from ingestion.orchestrator import AgriDataOrchestrator, SocrataClient, DATASETS


class TestSocrataClient:
    def test_client_init_without_token(self):
        client = SocrataClient(app_token=None)
        assert client.app_token is None

    def test_client_init_with_token(self):
        client = SocrataClient(app_token="test_token_123")
        assert client.app_token == "test_token_123"

    @patch("ingestion.orchestrator.requests.Session.get")
    def test_fetch_returns_dataframe(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.json.return_value = [
            {"departamento": "Valle del Cauca", "cultivo": "Aguacate", "a_o": "2024"}
        ]
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        client = SocrataClient()
        df = client.fetch_dataframe("2pnw-mmge")

        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1
        assert "departamento" in df.columns


class TestAgriDataOrchestrator:
    def test_datasets_config_complete(self):
        for key, ds in DATASETS.items():
            assert "id" in ds, f"Dataset '{key}' sin 'id'"
            assert "name" in ds, f"Dataset '{key}' sin 'name'"
            assert "entity" in ds, f"Dataset '{key}' sin 'entity'"

    def test_dataset_ids_format(self):
        for key, ds in DATASETS.items():
            dataset_id = ds["id"]
            parts = dataset_id.split("-")
            assert len(parts) == 2, f"ID '{dataset_id}' no tiene formato xxxx-xxxx"
            assert all(len(p) == 4 for p in parts), f"ID '{dataset_id}' formato incorrecto"

    @patch.object(AgriDataOrchestrator, "fetch_dataset")
    def test_fetch_palmira_calls_correct_filters(self, mock_fetch):
        mock_fetch.return_value = pd.DataFrame(
            [{"municipio": "Palmira", "cultivo": "Caña", "a_o": "2024"}]
        )
        orch = AgriDataOrchestrator()
        df_h, df_r = orch.fetch_palmira()

        assert mock_fetch.call_count == 2
        # Verificar que el filtro de Palmira (76520) se usa
        calls = [str(c) for c in mock_fetch.call_args_list]
        assert any("76520" in c for c in calls)

    def test_palmira_divipola_code(self):
        from ingestion.orchestrator import PALMIRA_CODE
        assert PALMIRA_CODE == "76520"

    def test_valle_dept_code(self):
        from ingestion.orchestrator import VALLE_DEPT_CODE
        assert VALLE_DEPT_CODE == "76"
