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
        #self.call_after_refresh(self._debug_button)

    def _debug_button(self) -> None:
        table = self.query_one(DataTable)
        btn = table.query_one("Button.-export-xlsx")
        self.exit(
            f"table.classes={table.classes}\n"
            f"table.size={table.size}\n"
            f"btn.display={btn.display}, styles.display={btn.styles.display}\n"
            f"btn.region={btn.region}, styles.border={btn.styles.border}"
        )

    def action_toggle_export(self) -> None:
        table = self.query_one(DataTable)
        table.show_export_button = not table.show_export_button


if __name__ == "__main__":
    print(TesteApp().run())