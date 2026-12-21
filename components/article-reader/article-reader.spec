// article-reader: an app's help articles, on screen.
//
//   ArticleReader   one article, in a dialog over the page the reader is on
//   articlesFor     the articles this reader may see, in their language
//   rankArticles    those that match what was typed, best first
//   articleText     an article file's text, ready to draw
//
// The list is the index.json that @aventoapp/framework/articles builds from
// the front matter of the app's Markdown files. The app fetches it and the
// article, and draws the Markdown itself in ArticleReader's children: nothing
// here loads a file or knows a Markdown library.

// The articles a reader may see, each in `lang` where it has a translation.
//
//   base     the language the articles are written in ('en')
//   perms, mods   as searchRowVisible reads them
//
// A row: { slug, title, summary, tags, headings, lang, translated, file }.
// `translated` is false when the reader's language is not `base` and the
// article has no file for it: the row is then the base text, and the app marks
// it ("In English"). `file` is the file to fetch, without `.md`.
fn articlesFor(list: list, lang: string, base: string, perms: list, mods: map) -> list {
  let out = []
  if !isList(list) { return out }
  for a in list {
    if a == null || !searchRowVisible(a, perms, mods) { continue }
    let inBase = lang == null || lang == '' || lang == base
    let own = !inBase && a.locales != null ? a.locales[lang] : null
    let from = own != null ? own : a
    push(out, {
      slug: a.slug,
      title: from.title != null ? from.title : a.title,
      summary: from.summary != null ? from.summary : '',
      tags: isList(from.tags) ? from.tags : [],
      headings: isList(from.headings) ? from.headings : [],
      lang: own != null ? lang : base,
      translated: inBase || own != null,
      file: own != null ? a.slug + '.' + lang : a.slug
    })
  }
  return out
}

// The rows of articlesFor that match `q`, best first. Every word typed must be
// in the article's title, tags, headings or summary, in any order; the text of
// the article is not searched, because a long one holds every word. A word
// scores by the best place it is found (title 0, tag 1, heading 2, summary 3)
// and the lowest total comes first, a title holding the words as typed ahead of
// one that only has them all; equal ones keep the list's order. An empty query
// is no rows: a list that shows everything then shows its own rows.
fn rankArticles(rows: list, q: string) -> list {
  let out = []
  if !isList(rows) { return out }
  let words = regexSplit(searchFold(q), '\s+') |> filter(w => w != '')
  if words.length == 0 { return out }
  for r in rows {
    if r == null { continue }
    let places = [
      searchFold(r.title),
      searchFold(isList(r.tags) ? join(r.tags, ' ') : ''),
      searchFold(isList(r.headings) ? join(r.headings, ' ') : ''),
      searchFold(r.summary)
    ]
    let score = (searchFold(r.title) |> includes(join(words, ' '))) ? -1 : 0
    let missed = false
    for w in words {
      let at = -1
      let i = 0
      for p in places {
        if at < 0 && (p |> includes(w)) { at = i }
        i = i + 1
      }
      if at < 0 { missed = true }
      score = score + at
    }
    if !missed { push(out, { ...r, _score: score }) }
  }
  return out |> sort((a, b) => a._score - b._score)
}

// An article file as the reader draws it: without the front matter, which is
// for the list, and without its opening `# Title`, which ArticleReader shows
// in its header.
fn articleText(md: any) -> string {
  if typeOf(md) != 'string' { return '' }
  let s = regexReplace(md, '\r', '')
  s = regexReplace(s, '^---[ \t]*\n(?:[^\n]*\n)*?---[ \t]*(?:\n|$)', '')
  s = regexReplace(s, '^\n*# [^\n]*(?:\n|$)', '')
  return regexReplace(s, '^\n+', '')
}

// ArticleReader: one article over the page, so closing it leaves the reader
// where they were. The children are the drawn article.
//
//   ArticleReader(open: art != null, title: art.title, href: '/help/refund',
//                 loading: busy, failed: broke, phone: isMobile) {
//     on close: closeArticle()
//     on retry: loadArticle()
//     mount("app.markdown") { markdown: body }
//   }
//
// On a phone (`phone`) it fills the screen, and a Back button in place of the
// close button returns to whatever opened it, which the app leaves open below.
// The header stays while the article scrolls. The article's own size, color
// and tables are the app's: a wide table must scroll in a box of its own.
//
// Emits: close(), retry()
component ArticleReader(
  open:    boolean = false,
  title:   text    = '',
  // Beside the title, such as "In English" on an article with no translation.
  note:    text    = '',
  // The article's own page, for "Open in New Tab". '' draws no link, and a
  // phone never does.
  href:    string  = '',
  loading: boolean = false,
  // It could not be loaded: the error and Try Again draw instead of the article.
  failed:  boolean = false,
  phone:   boolean = false,
  width:   string  = '720px',
  // As Modal's: an app with a heavier dialog shadow passes its own.
  dialogShadow: string = ''
) {
  @computed {
    headPadLeft: phone ? '4px' : '20px'
    headPadRight: phone ? '16px' : '12px'
    bodyPad: phone ? '14px 16px 32px' : '14px 20px 24px'
    // Tall enough that the dialog does not jump when the article arrives.
    bodyMin: phone ? '0px' : '420px'
    showBody: !loading && !failed
    errorText: failed && !loading ? t("Couldn't load this article.") : ''
  }

  // Not built until the first open, as every dialog here (see modal.spec).
  block {
    visibility: open

    Modal(open: open, chrome: false, ariaLabel: title, width: width, fullBleed: phone, dialogShadow: dialogShadow) {
      on close: emit("close")

      block {
        layout: vertical
        data-article-reader: 'true'

        block {
          position: 'sticky'
          top: 0px
          z-index: 1
          layout: horizontal, gap: 12px, align: center
          min-height: 44px
          padding-left: headPadLeft
          padding-right: headPadRight
          background: semantic.surface
          border-bottom: borders.default

          match phone {
            true -> {
              Button(label: 'Back', iconOnly: 'chevron-left', variant: 'ghost', size: 'lg', tall: true) {
                on click: emit("close")
              }
            }
            _ -> {}
          }
          block {
            grow: true
            min-width: 0px
            padding-y: 8px
            text(title) { color: semantic.text-primary, style: type.body-md-strong }
          }
          block {
            visibility: note != ''
            padding: 2px 6px
            border-radius: 4px
            background: semantic.surface-raised
            text(note) { color: semantic.text-secondary, style: type.label-sm, white-space: 'nowrap' }
          }
          match phone {
            true -> {}
            _ -> {
              block {
                layout: horizontal, gap: 12px, align: center
                block {
                  visibility: href != ''
                  Button(label: 'Open in New Tab', iconRight: 'external-link', variant: 'link', size: 'sm', href: href)
                }
                Button(label: 'Close', iconOnly: 'x', variant: 'ghost', size: 'md') {
                  on click: emit("close")
                }
              }
            }
          }
        }

        block {
          padding: bodyPad
          min-height: bodyMin
          layout: vertical

          block {
            visibility: loading
            LoadingBlock()
          }
          // The line is in the page before it has words, so a screen reader
          // hears it (error-line.spec).
          block {
            layout: horizontal, gap: 12px, align: center, wrap: true
            ErrorLine(message: errorText, name: 'article')
            block {
              visibility: errorText != ''
              Button(label: 'Try Again', variant: 'secondary', size: 'sm', tall: phone) {
                on click: emit("retry")
              }
            }
          }
          block {
            visibility: showBody
            min-width: 0px
            @children
          }
        }
      }
    }
  }
}
