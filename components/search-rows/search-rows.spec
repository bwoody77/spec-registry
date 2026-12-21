// search-rows: the two rules every search over a fixed list shares (settings,
// pages, help articles), so two search boxes in one app cannot disagree.
//
//   @import { searchFold, searchRowVisible } from "@spec/components/search-rows"
//
// Moved from Vector's utils (search-fold.spec, and settings-search.spec's
// ssRowVisible) when the article search in article-reader needed both.

// searchFold: the one normalizer a search runs BOTH sides through, the query
// and the text it is compared with. Folding one side only still misses: a
// Spanish label carries accents ("Configuración") and nobody types them, and a
// comparison that returns nothing reads as "the app cannot do that". On ASCII
// it is toLowerCase().
//
// Case first, so the uppercase accented forms (Á, Ñ, Ü) reach the lowercase
// classes below. Anything but text is folded as its text, and null is ''.
fn searchFold(s: any) -> string {
  if s == null { return '' }
  let out = toLowerCase("{s}")
  out = regexReplace(out, '[áàâäãå]', 'a')
  out = regexReplace(out, '[éèêë]',   'e')
  out = regexReplace(out, '[íìîï]',   'i')
  out = regexReplace(out, '[óòôöõ]',  'o')
  out = regexReplace(out, '[úùûü]',   'u')
  out = regexReplace(out, '[ñ]',      'n')
  out = regexReplace(out, '[ç]',      'c')
  return out
}

// searchRowVisible: may a reader with `perms`, on a tenant with `mods`, see
// this row? `row.anyPerm` is "holds at least one of" and `row.mod` a module
// that must be on in `mods` ({ billing: true }); both apply when both are
// given. A row with neither is for everyone. A module the map does not name is
// off.
fn searchRowVisible(row: map, perms: list, mods: map) -> boolean {
  if row == null { return false }
  let m = row.mod != null ? row.mod : ''
  if m != '' {
    if mods == null { return false }
    if mods[m] != true { return false }
  }
  let need = isList(row.anyPerm) ? row.anyPerm : []
  if need.length == 0 { return true }
  if !isList(perms) { return false }
  for p in need {
    if perms |> includes(p) { return true }
  }
  return false
}
