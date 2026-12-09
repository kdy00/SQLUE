"""Main game window (issue #6).

This module only draws the screen and passes events to the logic modules:
running queries is done by the SQL engine (#4, ``database.py``) and checking
answers is done by ``game.py`` (#5). The window must not run SQL or compare
answers itself.

Look and feel is in ``theme.py``. The left panel (story, clues, tables) is in
``info_panel.py``.

Which case is shown is decided by ``CaseProgress`` (#15, ``case_progress.py``).
This window never reads case files; after "Next case" it asks the progress
object for the new case and database again (#26).
"""

import tkinter as tk
from tkinter import ttk

from sqlue.case_loader import CaseLoadError
from sqlue.database import QueryError
from sqlue.game import check_answer
from sqlue.ui import theme
from sqlue.ui.info_panel import CaseInfo, InfoPanel

WINDOW_TITLE = "SQLUE"
WINDOW_SIZE = "1140x740"

# Messages are defined here (UI layer), so that game.py stays independent of the UI.
EMPTY_ANSWER_MESSAGE = "Please enter the exact name."
CORRECT_MESSAGE = "Correct! You found the culprit."
WRONG_MESSAGE = "Incorrect. Try again."
ALL_SOLVED_MESSAGE = "Correct! You solved every case. Thanks for playing!"  # needs team confirmation (#26)
NEXT_CASE_FAILED_MESSAGE = "Could not load the next case: {error}"


def case_info(case, db):
    """What the left panel may show: never the answer or the solution."""
    return CaseInfo(case.title, case.story, case.clues, db.get_schema())


class MainWindow:
    """One window with a query area, a result table and an answer area.

    Args:
        root: the Tk root to draw into.
        progress: a ``CaseProgress`` (#15). The window reads ``progress.database``
            (the SQL engine from #4) and ``progress.current_case`` each time it
            needs them, and does not keep them in its own variables: both
            objects are replaced by ``advance()``, and the old database is closed.
    """

    def __init__(self, root, progress):
        self._root = root
        self._progress = progress
        self._solved = False  # True after a correct answer, until "Next case" is pressed

        root.title(WINDOW_TITLE)
        root.geometry(WINDOW_SIZE)
        root.minsize(1120, 700)
        theme.apply_style(root)
        self._fonts = theme.load_fonts(root)

        self.info_panel = InfoPanel(
            root, self._fonts, case_info(progress.current_case, progress.database)
        )
        self.info_panel.pack(side="left", fill="y")
        main = tk.Frame(root, bg=theme.BG)
        main.pack(side="left", fill="both", expand=True, padx=24, pady=18)

        self._build_header(main)
        self._build_query_area(main)
        self._build_result_table(main)
        self._build_answer_area(main)

    # --- drawing ---------------------------------------------------------

    def _section_label(self, parent, text):
        label = tk.Label(parent, text=text, font=self._fonts.label, fg=theme.LABEL, bg=theme.BG)
        label.pack(anchor="w")
        return label

    def _build_header(self, parent):
        tk.Label(
            parent, text="SQLUE", font=self._fonts.title, fg=theme.TITLE, bg=theme.BG
        ).pack(anchor="w")
        tk.Label(
            parent, text="Find the culprit with SQL", font=self._fonts.small,
            fg=theme.MUTED, bg=theme.BG,
        ).pack(anchor="w", pady=(0, 14))

    def _build_query_area(self, parent):
        self._section_label(parent, "SQL QUERY")
        self.query_text = tk.Text(
            parent, height=5, wrap="word", font=self._fonts.mono, bg=theme.CARD,
            fg=theme.TEXT, insertbackground=theme.TEXT, selectbackground=theme.SELECT,
            relief="flat", padx=10, pady=8, highlightthickness=1,
            highlightbackground=theme.BORDER, highlightcolor=theme.ACCENT_DARK,
        )
        self.query_text.pack(fill="x", pady=(4, 8))
        self.query_text.bind("<Control-Return>", self._on_run_key)

        row = tk.Frame(parent, bg=theme.BG)
        row.pack(fill="x")
        self.run_button = ttk.Button(row, text="Run", style="Gold.TButton", command=self.on_run)
        self.run_button.pack(side="right")
        self.query_status = tk.Label(
            row, text="", font=self._fonts.small, bg=theme.BG, fg=theme.MUTED,
            wraplength=560, justify="left", anchor="w",
        )
        self.query_status.pack(side="left", fill="x", expand=True)

    def _build_result_table(self, parent):
        frame = tk.Frame(parent, bg=theme.BG)
        frame.pack(fill="both", expand=True, pady=12)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        self.result_table = ttk.Treeview(
            frame, show="headings", style="Sqlue.Treeview", height=6
        )  # small minimum height; the table grows with the window
        y_scroll = ttk.Scrollbar(
            frame, orient="vertical", command=self.result_table.yview,
            style="Sqlue.Vertical.TScrollbar",
        )
        x_scroll = ttk.Scrollbar(
            frame, orient="horizontal", command=self.result_table.xview,
            style="Sqlue.Horizontal.TScrollbar",
        )
        self.result_table.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.result_table.tag_configure("odd", background=theme.ROW_ALT)
        self.result_table.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

    def _build_answer_area(self, parent):
        row = tk.Frame(parent, bg=theme.BG)
        row.pack(fill="x")
        tk.Label(
            row, text="CULPRIT'S NAME", font=self._fonts.label, fg=theme.LABEL, bg=theme.BG
        ).pack(side="left", padx=(0, 10))
        self.answer_entry = tk.Entry(
            row, font=self._fonts.ui, bg=theme.CARD, fg=theme.TEXT,
            insertbackground=theme.TEXT, selectbackground=theme.SELECT, relief="flat",
            highlightthickness=1, highlightbackground=theme.BORDER, highlightcolor=theme.ACCENT_DARK,
        )
        self.answer_entry.pack(side="left", fill="x", expand=True, ipady=6)
        self.answer_entry.bind("<Return>", self._on_submit_key)
        self.submit_button = ttk.Button(
            row, text="Submit", style="Gold.TButton", command=self.on_submit
        )
        self.submit_button.pack(side="left", padx=(10, 0))
        # Created now, shown only after a correct answer when a next case exists (#26).
        self.next_button = ttk.Button(
            row, text="Next case", style="Gold.TButton", command=self.on_next_case
        )

        self.answer_status = tk.Label(
            parent, text="", font=self._fonts.ui_bold, bg=theme.BG, fg=theme.MUTED,
            wraplength=700, justify="left", anchor="w",
        )
        self.answer_status.pack(fill="x", pady=(8, 0))

    # --- events ----------------------------------------------------------

    def _on_run_key(self, _event):
        self.on_run()
        return "break"  # do not insert a newline into the query

    def _on_submit_key(self, _event):
        self.on_submit()

    def on_run(self):
        """Send the query text to the SQL engine and show the outcome."""
        # The text goes to the engine as typed; empty input is handled by #4.
        sql = self.query_text.get("1.0", "end-1c")
        try:
            result = self._progress.database.run_query(sql)  # read again: replaced by advance()
        except QueryError as error:
            self._clear_table()  # do not leave an old result next to an error
            self._set_status(self.query_status, str(error), theme.ERROR)
            return

        self._show_result(result.columns, result.rows)
        self._set_status(self.query_status, f"{len(result.rows)} row(s) returned.", theme.OK)

    def on_submit(self):
        """Send the answer to the answer check and show whether it is correct."""
        text = self.answer_entry.get()
        # strip() is used only to detect empty input; the original text is
        # what gets passed on, because #5 compares answers exactly.
        if not text.strip():
            self._set_status(self.answer_status, EMPTY_ANSWER_MESSAGE, theme.ERROR)
            return

        if check_answer(text, self._progress.current_case.answer):
            self._solved = True
            if self._progress.has_next():
                self._set_status(self.answer_status, CORRECT_MESSAGE, theme.OK)
                self._show_next_button()
            else:
                self._set_status(self.answer_status, ALL_SOLVED_MESSAGE, theme.OK)
        else:
            self._solved = False
            self._hide_next_button()  # e.g. a correct answer was edited into a wrong one
            self._set_status(self.answer_status, WRONG_MESSAGE, theme.ERROR)

    def on_next_case(self):
        """Load the next case and redraw the whole screen for it (#26)."""
        if not self._solved:  # a late second click must not skip a case
            return
        self._solved = False
        self._hide_next_button()
        try:
            self._progress.advance()
        except CaseLoadError as error:
            # advance() left the current case unchanged, so the player can try again.
            self._solved = True
            self._show_next_button()
            self._set_status(
                self.answer_status, NEXT_CASE_FAILED_MESSAGE.format(error=error), theme.ERROR
            )
            return
        self._refresh_case()

    # --- helpers ---------------------------------------------------------

    def _refresh_case(self):
        """Clear everything of the old case and show the current one."""
        case = self._progress.current_case  # read again: advance() replaced it
        self.info_panel.show_case(case_info(case, self._progress.database))
        self.query_text.delete("1.0", "end")
        self._clear_table()
        self._set_status(self.query_status, "", theme.MUTED)
        self.answer_entry.delete(0, "end")
        self._set_status(self.answer_status, "", theme.MUTED)

    def _show_next_button(self):
        self.next_button.pack(side="left", padx=(10, 0))

    def _hide_next_button(self):
        self.next_button.pack_forget()

    def _show_result(self, columns, rows):
        """Replace the table content with the given columns and rows."""
        self._clear_table()
        # Column ids are positions, so duplicate column names cannot clash.
        ids = [f"c{i}" for i in range(len(columns))]
        self.result_table.configure(columns=ids)
        for column_id, name in zip(ids, columns):
            self.result_table.heading(column_id, text=name, anchor="w")
            self.result_table.column(column_id, width=140, minwidth=60, stretch=True, anchor="w")
        for index, row in enumerate(rows):
            values = ["NULL" if value is None else str(value) for value in row]
            tags = ("odd",) if index % 2 else ()
            self.result_table.insert("", "end", values=values, tags=tags)

    def _clear_table(self):
        self.result_table.delete(*self.result_table.get_children())
        self.result_table.configure(columns=())

    @staticmethod
    def _set_status(label, message, color):
        label.configure(text=message, fg=color)


def run(progress):
    """Open the main window and block until it is closed."""
    root = tk.Tk()
    MainWindow(root, progress)
    root.mainloop()