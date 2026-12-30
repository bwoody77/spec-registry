// ─── Cell key helpers ───────────────────────────────────────────────────────

fn _buildCellKey(rowId: any, colKey: string) -> string {
  return toString(rowId) + "::" + colKey
}

fn _splitCellKey(ck: string) -> list {
  let i = indexOf(ck, "::")
  return [slice(ck, 0, i), slice(ck, i + 2)]
}

// ─── Column heading and width ───────────────────────────────────────────────
// The heading DataGrid reads: header, then label, then key.
fn egColHeading(col: any) -> string {
  if col.header != null { return col.header }
  if col.label != null { return col.label }
  return col.key
}

// A column width as a CSS length. DataGrid documents `width` as a number of
// px, EditableGridColumn's TS type as a CSS string, and spectest's Editable
// Inventory passes "60px". Digits alone (a number, or "60") are px; anything
// else is used as written.
fn egCssLength(v: any) -> string {
  let s = trim(toString(v))
  if regexTest(s, "^[0-9.]+$") { return s + "px" }
  return s
}

// Sized as DataGrid sizes: every cell is `grow: true`, so a pinned column sets
// min-width and max-width to its width, and a flexible one sets only a floor
// and shares the slack. Header and body cells read the same two values, and
// neither carries padding or a border on that box (see the padding invariant
// in data-grid-spec.spec), so each heading sits over its column.
fn egSizedColumn(c: any) -> map {
  return {
    ...c,
    _heading: egColHeading(c),
    _min: c.width != null ? egCssLength(c.width) : (c.minWidth != null ? egCssLength(c.minWidth) : "100px"),
    _max: c.width != null ? egCssLength(c.width) : "100000px"
  }
}

fn egSizedColumns(cols: list) -> list {
  return cols |> map(c => egSizedColumn(c))
}

// ─── TSV Parsing ────────────────────────────────────────────────────────────

fn _parseTSV(text: string) -> list {
  return split(text, "\n")
    |> filter(line => length(line) > 0)
    |> map(line => split(line, "\t"))
}

// ─── Sort toggle ────────────────────────────────────────────────────────────

fn toggleSortState(sortState: list, colKey: string) -> list {
  let existing = sortState |> find(s => s.key == colKey)
  if existing != null {
    if existing.direction == 'asc' {
      return sortState |> map(s => s.key == colKey ? { key: colKey, direction: 'desc' } : s)
    }
    return sortState |> filter(s => s.key != colKey)
  }
  return [{ key: colKey, direction: 'asc' }]
}

// ─── Number and currency cells ──────────────────────────────────────────────
// A `type: "number"` or `type: "currency"` column holds numbers: what is typed,
// pasted or filled into it is stored and emitted as a number, null when
// emptied, and text that is not a number is refused, so the cell keeps the
// value it had. `min`, `max` and `step` drive the field's arrows only; a typed
// number outside them is kept.

fn egIsNumeric(col: any) -> boolean {
  return col.type == "number" || col.type == "currency"
}

fn egDecimals(col: any) -> number {
  return col.decimals != null ? col.decimals : 2
}

fn egSymbol(col: any) -> string {
  return col.currencySymbol != null ? col.currencySymbol : "$"
}

// A value as the text a comparison or a plain cell reads: missing is blank.
fn egText(v: any) -> string {
  if v == null { return "" }
  return toString(v)
}

// What a cell takes from typed or pasted text: { ok, value }. `ok: false` is a
// refusal. A currency column also reads its own symbol and thousands commas,
// so an amount copied from a spreadsheet pastes.
fn egParseCell(raw: any, col: any) -> map {
  if !egIsNumeric(col) { return { ok: true, value: raw } }
  let s = trim(egText(raw))
  if col.type == "currency" {
    s = trim(replace(regexReplace(s, ",", ""), egSymbol(col), ""))
  }
  if s == "" { return { ok: true, value: null } }
  if !regexTest(s, "^[+-]?([0-9]+[.]?[0-9]*|[.][0-9]+)([eE][+-]?[0-9]+)?$") { return { ok: false, value: null } }
  let n = parseFloat(s)
  if col.type == "currency" { n = parseFloat(toFixed(n, egDecimals(col))) }
  return { ok: true, value: n }
}

// Do two values mean the same in this column? Numbers compare as numbers, so
// opening a row's "5.10" and leaving it is no edit.
fn egSameValue(a: any, b: any, col: any) -> boolean {
  if egIsNumeric(col) {
    let x = egParseCell(a, col)
    let y = egParseCell(b, col)
    if x.ok && y.ok { return x.value == y.value }
  }
  return egText(a) == egText(b)
}

// The text the open field starts from: an amount at its column's decimals.
fn egEditText(v: any, col: any) -> string {
  if col.type == "currency" {
    let p = egParseCell(v, col)
    if p.ok && p.value != null { return toFixed(p.value, egDecimals(col)) }
  }
  return egText(v)
}

// The text a closed cell shows: `$5.02` in a currency column. A value that is
// not a number keeps its own text.
fn egShown(v: any, col: any) -> string {
  if col.type == "currency" {
    let p = egParseCell(v, col)
    if p.ok && p.value != null {
      let amount = egSymbol(col) + toFixed(abs(p.value), egDecimals(col))
      return p.value < 0 ? "-" + amount : amount
    }
  }
  return egText(v)
}

// ─── Validation ─────────────────────────────────────────────────────────────

fn validateCell(value: any, column: any) -> any {
  if column.required == true && (value == null || value == "") {
    let label = egColHeading(column)
    return t("{label} is required")
  }
  return null
}

// ─── Row changes ────────────────────────────────────────────────────────────

fn getRowChanges(rowId: string, editedValues: list) -> any {
  let prefix = rowId + "::"
  let entries = editedValues |> filter(e => startsWith(e.key, prefix))
  if length(entries) > 0 { return entries }
  return null
}

// ─── Display value ──────────────────────────────────────────────────────────

fn getCellDisplayValue(rowIdx: number, colIdx: number, visibleColumns: list, rows: list, rowIdField: string, editedValues: list) -> string {
  if rowIdx < 0 || rowIdx >= length(rows) { return "" }
  if colIdx < 0 || colIdx >= length(visibleColumns) { return "" }
  let row = rows[rowIdx]
  let col = visibleColumns[colIdx]
  let ck = _buildCellKey(row[rowIdField], col.key)
  let edited = editedValues |> find(e => e.key == ck)
  if edited != null { return egText(edited.value) }
  if row[col.key] != null { return toString(row[col.key]) }
  return ""
}

// ─── Undo stack ─────────────────────────────────────────────────────────────

fn pushUndoEntry(stack: list, entry: any, maxDepth: number) -> list {
  let newStack = concat(stack, [entry])
  if length(newStack) > maxDepth {
    return slice(newStack, length(newStack) - maxDepth)
  }
  return newStack
}

// ─── Apply undo / redo ──────────────────────────────────────────────────────

fn applyUndoChanges(direction: string, changes: list, editedValues: list, dirtyCells: list, rows: list, rowIdField: string) -> any {
  let ev = editedValues
  let dc = dirtyCells
  for change in changes {
    let targetValue = direction == "undo" ? change.oldValue : change.newValue
    let parts = _splitCellKey(change.key)
    let rowId = parts[0]
    let colKey = parts[1]
    let row = rows |> find(r => toString(r[rowIdField]) == rowId)
    let originalStr = ""
    if row != null && row[colKey] != null { originalStr = toString(row[colKey]) }
    if egText(targetValue) == originalStr {
      ev = ev |> filter(e => e.key != change.key)
      dc = dc |> filter(k => k != change.key)
    } else {
      ev = concat(ev |> filter(e => e.key != change.key), [{ key: change.key, value: targetValue }])
      if !includes(dc, change.key) {
        dc = concat(dc, [change.key])
      }
    }
  }
  return { editedValues: ev, dirtyCells: dc }
}

// ─── Cell field name ────────────────────────────────────────────────────────

// A grid cell's field, named by its 1-based position (rule 59, spec#395).
fn egCellName(row: number, column: number) -> string {
  return t("Row {row}, column {column}")
}

// ─── Compute paste ──────────────────────────────────────────────────────────

fn computePaste(text: string, activeRow: number, activeCol: number, visibleColumns: list, rows: list, rowIdField: string, editedValues: list, dirtyCells: list) -> any {
  let grid = _parseTSV(text)
  let ev = editedValues
  let dc = dirtyCells
  let undoChanges = []

  for gridRow, r in grid {
    let rowIdx = activeRow + r
    if rowIdx < length(rows) {
      let row = rows[rowIdx]
      let rowId = toString(row[rowIdField])
      let colOffset = 0
      for cell, c in gridRow {
        let targetCol = activeCol + colOffset
        // Skip non-editable columns
        for _ in range(0, length(visibleColumns)) {
          if targetCol < length(visibleColumns) && visibleColumns[targetCol].editable == false {
            colOffset = colOffset + 1
            targetCol = activeCol + colOffset
          }
        }
        if targetCol < length(visibleColumns) {
          let col = visibleColumns[targetCol]
          let ck = _buildCellKey(rowId, col.key)
          let parsed = egParseCell(cell, col)
          let newValue = parsed.value
          let originalStr = ""
          if row[col.key] != null { originalStr = toString(row[col.key]) }
          let existing = ev |> find(e => e.key == ck)
          let oldValue = existing != null ? existing.value : originalStr
          // Text pasted over a number column is refused; the cell keeps its value.
          if parsed.ok && !egSameValue(oldValue, newValue, col) {
            undoChanges = concat(undoChanges, [{ key: ck, oldValue: oldValue, newValue: newValue }])
            if egSameValue(newValue, originalStr, col) {
              ev = ev |> filter(e => e.key != ck)
              dc = dc |> filter(k => k != ck)
            } else {
              ev = concat(ev |> filter(e => e.key != ck), [{ key: ck, value: newValue }])
              if !includes(dc, ck) {
                dc = concat(dc, [ck])
              }
            }
          }
          colOffset = colOffset + 1
        }
      }
    }
  }
  return { editedValues: ev, dirtyCells: dc, undoChanges: undoChanges }
}

// ─── Fill down ──────────────────────────────────────────────────────────────

fn computeFillDown(activeRow: number, activeCol: number, visibleColumns: list, rows: list, rowIdField: string, editedValues: list, dirtyCells: list) -> any {
  if activeCol < 0 || activeCol >= length(visibleColumns) {
    return { editedValues: editedValues, dirtyCells: dirtyCells, undoChanges: [] }
  }
  if activeRow < 0 || activeRow >= length(rows) {
    return { editedValues: editedValues, dirtyCells: dirtyCells, undoChanges: [] }
  }
  let col = visibleColumns[activeCol]
  // A read-only column is never filled, as paste skips it (spec#204).
  if col.editable == false {
    return { editedValues: editedValues, dirtyCells: dirtyCells, undoChanges: [] }
  }
  let sourceRow = rows[activeRow]
  let sourceRowId = toString(sourceRow[rowIdField])
  let sourceCk = _buildCellKey(sourceRowId, col.key)
  let sourceEdited = editedValues |> find(e => e.key == sourceCk)
  let sourceRaw = ""
  if sourceEdited != null {
    sourceRaw = sourceEdited.value
  } else if sourceRow[col.key] != null {
    sourceRaw = toString(sourceRow[col.key])
  }
  let source = egParseCell(sourceRaw, col)
  if !source.ok {
    return { editedValues: editedValues, dirtyCells: dirtyCells, undoChanges: [] }
  }
  let sourceValue = source.value

  let ev = editedValues
  let dc = dirtyCells
  let undoChanges = []

  for r in range(activeRow + 1, length(rows)) {
    let row = rows[r]
    let rowId = toString(row[rowIdField])
    let ck = _buildCellKey(rowId, col.key)
    let originalStr = ""
    if row[col.key] != null { originalStr = toString(row[col.key]) }
    let existing = ev |> find(e => e.key == ck)
    let oldValue = existing != null ? existing.value : originalStr
    if !egSameValue(oldValue, sourceValue, col) {
      undoChanges = concat(undoChanges, [{ key: ck, oldValue: oldValue, newValue: sourceValue }])
      if egSameValue(sourceValue, originalStr, col) {
        ev = ev |> filter(e => e.key != ck)
        dc = dc |> filter(k => k != ck)
      } else {
        ev = concat(ev |> filter(e => e.key != ck), [{ key: ck, value: sourceValue }])
        if !includes(dc, ck) {
          dc = concat(dc, [ck])
        }
      }
    }
  }
  return { editedValues: ev, dirtyCells: dc, undoChanges: undoChanges }
}

// ─── Build changeset from edits ─────────────────────────────────────────────

fn buildChangesetFromEdits(editedValues: list, dirtyCells: list, rows: list, rowIdField: string) -> any {
  // Collect distinct rowIds touched by dirty cells
  let rowIds = []
  for ck in dirtyCells {
    let rid = _splitCellKey(ck)[0]
    if !includes(rowIds, rid) {
      rowIds = concat(rowIds, [rid])
    }
  }

  let modified = rowIds |> map(rowId => {
    let row = rows |> find(r => toString(r[rowIdField]) == rowId)
    let myCells = dirtyCells |> filter(ck => _splitCellKey(ck)[0] == rowId)
    let entries = myCells |> map(ck => {
      let colKey = _splitCellKey(ck)[1]
      let edited = editedValues |> find(e => e.key == ck)
      let originalStr = ""
      if row != null && row[colKey] != null { originalStr = toString(row[colKey]) }
      let newVal = edited != null ? edited.value : ""
      return { colKey: colKey, old: originalStr, new: newVal }
    })
    return { rowId: rowId, changes: entries }
  })

  return { modified: modified, added: [], deleted: [] }
}

component EditableGrid(
  rowIdField: string = "id",
  activation: string = "enter",
  saveMode: string = "batch",
  undoDepth: number = 50
) extends DataGrid {
  @state {
    activeRow: 0
    activeCol: 0
    editing: false
    editValue: ""
    // The number field holds text it cannot read ("1e"): the browser then
    // reports its value as "", which would otherwise commit as emptied.
    editUnreadable: false
    dirtyCells: []
    editedValues: []
    focusTrigger: false
    justCommitted: false
    undoStack: []
    redoStack: []
    validationErrors: []
  }

  @computed {
    // Override: editable grid emits sort event, rows pre-sorted by caller
    processedRows: rows
    activeRowData: processedRows[activeRow]
    activeColDef: visibleColumns[activeCol]
    // visibleColumns with each column's heading and min/max width resolved.
    // `min-width:` will not parse a function call, and the header and every
    // body row must read ONE width source.
    sizedColumns: egSizedColumns(visibleColumns)
    cellKey: activeRowData != null && activeColDef != null ? (activeRowData[rowIdField] + "::" + activeColDef.key) : ""
    hasDirty: dirtyCells.length > 0
    canUndo: undoStack.length > 0
    canRedo: redoStack.length > 0
    hasErrors: validationErrors.length > 0
    changeset: buildChangesetFromEdits(editedValues, dirtyCells, processedRows, rowIdField)
    isSelectEditing: editing == true && activeColDef != null && activeColDef.type == "select"
    selectOptions: isSelectEditing && activeColDef.options != null ? activeColDef.options : []
  }

  @actions {
    // Override navigation actions to commit before moving
    moveUp() {
      if activeRow > 0 {
        checkRowBlur(activeRow)
        editing = false
        justCommitted = false
        activeRow = activeRow - 1
        focusTrigger = false
      }
    }
    moveDown() {
      if activeRow < processedRows.length - 1 {
        checkRowBlur(activeRow)
        editing = false
        justCommitted = false
        activeRow = activeRow + 1
        focusTrigger = false
      }
    }
    moveLeft() {
      if activeCol > 0 {
        editing = false
        justCommitted = false
        activeCol = activeCol - 1
        focusTrigger = false
      }
    }
    moveRight() {
      if activeCol < visibleColumns.length - 1 {
        editing = false
        justCommitted = false
        activeCol = activeCol + 1
        focusTrigger = false
      }
    }

    // Override toggleSort to use shared utility
    toggleSort(colKey) {
      sortState = toggleSortState(sortState, colKey)
      emit("sort", sortState)
    }

    activateEdit() {
      // `editable: false` holds on every way in: click, dblclick, Enter and
      // F2 all come here (spec#204). A read-only grid marks every column.
      if activeRowData != null && activeColDef != null && activeColDef.editable != false {
        let ck = activeRowData[rowIdField] + "::" + activeColDef.key
        let prev = editedValues.find(e => e.key == ck)
        editValue = egEditText(prev != null ? prev.value : activeRowData[activeColDef.key], activeColDef)
        editUnreadable = false
        editing = true
        focusTrigger = true
      }
    }
    setEditValue(v) { editValue = v }
    // What a number field's arrows count by, and where they stop. Set on the
    // element because textInput has no min, max or step of its own.
    limitArrows(event) {
      if activeColDef != null && activeColDef.type == "number" {
        event.target.step = activeColDef.step != null ? activeColDef.step : "any"
        event.target.min = activeColDef.min != null ? activeColDef.min : ""
        event.target.max = activeColDef.max != null ? activeColDef.max : ""
      }
    }
    // A character no number holds is stopped before the field sees it: Chrome
    // would drop the letter but still delete the selected text it was typed
    // over, and the cell would save as empty.
    keepNumeric(event) {
      if activeColDef != null && egIsNumeric(activeColDef) && event.data != null && regexTest(event.data, "[^0-9.,eE+\\s-]") {
        event.preventDefault()
      }
    }
    noteUnreadable(event) { editUnreadable = event.target.validity != null && event.target.validity.badInput == true }
    selectOption(val) {
      editValue = val
      commitEdit()
    }
    commitEdit() {
      if editing == true && activeRowData != null && activeColDef != null {
        let ck = activeRowData[rowIdField] + "::" + activeColDef.key
        let originalValue = activeRowData[activeColDef.key]
        let originalStr = originalValue != null ? originalValue + "" : ""
        let prev = editedValues.find(e => e.key == ck)
        let currentValue = prev != null ? prev.value : originalStr
        let parsed = egParseCell(editValue, activeColDef)
        let newValue = parsed.value
        // Not a number in a number column: refused, and the cell closes on the
        // value it had, with no edit emitted.
        let refused = editUnreadable || !parsed.ok
        if !refused && !egSameValue(currentValue, newValue, activeColDef) {
          // Push undo entry
          undoStack = pushUndoEntry(undoStack, {changes: [{key: ck, oldValue: currentValue, newValue: newValue}]}, undoDepth)
          redoStack = []

          if egSameValue(originalStr, newValue, activeColDef) {
            dirtyCells = dirtyCells.filter(k => k != ck)
            editedValues = editedValues.filter(e => e.key != ck)
          } else {
            if dirtyCells.includes(ck) == false {
              dirtyCells = dirtyCells.concat([ck])
            }
            editedValues = editedValues.filter(e => e.key != ck).concat([{key: ck, value: newValue}])
          }

          // Validate
          let err = validateCell(newValue, activeColDef)
          if err != null {
            validationErrors = validationErrors.filter(e => e.key != ck).concat([{key: ck, message: err}])
          } else {
            validationErrors = validationErrors.filter(e => e.key != ck)
          }

          emit("cellEdit", activeRowData[rowIdField], activeColDef.key, newValue, originalValue)

          // Save mode emits
          if saveMode == "auto" {
            emit("cellSave", activeRowData[rowIdField], activeColDef.key, newValue)
          }
        }
        editing = false
        justCommitted = true
        focusTrigger = false
      }
    }
    cancelEdit() {
      editing = false
      justCommitted = true
      focusTrigger = false
    }
    // escapeCell — abandon the cell edit AND cancel the key.
    //
    // Reverting an in-progress edit consumes Escape, so the grid has to say
    // so: without it, one Escape reverted the cell AND closed the dialog the
    // grid was sitting in. The call site is already guarded by
    // `if editing == true && …`, so reaching here always means there was an
    // edit to abandon.
    //
    // Written by hand because that guard is exactly what stops the compiler
    // adding a preventDefault of its own: the `match event.key` is nested
    // inside the `if`, not a top-level statement of the handler.
    escapeCell(event) {
      event.preventDefault()
      cancelEdit()
      focusGrid(event)
    }
    enterCell(event) {
      commitEdit()
      focusGrid(event)
    }
    // The field hides only once focus leaves it (the runtime never hides a
    // field being typed in), so a key that ends an edit hands focus to the
    // grid, which the arrow keys and the next Enter need anyway.
    focusGrid(event) {
      let grid = event.target.closest("[role=grid]")
      if grid != null { grid.focus({ preventScroll: true }) }
    }
    commitAndMoveDown() {
      commitEdit()
      moveDown()
    }
    commitAndMoveRight() {
      commitEdit()
      moveRight()
    }

    // Undo / Redo
    doUndo() {
      if undoStack.length > 0 {
        let entry = undoStack[undoStack.length - 1]
        undoStack = undoStack.slice(0, undoStack.length - 1)
        let result = applyUndoChanges('undo', entry.changes, editedValues, dirtyCells, processedRows, rowIdField)
        editedValues = result.editedValues
        dirtyCells = result.dirtyCells
        redoStack = redoStack.concat([entry])
      }
    }
    doRedo() {
      if redoStack.length > 0 {
        let entry = redoStack[redoStack.length - 1]
        redoStack = redoStack.slice(0, redoStack.length - 1)
        let result = applyUndoChanges('redo', entry.changes, editedValues, dirtyCells, processedRows, rowIdField)
        editedValues = result.editedValues
        dirtyCells = result.dirtyCells
        undoStack = undoStack.concat([entry])
      }
    }

    // Clipboard
    copyCell() {
      if activeRowData != null && activeColDef != null {
        let val = getCellDisplayValue(activeRow, activeCol, visibleColumns, processedRows, rowIdField, editedValues)
        writeClipboard(val)
      }
    }
    pasteClipboard() {
      let text = await readClipboard()
      let result = computePaste(text, activeRow, activeCol, visibleColumns, processedRows, rowIdField, editedValues, dirtyCells)
      editedValues = result.editedValues
      dirtyCells = result.dirtyCells
      if result.undoChanges.length > 0 {
        undoStack = pushUndoEntry(undoStack, {changes: result.undoChanges}, undoDepth)
        redoStack = []
      }
    }

    // Fill Down
    fillDown() {
      let result = computeFillDown(activeRow, activeCol, visibleColumns, processedRows, rowIdField, editedValues, dirtyCells)
      editedValues = result.editedValues
      dirtyCells = result.dirtyCells
      if result.undoChanges.length > 0 {
        undoStack = pushUndoEntry(undoStack, {changes: result.undoChanges}, undoDepth)
        redoStack = []
      }
    }

    // Row-blur save mode
    checkRowBlur(prevRowIdx) {
      if saveMode == "row-blur" && prevRowIdx >= 0 && prevRowIdx < processedRows.length {
        let rowData = processedRows[prevRowIdx]
        if rowData != null {
          let rowId = rowData[rowIdField] + ""
          let changes = getRowChanges(rowId, editedValues)
          if changes != null {
            emit("rowSave", rowId, changes)
          }
        }
      }
    }

    // Override: a completed heading drag. DataGrid's version only sets the
    // order and emits; EditableGrid also tracks the active cell by INDEX into
    // visibleColumns, so a reorder would otherwise leave the outline (and an
    // open edit's commit) on whichever column slid into that index.
    // An open edit is committed first, while activeColDef still names its own
    // column. Edited values and dirty marks are keyed by row id and column
    // key, so they follow their column with no help.
    onColumnDragReorder(nextKeys) {
      let activeKey = activeColDef != null ? activeColDef.key : ""
      let visKeys = visibleColumns.map(c => c.key)
      if editing == true { commitEdit() }
      _colOrder = nextKeys
      if activeKey != "" {
        let nextIdx = nextKeys.filter(k => visKeys.includes(k)).findIndex(k => k == activeKey)
        if nextIdx >= 0 { activeCol = nextIdx }
      }
      emit("columnOrderChange", nextKeys)
    }

    clickCell(rowIdx, colIdx) {
      if activeRow != rowIdx || activeCol != colIdx || editing == false {
        if editing == true { commitEdit() }
        checkRowBlur(activeRow)
        justCommitted = false
        activeRow = rowIdx
        activeCol = colIdx
        if activation == "click" {
          activateEdit()
        }
      }
    }
    dblClickCell(rowIdx, colIdx) {
      if activeRow != rowIdx || activeCol != colIdx || editing == false {
        if editing == true { commitEdit() }
        checkRowBlur(activeRow)
        justCommitted = false
        activeRow = rowIdx
        activeCol = colIdx
        if activation == "dblclick" {
          activateEdit()
        }
      }
    }
  }

  block {
    height: height != "" ? height : "auto"

    // Grid container
    block {
      border: borders.default
      border-radius: radius.md
      overflow: hidden
      height: 100%
      role: "grid"
      tabindex: "0"
      // The two drag wires EditableGrid inherits from DataGrid look for their
      // grid by this id. This markup replaces DataGrid's, so without it both
      // wires polled for ~10 s and gave up with a console warning (spec#195).
      data-grid-id: _gridId
      // The column wire's re-arm trigger when reorderableColumns flips after
      // mount; see the same attribute in data-grid-spec.spec.
      data-grid-reorderable: reorderableColumns ? 'true' : 'false'

      on key-down(event): {
        // Ctrl/Cmd shortcuts — only when not editing
        if editing == false && (event.ctrlKey == true || event.metaKey == true) {
          if event.key == "z" && event.shiftKey != true {
            event.preventDefault()
            doUndo()
          }
          if (event.key == "Z" && event.shiftKey == true) || event.key == "y" {
            event.preventDefault()
            doRedo()
          }
          if event.key == "c" {
            copyCell()
          }
          if event.key == "v" {
            event.preventDefault()
            pasteClipboard()
          }
          if event.key == "d" {
            event.preventDefault()
            fillDown()
          }
        }

        // Navigation keys
        if editing == false && justCommitted == false && event.ctrlKey != true && event.metaKey != true {
          match event.key {
            "ArrowDown" -> moveDown(),
            "ArrowUp" -> moveUp(),
            "ArrowLeft" -> moveLeft(),
            "ArrowRight" -> moveRight(),
            "Enter" -> activateEdit(),
            "F2" -> activateEdit(),
            _ -> {}
          }
        }
        // The key that ended an edit has now bubbled here from its cell; the
        // next one is the grid's own.
        justCommitted = false
      }

      block {
        overflow: auto
        height: 100%

        // Header
        block {
          data-grid-row: "header"
          // One drag segment for the whole flat header: the column wire arms
          // only cells whose nearest [data-grid-col-seg] value they share with
          // another cell. Set on the row, not a wrapper, so no box is added
          // around a cell and every column keeps its width. There are no
          // column groups here, so the group wire finds the grid and idles.
          data-grid-col-seg: 's:0'
          layout: horizontal
          background: semantic.surface
          border-bottom: borders.strong
          position: "sticky"
          top: 0px
          z-index: 2

          each sizedColumns as col {
            // The width box: no padding here, or it is added to the width.
            block {
              data-grid-col: col.key
              min-width: col._min
              max-width: col._max
              grow: true
              cursor: col.sortable ? "pointer" : "default"
              on click: col.sortable ? toggleSort(col.key) : {}

              block {
                padding: spacing.2
                layout: horizontal, gap: spacing.1, align: center

                text(col._heading) {
                  style: type.label-sm-strong
                }
                text(sortState.find(s => s.key == col.key) != null ? (sortState.find(s => s.key == col.key).direction == "asc" ? "\u2191" : "\u2193") : "") {
                  style: type.caption
                  color: semantic.interactive
                }
              }
            }
          }
        }

        // Body rows
        each processedRows as row, rowIdx {
          block {
            data-grid-row: "body"
            layout: horizontal
            border-bottom: borders.subtle
            background: selectedSet.includes(rowIdx) ? semantic.surface-raised : "transparent"

            each sizedColumns as col, colIdx {
              // The width box, sized like the header cell above. The cell's
              // border and padding live on the block inside it, which fills it.
              block {
                data-grid-col: col.key
                min-width: col._min
                max-width: col._max
                grow: true
                layout: vertical
                on click: clickCell(rowIdx, colIdx)
                on dbl-click: dblClickCell(rowIdx, colIdx)
                on key-down(event): {
                  if editing == true && rowIdx == activeRow && colIdx == activeCol {
                    match event.key {
                      "Enter" -> enterCell(event),
                      "Escape" -> escapeCell(event),
                      _ -> {}
                    }
                  }
                }

                block {
                  grow: true
                  padding: spacing.2
                  position: "relative"
                  border: validationErrors.find(e => e.key == row[rowIdField] + "::" + col.key) != null ? "2px solid #ef4444" : ((rowIdx == activeRow && colIdx == activeCol) ? "2px solid #3b82f6" : "2px solid transparent")
                  background: dirtyCells.includes(row[rowIdField] + "::" + col.key) ? "rgba(245,158,11,0.08)" : "transparent"

                  // Editing mode — raw textInput for non-select columns. A number
                  // column gets the browser's number field and its arrows; a price
                  // does not, since a stray arrow key would change it.
                  block {
                    visibility: rowIdx == activeRow && colIdx == activeCol && editing == true && col.type != "select"
                    position: "absolute"
                    top: 0px
                    left: 0px
                    right: 0px
                    bottom: 0px
                    z-index: 1
                    background: semantic.surface
                    layout: horizontal, align: center, gap: spacing.1
                    padding-x: spacing.2
                    match col.type {
                      "currency" -> text(egSymbol(col)) {
                        style: type.body-sm
                        color: semantic.text-secondary
                      },
                      _ -> {}
                    }
                    // Named by position (rule 59, spec#395): a field in a
                    // grid cell has no label beside it, and the placeholder
                    // is a hint, not a name. "Row 2, column 3", 1-based.
                    textInput(editValue) {
                      aria-label: egCellName(rowIdx + 1, colIdx + 1)
                      placeholder: col._heading
                      type: col.type == "number" ? "number" : "text"
                      inputMode: egIsNumeric(col) ? "decimal" : "text"
                      on focus(e): limitArrows(e)
                      on beforeinput(e): keepNumeric(e)
                      on input(e): noteUnreadable(e)
                      border: "none"
                      background: "transparent"
                      width: 100%
                      height: 100%
                      focus: focusTrigger
                    }
                  }

                  // Editing mode — show current value for select columns (dropdown is outside)
                  block {
                    visibility: rowIdx == activeRow && colIdx == activeCol && editing == true && col.type == "select"
                    text(editValue) {
                      style: type.body-sm-strong
                      color: semantic.interactive
                    }
                  }

                  // Display mode
                  block {
                    visibility: rowIdx != activeRow || colIdx != activeCol || editing == false
                    text(egShown(editedValues.find(e => e.key == row[rowIdField] + "::" + col.key) != null ? editedValues.find(e => e.key == row[rowIdField] + "::" + col.key).value : row[col.key], col)) {
                      style: type.body-sm
                      color: semantic.text-primary
                    }
                  }

                  // Dirty indicator (yellow triangle, top-left)
                  block {
                    visibility: dirtyCells.includes(row[rowIdField] + "::" + col.key)
                    position: "absolute"
                    top: 0px
                    left: 0px
                    width: 0px
                    height: 0px
                    border-left: "6px solid #f59e0b"
                    border-bottom: "6px solid transparent"
                  }

                  // Validation error indicator (red triangle, bottom-right)
                  block {
                    visibility: validationErrors.find(e => e.key == row[rowIdField] + "::" + col.key) != null
                    position: "absolute"
                    bottom: 0px
                    right: 0px
                    width: 0px
                    height: 0px
                    border-right: "6px solid #ef4444"
                    border-top: "6px solid transparent"
                  }
                }
              }
            }
          }
        }

        // Empty state
        block {
          visibility: processedRows.length == 0
          padding: spacing.6
          layout: horizontal, justify: center
          text('No rows') { style: type.body-md, color: semantic.text-tertiary }
        }
      }
    }

    // Select overlay
    overlay(visible: isSelectEditing, backdrop: "scrim", anchor: "parent") {
      on dismiss: cancelEdit()

      block {
        min-width: 180px
        max-height: 200px
        overflow: auto
        background: semantic.surface
        border: borders.default
        border-radius: radius.md
        shadow: elevation.floating
        padding: spacing.1
        layout: vertical

        each selectOptions as opt {
          block {
            padding: spacing.2
            padding-left: spacing.3
            padding-right: spacing.3
            border-radius: radius.sm
            cursor: "pointer"
            background: opt.value == editValue ? semantic.interactive : "transparent"
            on hover { background: opt.value == editValue ? semantic.interactive : semantic.surface-raised }
            on click: selectOption(opt.value)

            text(opt.label) {
              style: type.body-md
              color: opt.value == editValue ? semantic.surface : semantic.text-primary
            }
          }
        }
      }
    }
  }
}
