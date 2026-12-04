from __future__ import annotations

from pathlib import Path

import openpyxl
from rich.text import Text

from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.widgets import DataTable, Footer, Header, RichLog, Static


class DataTableExportDemoApp(App[None]):
    """App interativo em arquivo unico para demonstrar todos os cenarios de exportacao XLSX."""

    TITLE = "Demo: DataTable Export XLSX"
    SUB_TITLE = "Apresentacao de Cenarios de Teste"

    CSS = """
    Screen {
        layout: vertical;
    }

    #status-bar {
        height: 3;
        padding: 0 1;
        content-align: left middle;
        background: $panel;
        color: $text;
        border-bottom: solid $primary;
    }

    #main-container {
        height: 1fr;
        padding: 1;
    }

    DataTable {
        height: auto;
        max-height: 14;
        margin-bottom: 1;
        border: solid $accent;
    }

    #event-log {
        height: 1fr;
        border: solid $secondary;
        padding: 0 1;
    }
    """

    BINDINGS = [
        ("1", "load_native_types", "1: Tipos Nativos"),
        ("2", "load_rich_labels", "2: Rich + Labels"),
        ("3", "load_empty_table", "3: Tabela Vazia"),
        ("s", "sort_table", "Ordenar"),
        ("t", "toggle_button", "Toggle Botao"),
        ("m", "toggle_path_mode", "Modo Destino"),
        ("e", "export_programmatic", "Exportar (API)"),
        ("q", "quit", "Sair"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self._default_path = Path("demo_export.xlsx")
        self._current_scenario = "1: Tipos Nativos"
        self._sort_reverse = False
        self._use_fixed_path = True

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static(id="status-bar")
        with Vertical(id="main-container"):
            yield DataTable(
                show_export_button=True,
                export_path=self._default_path,
                zebra_stripes=True,
            )
            yield RichLog(id="event-log", highlight=True, markup=True)
        yield Footer()

    def on_mount(self) -> None:
        self.action_load_native_types()
        self._log(
            "[bold cyan]App pronto.[/bold cyan] Clique em [bold]Export XLSX[/bold] "
            "na base da tabela ou use os atalhos no rodape."
        )

    def _update_status(self) -> None:
        table = self.query_one(DataTable)
        mode = (
            f"Arquivo fixo ({self._default_path})"
            if self._use_fixed_path
            else "Sem export_path (dispara ExportRequested)"
        )
        btn_state = "VISIVEL" if table.show_export_button else "OCULTO"
        self.query_one("#status-bar", Static).update(
            f"[bold]Cenario:[/bold] {self._current_scenario}  |  "
            f"[bold]Botao:[/bold] {btn_state}  |  "
            f"[bold]Destino:[/bold] {mode}"
        )

    def _log(self, message: str) -> None:
        self.query_one("#event-log", RichLog).write(message)

    def action_load_native_types(self) -> None:
        """Cenario 1: preserva int, float de alta precisao, bool e None."""
        table = self.query_one(DataTable)
        table.clear(columns=True)
        table.add_columns(
            ("Nome", "nome"),
            ("Nota", "nota"),
            ("Idade", "idade"),
            ("Ativo", "ativo"),
            ("Observacao", "obs"),
        )
        table.add_rows(
            [
                ("Alice", 95.125, 24, True, None),
                ("Carol", 99.875, 29, True, "Destaque"),
                ("Bob", 87.5, 22, False, "Revisao"),
                ("Diego", 72.333, 31, True, "OK"),
            ]
        )
        self._current_scenario = "1: Tipos Nativos (int, float, bool, None)"
        self._sort_reverse = False
        self._update_status()
        self._log(
            "[green]Carregado Cenario 1:[/green] Note que floats como 95.125 aparecem "
            "formatados na TUI (95.12), mas sao exportados com precisao real no .xlsx."
        )

    def action_load_rich_labels(self) -> None:
        """Cenario 2: celulas com rich.text.Text estilizado e row labels."""
        table = self.query_one(DataTable)
        table.clear(columns=True)
        table.add_columns(
            (Text("Servico", style="bold cyan"), "servico"),
            (Text("Status", style="bold magenta"), "status"),
            ("Latencia (ms)", "latencia"),
        )
        table.add_row(
            "Auth API", Text("ONLINE", style="bold green"), 12.4, label="SRV-01"
        )
        table.add_row(
            "Billing", Text("DEGRADADO", style="bold yellow"), 248.9, label="SRV-02"
        )
        table.add_row(
            "Worker", Text("ERRO", style="bold red"), 0, label="SRV-03"
        )
        self._current_scenario = "2: Rich Text + Row Labels"
        self._sort_reverse = False
        self._update_status()
        self._log(
            "[green]Carregado Cenario 2:[/green] Estilos Rich sao removidos na exportacao "
            "(texto puro) e os row labels sao incluidos na primeira coluna."
        )

    def action_load_empty_table(self) -> None:
        """Cenario 3: tabela apenas com cabecalho e zero linhas."""
        table = self.query_one(DataTable)
        table.clear(columns=True)
        table.add_columns("Coluna A", "Coluna B", "Coluna C")
        self._current_scenario = "3: Tabela Vazia (0 linhas)"
        self._update_status()
        self._log(
            "[green]Carregado Cenario 3:[/green] Tabela sem linhas deve exportar "
            "apenas o cabecalho sem erros."
        )

    def action_sort_table(self) -> None:
        """Alterna ordenacao pela segunda coluna para testar ordered_rows."""
        table = self.query_one(DataTable)
        if not table.ordered_columns or table.row_count == 0:
            self._log("[yellow]Nada para ordenar na tabela atual.[/yellow]")
            return
        self._sort_reverse = not self._sort_reverse
        col_key = table.ordered_columns[1].key
        table.sort(col_key, reverse=self._sort_reverse)
        direction = "DESC" if self._sort_reverse else "ASC"
        self._log(
            f"[cyan]Tabela ordenada[/cyan] pela 2a coluna ({direction}). "
            "Exporte agora para validar que o .xlsx segue a ordem visual."
        )

    def action_toggle_button(self) -> None:
        """Alterna visibilidade do botao em tempo de execucao."""
        table = self.query_one(DataTable)
        table.show_export_button = not table.show_export_button
        self._update_status()
        self._log(
            f"[cyan]show_export_button[/cyan] alterado para {table.show_export_button} "
            f"(virtual_size={table.virtual_size})."
        )

    def action_toggle_path_mode(self) -> None:
        """Alterna entre export_path fixo e None (fluxo ExportRequested)."""
        table = self.query_one(DataTable)
        self._use_fixed_path = not self._use_fixed_path
        table._export_path = self._default_path if self._use_fixed_path else None
        self._update_status()
        if self._use_fixed_path:
            self._log(f"[cyan]Modo destino:[/cyan] salvamento direto em {self._default_path}.")
        else:
            self._log(
                "[cyan]Modo destino:[/cyan] sem export_path — clicar no botao emitira "
                "DataTable.ExportRequested para o App decidir o caminho."
            )

    def action_export_programmatic(self) -> None:
        """Dispara export_xlsx() diretamente via API Python."""
        table = self.query_one(DataTable)
        out = Path("demo_export_api.xlsx")
        self._log(f"[cyan]Chamando table.export_xlsx({out!r})...[/cyan]")
        table.export_xlsx(out)

    def on_data_table_export_requested(
        self, event: DataTable.ExportRequested
    ) -> None:
        custom_path = Path("demo_export_requested.xlsx")
        self._log(
            "[bold yellow]Evento recebido: DataTable.ExportRequested[/bold yellow] -> "
            f"App assumiu o controle e chamou export_xlsx({custom_path!r})."
        )
        event.data_table.export_xlsx(custom_path)

    def on_data_table_exported(self, event: DataTable.Exported) -> None:
        self.notify(f"Exportado: {event.path}")
        self._log(f"[bold green]Evento recebido: DataTable.Exported[/bold green] ({event.path})")
        try:
            wb = openpyxl.load_workbook(event.path)
            ws = wb.active
            rows = [list(row) for row in ws.iter_rows(values_only=True)]
            self._log(f"  [dim]Linhas lidas de volta do .xlsx ({len(rows)}):[/dim]")
            for idx, row in enumerate(rows):
                types = ", ".join(type(v).__name__ for v in row)
                self._log(f"    [{idx}] {row!r}  [dim](tipos: {types})[/dim]")
        except Exception as exc:
            self._log(f"  [red]Falha ao inspecionar .xlsx: {exc}[/red]")

    def on_data_table_export_failed(self, event: DataTable.ExportFailed) -> None:
        self.notify(f"Erro: {event.error}", severity="error")
        self._log(
            f"[bold red]Evento recebido: DataTable.ExportFailed[/bold red] -> {event.error!r}"
        )


if __name__ == "__main__":
    DataTableExportDemoApp().run()