from textual.app import App, ComposeResult
from textual.widgets import DataTable


class TesteApp(App):
    BINDINGS = [("t", "toggle_export", "Alternar botão")]

    def compose(self) -> ComposeResult:
        yield DataTable(show_export_button=True)

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        table.add_columns("Nome", "Pontuação")
        table.add_rows([("Alice", 95), ("Bob", 87), ("Carol", 92)])

    def action_toggle_export(self) -> None:
        table = self.query_one(DataTable)
        table.show_export_button = not table.show_export_button


if __name__ == "__main__":
    TesteApp().run()