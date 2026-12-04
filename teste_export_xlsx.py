from textual.app import App, ComposeResult
from textual.widgets import DataTable


class TesteApp(App):
    BINDINGS = [
        ("t", "toggle_export", "Alternar botão"),
        ("s", "sort_score", "Ordenar"),
    ]

    def compose(self) -> ComposeResult:
        yield DataTable(show_export_button=True, export_path="saida.xlsx")

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        table.add_columns(("Nome", "nome"), ("Pontuação", "pts"))
        table.add_rows([("Alice", 95.125), ("Bob", 87.5), ("Carol", 92.0)])

    def action_toggle_export(self) -> None:
        table = self.query_one(DataTable)
        table.show_export_button = not table.show_export_button

    def action_sort_score(self) -> None:
        self.query_one(DataTable).sort("pts", reverse=True)

    def on_data_table_exported(self, event: DataTable.Exported) -> None:
        self.notify(f"Salvo em {event.path}")

    def on_data_table_export_failed(self, event: DataTable.ExportFailed) -> None:
        self.notify(f"Erro: {event.error}", severity="error")


if __name__ == "__main__":
    TesteApp().run()