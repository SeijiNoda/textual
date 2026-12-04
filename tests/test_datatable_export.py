from __future__ import annotations

import sys
from pathlib import Path

import openpyxl
import pytest
from rich.text import Text

from textual.app import App, ComposeResult
from textual.widgets import DataTable


class ExportTestApp(App[None]):
    def __init__(
        self,
        *,
        show_export_button: bool = True,
        export_path: Path | None = None,
    ) -> None:
        super().__init__()
        self.show_export_button = show_export_button
        self.export_path = export_path
        self.exported_events: list[DataTable.Exported] = []
        self.failed_events: list[DataTable.ExportFailed] = []
        self.requested_events: list[DataTable.ExportRequested] = []

    def compose(self) -> ComposeResult:
        yield DataTable(
            show_export_button=self.show_export_button,
            export_path=self.export_path,
        )

    def on_data_table_exported(self, event: DataTable.Exported) -> None:
        self.exported_events.append(event)

    def on_data_table_export_failed(self, event: DataTable.ExportFailed) -> None:
        self.failed_events.append(event)

    def on_data_table_export_requested(self, event: DataTable.ExportRequested) -> None:
        self.requested_events.append(event)


def _read_xlsx(path: Path) -> list[list[object]]:
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    return [list(row) for row in ws.iter_rows(values_only=True)]


@pytest.mark.asyncio
async def test_default_disabled_no_regression() -> None:
    """Por padrao, o botao fica desligado e nao altera o virtual_size."""
    app = ExportTestApp(show_export_button=False)
    async with app.run_test() as pilot:
        table = app.query_one(DataTable)
        table.add_columns("Nome", "Pontos")
        table.add_rows([("Alice", 10), ("Bob", 20)])
        await pilot.pause()

        assert table.show_export_button is False
        assert table.virtual_size.height == 3  # 1 header + 2 rows


@pytest.mark.asyncio
async def test_toggle_show_export_button_updates_height() -> None:
    """Alternar show_export_button em runtime ajusta altura virtual em +1 / -1."""
    app = ExportTestApp(show_export_button=False)
    async with app.run_test() as pilot:
        table = app.query_one(DataTable)
        table.add_columns("Nome", "Pontos")
        table.add_rows([("Alice", 10), ("Bob", 20)])
        await pilot.pause()
        base_height = table.virtual_size.height

        table.show_export_button = True
        await pilot.pause()
        assert table.virtual_size.height == base_height + 1

        table.show_export_button = False
        await pilot.pause()
        assert table.virtual_size.height == base_height


@pytest.mark.asyncio
async def test_click_button_exports_preserves_native_types(tmp_path: Path) -> None:
    """Clicar no botao gera o .xlsx preservando int, float sem arredondamento, bool e None."""
    out = tmp_path / "tipos.xlsx"
    app = ExportTestApp(show_export_button=True, export_path=out)
    async with app.run_test() as pilot:
        table = app.query_one(DataTable)
        table.add_columns("Nome", "Nota", "Ativo", "Obs")
        table.add_rows(
            [
                ("Alice", 95.125, True, None),
                ("Bob", 87, False, "OK"),
            ]
        )
        await pilot.pause()

        # Clica sobre " Export XLSX " na ultima linha da tabela
        await pilot.click(DataTable, offset=(2, table.size.height - 1))
        await app.workers.wait_for_complete()
        await pilot.pause()

        assert len(app.exported_events) == 1
        assert app.exported_events[0].path == out
        assert out.exists()

        rows = _read_xlsx(out)
        assert rows == [
            ["Nome", "Nota", "Ativo", "Obs"],
            ["Alice", 95.125, True, None],
            ["Bob", 87, False, "OK"],
        ]
        assert isinstance(rows[1][1], float)
        assert isinstance(rows[1][2], bool)
        assert isinstance(rows[2][1], int)


@pytest.mark.asyncio
async def test_click_outside_button_area_does_not_export(tmp_path: Path) -> None:
    """Clicar no espaco vazio da ultima linha (fora do texto do botao) nao dispara export."""
    out = tmp_path / "nao_deve_existir.xlsx"
    app = ExportTestApp(show_export_button=True, export_path=out)
    async with app.run_test(size=(80, 20)) as pilot:
        table = app.query_one(DataTable)
        table.add_columns("Nome")
        table.add_rows([("Alice",)])
        await pilot.pause()

        await pilot.click(DataTable, offset=(table.size.width - 2, table.size.height - 1))
        await app.workers.wait_for_complete()
        await pilot.pause()

        assert len(app.exported_events) == 0
        assert not out.exists()


@pytest.mark.asyncio
async def test_export_respects_visual_sort_order(tmp_path: Path) -> None:
    """A planilha exportada deve refletir a ordem apos table.sort(), nao a ordem de insercao."""
    out = tmp_path / "ordenado.xlsx"
    app = ExportTestApp(show_export_button=True, export_path=out)
    async with app.run_test() as pilot:
        table = app.query_one(DataTable)
        table.add_columns(("Nome", "nome"), ("Pontos", "pts"))
        table.add_rows([("Alice", 50), ("Carol", 99), ("Bob", 75)])
        table.sort("pts", reverse=True)
        await pilot.pause()

        table.export_xlsx(out)
        await app.workers.wait_for_complete()
        await pilot.pause()

        assert _read_xlsx(out) == [
            ["Nome", "Pontos"],
            ["Carol", 99],
            ["Bob", 75],
            ["Alice", 50],
        ]


@pytest.mark.asyncio
async def test_export_strips_rich_text_styles(tmp_path: Path) -> None:
    """Celulas com rich.text.Text sao exportadas como texto puro sem estilos."""
    out = tmp_path / "rich.xlsx"
    app = ExportTestApp(show_export_button=True, export_path=out)
    async with app.run_test() as pilot:
        table = app.query_one(DataTable)
        table.add_columns(Text("Status", style="bold cyan"))
        table.add_row(Text("ERRO", style="bold red"))
        await pilot.pause()

        table.export_xlsx(out)
        await app.workers.wait_for_complete()
        await pilot.pause()

        assert _read_xlsx(out) == [["Status"], ["ERRO"]]


@pytest.mark.asyncio
async def test_export_with_and_without_row_labels(tmp_path: Path) -> None:
    """Controla inclusao da coluna de row labels via include_row_labels."""
    out_with = tmp_path / "com_labels.xlsx"
    out_without = tmp_path / "sem_labels.xlsx"
    app = ExportTestApp(show_export_button=True)
    async with app.run_test() as pilot:
        table = app.query_one(DataTable)
        table.add_columns("Valor")
        table.add_row(100, label="Linha A")
        table.add_row(200, label="Linha B")
        await pilot.pause()

        table.export_xlsx(out_with, include_row_labels=True)
        await app.workers.wait_for_complete()
        await pilot.pause()

        table.export_xlsx(out_without, include_row_labels=False)
        await app.workers.wait_for_complete()
        await pilot.pause()

        assert _read_xlsx(out_with) == [
            [None, "Valor"],
            ["Linha A", 100],
            ["Linha B", 200],
        ]
        assert _read_xlsx(out_without) == [["Valor"], [100], [200]]


@pytest.mark.asyncio
async def test_click_without_export_path_emits_export_requested() -> None:
    """Sem export_path configurado, o clique delega a decisao ao App via ExportRequested."""
    app = ExportTestApp(show_export_button=True, export_path=None)
    async with app.run_test() as pilot:
        table = app.query_one(DataTable)
        table.add_columns("Col")
        table.add_row("x")
        await pilot.pause()

        await pilot.click(DataTable, offset=(2, table.size.height - 1))
        await pilot.pause()

        assert len(app.requested_events) == 1
        assert len(app.exported_events) == 0


@pytest.mark.asyncio
async def test_missing_openpyxl_emits_export_failed_and_recovers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Se openpyxl nao estiver instalado, emite ExportFailed e destrava _is_exporting."""
    monkeypatch.setitem(sys.modules, "openpyxl", None)
    app = ExportTestApp(show_export_button=True, export_path=tmp_path / "fail.xlsx")
    async with app.run_test() as pilot:
        table = app.query_one(DataTable)
        table.add_columns("Col")
        table.add_row("x")
        await pilot.pause()

        table.export_xlsx(tmp_path / "fail.xlsx")
        await app.workers.wait_for_complete()
        await pilot.pause()

        assert len(app.failed_events) == 1
        assert isinstance(app.failed_events[0].error, ImportError)
        assert table._is_exporting is False


@pytest.mark.asyncio
async def test_empty_table_exports_cleanly(tmp_path: Path) -> None:
    """Tabela com colunas e zero linhas gera planilha apenas com cabecalho sem erro."""
    out = tmp_path / "vazia.xlsx"
    app = ExportTestApp(show_export_button=True, export_path=out)
    async with app.run_test() as pilot:
        table = app.query_one(DataTable)
        table.add_columns("A", "B")
        await pilot.pause()

        table.export_xlsx(out)
        await app.workers.wait_for_complete()
        await pilot.pause()

        assert len(app.exported_events) == 1
        assert _read_xlsx(out) == [["A", "B"]]