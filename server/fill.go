package main

import (
	"strings"
	"unsafe"
)

// fillPage puts a rendered page into the app's index.html: the title, the head tags in place of the description, and
// the body parts in place of <div id="app"></div>. It writes the page once, at its final size; replacing these one
// after the other copied the whole page (hundreds of KB for a long text) four times, which was most of the garbage
// of a render (2026-12: memory profile of tipitaka.app). title is the whole <title> element.
func fillPage(base, title, head string, body ...string) string {
	tm, dm, am := titleRe.FindAllStringIndex(base, 2), descRe.FindAllStringIndex(base, 2), appDivRe.FindAllStringIndex(base, 2)
	he := strings.Index(base, "</head>")
	if len(dm) == 0 && len(tm) == 1 {
		dm = [][]int{{tm[0][1], tm[0][1]}} // no description to drop
	}
	if len(tm) != 1 || len(dm) != 1 || len(am) != 1 || he < 0 || !(tm[0][1] <= dm[0][0] && dm[0][1] <= he && he < am[0][0]) {
		// an index.html in another order: the replacements, one by one
		out := titleRe.ReplaceAllLiteralString(base, title)
		out = descRe.ReplaceAllLiteralString(out, "")
		out = strings.Replace(out, "</head>", head+"</head>", 1)
		return appDivRe.ReplaceAllLiteralString(out, strings.Join(body, ""))
	}
	n := len(base) - (tm[0][1] - tm[0][0]) - (dm[0][1] - dm[0][0]) - (am[0][1] - am[0][0]) + len(title) + len(head)
	for _, s := range body {
		n += len(s)
	}
	var b strings.Builder
	b.Grow(n)
	b.WriteString(base[:tm[0][0]])
	b.WriteString(title)
	b.WriteString(base[tm[0][1]:dm[0][0]])
	b.WriteString(base[dm[0][1]:he])
	b.WriteString(head)
	b.WriteString(base[he:am[0][0]])
	for _, s := range body {
		b.WriteString(s)
	}
	b.WriteString(base[am[0][1]:])
	return b.String()
}

// stringBytes is s as bytes without a copy, for a Write (which neither keeps nor changes them)
func stringBytes(s string) []byte { return unsafe.Slice(unsafe.StringData(s), len(s)) }
