@extern { wireHtmlFrame } from "@spec/components/html-frame.js"

// HtmlFrame: HTML the app's server made, shown as it is (a finished email
// before it goes). It sits in a sandboxed frame on a white page: its styles and
// the app's cannot mix, its scripts never run, and its links open in a new tab.
// The frame is as tall as its content, so the page around it does the
// scrolling. html-frame.ts does the DOM part.
//
// For HTML your own server rendered and escaped. A frame hides a mistake, it
// does not fix one.
//
// WEB ONLY. iOS and Android have no such frame and draw nothing here, so ask
// `canFrameHtml()` first and show the plain-text version when it says no:
//   @extern { canFrameHtml } from "@spec/components/html-frame.js"
component HtmlFrame(
  html: string = '',
  // The frame's accessible name ("Email preview").
  label: text = ''
) {
  @state { frameId: uniqueId('html-frame') }

  @computed {
    // Redraws when the HTML or the label changes. Read by nothing.
    _frame: wireHtmlFrame(frameId, html, label)
  }

  block {
    width: 100%
    data-html-frame: frameId
  }
}
